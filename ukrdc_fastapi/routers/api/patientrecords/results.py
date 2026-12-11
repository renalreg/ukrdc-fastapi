import datetime

from fastapi import APIRouter, Depends, HTTPException, Security
from fastapi import Query as QueryParam
from fastapi.responses import Response
from sqlalchemy import exists, select
from sqlalchemy.orm import Session
from ukrdc_sqla.ukrdc import LabOrder, PatientRecord, ResultItem

from ukrdc_fastapi.dependencies import get_ukrdc3
from ukrdc_fastapi.dependencies.audit import (
    Auditer,
    AuditOperation,
    Resource,
    get_auditer,
)
from ukrdc_fastapi.dependencies.auth import Permissions, auth
from ukrdc_fastapi.dependencies.sorters import RESULT_SORTER
from ukrdc_fastapi.schemas.patientrecord.laborder import (
    ResultItemSchema,
    ResultTrendPointSchema,
)
from ukrdc_fastapi.utils.paginate import Page, paginate
from ukrdc_fastapi.utils.sort import SQLASorter

from .dependencies import _get_patientrecord

router = APIRouter()


@router.get(
    "",
    response_model=Page[ResultItemSchema],
    dependencies=[Security(auth.permission(Permissions.READ_RECORDS))],
)
def patient_results(
    patient_record: PatientRecord = Depends(_get_patientrecord),
    ukrdc3: Session = Depends(get_ukrdc3),
    service_id: list[str] | None = QueryParam([]),
    order_id: list[str] | None = QueryParam([]),
    since: datetime.datetime | None = None,
    until: datetime.datetime | None = None,
    sorter: SQLASorter = RESULT_SORTER,
    audit: Auditer = Depends(get_auditer),
):
    """Retreive a specific patient's lab orders"""
    stmt = select(ResultItem).join(LabOrder).where(LabOrder.pid == patient_record.pid)

    if service_id:
        stmt = stmt.where(ResultItem.service_id.in_(service_id))
    if order_id:
        stmt = stmt.where(ResultItem.order_id.in_(order_id))
    if since:
        stmt = stmt.where(ResultItem.observation_time >= since)
    if until:
        stmt = stmt.where(ResultItem.observation_time <= until)

    audit.add_event(
        Resource.RESULTITEMS,
        None,
        AuditOperation.READ,
        parent=audit.add_event(
            Resource.PATIENT_RECORD, patient_record.pid, AuditOperation.READ
        ),
    )

    return paginate(
        ukrdc3,
        sorter.sort(stmt).order_by(ResultItem.service_id, ResultItem.id),
    )


@router.get(
    "/trend",
    response_model=list[ResultTrendPointSchema],
    dependencies=[Security(auth.permission(Permissions.READ_RECORDS))],
)
def patient_result_trend(
    service_id: str,
    patient_record: PatientRecord = Depends(_get_patientrecord),
    ukrdc3: Session = Depends(get_ukrdc3),
    since: datetime.datetime | None = None,
    until: datetime.datetime | None = None,
    audit: Auditer = Depends(get_auditer),
):
    """Retrieve every result of one type for a patient, oldest first, for charting"""
    stmt = (
        select(ResultItem)
        .join(LabOrder)
        .where(LabOrder.pid == patient_record.pid)
        .where(ResultItem.service_id == service_id)
        .where(ResultItem.observation_time.is_not(None))
    )

    if since:
        stmt = stmt.where(ResultItem.observation_time >= since)
    if until:
        stmt = stmt.where(ResultItem.observation_time <= until)

    stmt = stmt.order_by(ResultItem.observation_time.asc())

    audit.add_event(
        Resource.RESULTITEMS,
        None,
        AuditOperation.READ,
        parent=audit.add_event(
            Resource.PATIENT_RECORD, patient_record.pid, AuditOperation.READ
        ),
    )

    return ukrdc3.scalars(stmt).all()


@router.get(
    "/{resultitem_id}",
    response_model=ResultItemSchema,
    dependencies=[Security(auth.permission(Permissions.READ_RECORDS))],
)
def patient_result(
    resultitem_id: str,
    patient_record: PatientRecord = Depends(_get_patientrecord),
    ukrdc3: Session = Depends(get_ukrdc3),
    audit: Auditer = Depends(get_auditer),
) -> ResultItem:
    """Retreive a particular lab result"""
    stmt = select(ResultItem).where(ResultItem.id == resultitem_id)
    item = ukrdc3.execute(stmt).scalar_one_or_none()

    if not item:
        raise HTTPException(404, detail="Result item not found")

    audit.add_event(
        Resource.RESULTITEM,
        resultitem_id,
        AuditOperation.READ,
        parent=audit.add_event(
            Resource.PATIENT_RECORD, patient_record.pid, AuditOperation.READ
        ),
    )

    return item


@router.delete(
    "/{resultitem_id}",
    dependencies=[Security(auth.permission(Permissions.WRITE_RECORDS))],
)
def patient_result_delete(
    resultitem_id: str,
    patient_record: PatientRecord = Depends(_get_patientrecord),
    ukrdc3: Session = Depends(get_ukrdc3),
    audit: Auditer = Depends(get_auditer),
):
    """Mark a particular lab result for deletion"""
    stmt = select(ResultItem).where(ResultItem.id == resultitem_id)
    item = ukrdc3.execute(stmt).scalar_one_or_none()

    if not item:
        raise HTTPException(404, detail="Result item not found")

    order: LabOrder | None = item.order

    ukrdc3.delete(item)
    ukrdc3.commit()

    # If the parent order has no more items, delete it too
    if order:
        stmt = select(exists().where(ResultItem.order_id == order.id))
        other_results = ukrdc3.execute(stmt).scalar()
        if not other_results:
            ukrdc3.delete(order)
            ukrdc3.commit()

    audit.add_event(
        Resource.RESULTITEM,
        resultitem_id,
        AuditOperation.DELETE,
        parent=audit.add_event(
            Resource.PATIENT_RECORD, patient_record.pid, AuditOperation.UPDATE
        ),
    )

    return Response(status_code=204)
