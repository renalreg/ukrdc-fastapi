import datetime

from fastapi import APIRouter, Depends, Security
from fastapi import Query as QueryParam
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session
from starlette.status import HTTP_204_NO_CONTENT
from ukrdc_sqla.errorsdb import Message
from ukrdc_sqla.ukrdc import (
    DialysisSession,
    LabOrder,
    Medication,
    Observation,
    PatientRecord,
    ResultItem,
    Survey,
    Transplant,
    Treatment,
)
from ukrdc_sqla.utils.facilities import get_facility_parent_unit

from ukrdc_fastapi.dependencies import get_auditdb, get_errorsdb, get_jtrace, get_ukrdc3
from ukrdc_fastapi.dependencies.audit import (
    Auditer,
    AuditOperation,
    Resource,
    get_auditer,
)
from ukrdc_fastapi.dependencies.auth import (
    Permissions,
    UKRDCUser,
    auth,
    get_current_user,
)
from ukrdc_fastapi.dependencies.sorters import (
    AUDIT_SORTER,
    DIALYSIS_SESSION_SORTER,
    ERROR_SORTER,
    MEDICATION_SORTER,
    OBSERVATION_SORTER,
    SURVEY_SORTER,
    TRANSPLANT_SORTER,
    TREATMENT_SORTER,
)
from ukrdc_fastapi.permissions.messages import (
    apply_message_list_permissions,
    assert_message_permissions,
)
from ukrdc_fastapi.query.audit import select_auditevents_related_to_patientrecord
from ukrdc_fastapi.query.delete import (
    delete_patientrecord,
    summarise_delete_patientrecord,
)
from ukrdc_fastapi.query.messages import select_messages_related_to_patientrecord
from ukrdc_fastapi.schemas.audit import AuditEventSchema
from ukrdc_fastapi.schemas.delete import DeletePidRequest, DeletePIDResponseSchema
from ukrdc_fastapi.schemas.message import MessageSchema, MinimalMessageSchema
from ukrdc_fastapi.schemas.patientrecord import (
    DialysisSessionSchema,
    PatientRecordSchema,
)
from ukrdc_fastapi.schemas.patientrecord.laborder import ResultItemServiceSchema
from ukrdc_fastapi.schemas.patientrecord.medication import MedicationSchema
from ukrdc_fastapi.schemas.patientrecord.observation import (
    ObservationSchema,
    ObservationTrendPointSchema,
)
from ukrdc_fastapi.schemas.patientrecord.procedure import TransplantSchema
from ukrdc_fastapi.schemas.patientrecord.survey import SurveySchema
from ukrdc_fastapi.schemas.patientrecord.treatments import TreatmentSchema
from ukrdc_fastapi.utils.paginate import Page, paginate
from ukrdc_fastapi.utils.sort import SQLASorter

from . import (
    diagnoses,
    documents,
    export,
    laborders,
    quarterly_extracts,
    results,
    update,
)
from .dependencies import _get_patientrecord

router = APIRouter(tags=["Patient Records"])
router.include_router(export.router, prefix="/{pid}/export")
router.include_router(update.router, prefix="/{pid}/update")
router.include_router(results.router, prefix="/{pid}/results")
router.include_router(laborders.router, prefix="/{pid}/laborders")
router.include_router(documents.router, prefix="/{pid}/documents")
router.include_router(diagnoses.router, prefix="/{pid}/diagnoses")

router.include_router(quarterly_extracts.router, prefix="/{pid}/quarterly_extract")


# Self-resources


@router.get(
    "/{pid}",
    response_model=PatientRecordSchema,
    dependencies=[Security(auth.permission(Permissions.READ_RECORDS))],
)
def patient(
    patient_record: PatientRecord = Depends(_get_patientrecord),
    jtrace: Session = Depends(get_jtrace),
    audit: Auditer = Depends(get_auditer),
):
    """Retreive a specific patient record"""
    # For some reason the fastAPI response_model doesn't call our master_record_compute
    # validator, meaning we don't get a populated master record unless we explicitly
    # call it here.
    record: PatientRecordSchema = PatientRecordSchema.from_orm_with_master_record(
        patient_record, jtrace
    )
    audit.add_event(Resource.PATIENT_RECORD, patient_record.pid, AuditOperation.READ)
    return record


@router.get(
    "/{pid}/audit",
    response_model=Page[AuditEventSchema],
    dependencies=[Security(auth.permission(Permissions.READ_RECORDS_AUDIT))],
)
def patient_audit(
    patient_record: PatientRecord = Depends(_get_patientrecord),
    ukrdc3: Session = Depends(get_ukrdc3),
    auditdb: Session = Depends(get_auditdb),
    resource: Resource | None = None,
    operation: AuditOperation | None = None,
    since: datetime.datetime | None = None,
    until: datetime.datetime | None = None,
    sorter: SQLASorter = AUDIT_SORTER,
):
    """
    Retreive a page of audit events related to a particular master record.
    """
    page = paginate(
        auditdb,
        sorter.sort(
            select_auditevents_related_to_patientrecord(
                patient_record,
                resource=resource,
                operation=operation,
                since=since,
                until=until,
            )
        ),
    )

    for item in page.items:  # type: ignore
        item.populate_identifiers(None, ukrdc3)

    return page


@router.get(
    "/{pid}/messages",
    response_model=Page[MessageSchema],
    dependencies=[Security(auth.permission(Permissions.READ_RECORDS))],
)
def patient_messages(
    patient_record: PatientRecord = Depends(_get_patientrecord),
    since: datetime.datetime | None = None,
    until: datetime.datetime | None = None,
    status: list[str] | None = QueryParam(None),
    channel: list[str] | None = QueryParam(None),
    feed_only: bool = False,
    user: UKRDCUser = Security(get_current_user),
    errorsdb: Session = Depends(get_errorsdb),
    sorter: SQLASorter = ERROR_SORTER,
    audit: Auditer = Depends(get_auditer),
):
    """
    Retreive a list of messages related to a particular patient record.
    By default returns message created within the last 365 days.

    If `feed_only` is true, only messages whose source matches the record's
    sending extract are returned.
    """
    stmt = select_messages_related_to_patientrecord(
        patient_record,
        statuses=status,
        channels=channel,
        since=since,
        until=until,
        sending_extract=(patient_record.sendingextract if feed_only else None),
    )
    stmt = apply_message_list_permissions(stmt, user)

    # Add audit events
    audit.add_event(
        Resource.MESSAGES,
        None,
        AuditOperation.READ,
        parent=audit.add_event(
            Resource.PATIENT_RECORD, patient_record.pid, AuditOperation.READ
        ),
    )
    return paginate(errorsdb, sorter.sort(stmt))


# @router.get(
#     "/{pid}/messages",
#     response_model=FeedMessagesPage,
#     dependencies=[Security(auth.permission(Permissions.READ_RECORDS))],
# )
# def patient_messages(
#     patient_record: PatientRecord = Depends(_get_patientrecord),
#     since: datetime.datetime | None = None,
#     until: datetime.datetime | None = None,
#     status: list[str] | None = QueryParam(None),
#     channel: list[str] | None = QueryParam(None),
#     feed_filter: Literal["auto", "feed", "all"] = "all",
#     user: UKRDCUser = Security(get_current_user),
#     errorsdb: Session = Depends(get_errorsdb),
#     sorter: SQLASorter = ERROR_SORTER,
#     audit: Auditer = Depends(get_auditer),
# ):
#     """
#     Retreive a list of messages related to a particular patient record.
#     By default returns message created within the last 365 days.

#     `feed_filter` controls filtering by the record's feed:
#     - all: all messages for the patient at the record's facility (default)
#     - feed: only messages whose source matches the record's sending extract
#     - auto: feed if any such messages exist, otherwise all (for the initial frontend request)
#     """

#     def build_stmt(sending_extract: str | None = None):
#         stmt = select_messages_related_to_patientrecord(
#             patient_record,
#             statuses=status,
#             channels=channel,
#             since=since,
#             until=until,
#             sending_extract=sending_extract,
#         )
#         return apply_message_list_permissions(stmt, user)

#     feed_specific = False
#     if feed_filter == "feed":
#         feed_specific = True
#     elif feed_filter == "auto":
#         # Older messages may have no source, so only filter if there's at least one match
#         first_feed_message = errorsdb.scalars(
#             build_stmt(patient_record.sendingextract).limit(1)
#         ).first()
#         feed_specific = first_feed_message is not None

#     stmt = build_stmt(patient_record.sendingextract if feed_specific else None)

#     # Add audit events
#     audit.add_event(
#         Resource.MESSAGES,
#         None,
#         AuditOperation.READ,
#         parent=audit.add_event(
#             Resource.PATIENT_RECORD, patient_record.pid, AuditOperation.READ
#         ),
#     )
#     return paginate(
#         errorsdb,
#         sorter.sort(stmt),
#         additional_data={"feed_specific": feed_specific},
#     )


@router.get(
    "/{pid}/latest_message",
    response_model=MinimalMessageSchema,
    responses={204: {"model": None}},
    dependencies=[Security(auth.permission(Permissions.READ_RECORDS))],
)
def patient_record_latest_message(
    patient_record: PatientRecord = Depends(_get_patientrecord),
    user: UKRDCUser = Security(get_current_user),
    errorsdb: Session = Depends(get_errorsdb),
):
    """
    Retreive a minimal representation of the latest file received for the patient,
    if received within the last year."""

    # Get messages related to the master record
    stmt = (
        select_messages_related_to_patientrecord(
            patient_record,
            since=datetime.datetime.now(datetime.UTC) - datetime.timedelta(days=365),
        )
        .where(Message.facility != "TRACING")
        .where(Message.filename.isnot(None))
    )
    stmt = apply_message_list_permissions(stmt, user)

    # Sort by received date
    stmt = stmt.order_by(Message.received.desc())

    # Get latest message
    latest = errorsdb.scalars(stmt).first()

    if not latest:
        return Response(status_code=HTTP_204_NO_CONTENT)

    assert_message_permissions(latest, user)

    return latest


@router.post(
    "/{pid}/delete",
    dependencies=[
        Security(
            auth.permission([Permissions.READ_RECORDS, Permissions.DELETE_RECORDS])
        )
    ],
)
def patient_delete(
    patient_record: PatientRecord = Depends(_get_patientrecord),
    ukrdc3: Session = Depends(get_ukrdc3),
    jtrace: Session = Depends(get_jtrace),
    audit: Auditer = Depends(get_auditer),
    args: DeletePidRequest | None = None,
):
    """Delete a specific patient record and all its associated data"""
    summary: DeletePIDResponseSchema
    audit_op: AuditOperation

    if args and args.hash:
        summary = delete_patientrecord(patient_record, ukrdc3, jtrace, args.hash)
        audit_op = AuditOperation.DELETE
    else:
        summary = summarise_delete_patientrecord(patient_record, jtrace)
        audit_op = AuditOperation.READ

    record_audit = audit.add_event(
        Resource.PATIENT_RECORD, patient_record.pid, audit_op
    )
    if summary.empi:
        for person in summary.empi.persons:
            audit.add_event(Resource.PERSON, person.id, audit_op, parent=record_audit)
        for master_record in summary.empi.master_records:
            audit.add_event(
                Resource.MASTER_RECORD, master_record.id, audit_op, parent=record_audit
            )

    return summary


# Internal resources


@router.get(
    "/{pid}/medications",
    response_model=list[MedicationSchema],
    dependencies=[Security(auth.permission(Permissions.READ_RECORDS))],
)
def patient_medications(
    patient_record: PatientRecord = Depends(_get_patientrecord),
    ukrdc3: Session = Depends(get_ukrdc3),
    sorter: SQLASorter = MEDICATION_SORTER,
    audit: Auditer = Depends(get_auditer),
):
    """Retreive a specific patient's medications"""
    stmt = select(Medication).where(Medication.pid == patient_record.pid)

    audit.add_event(
        Resource.MEDICATIONS,
        None,
        AuditOperation.READ,
        parent=audit.add_event(
            Resource.PATIENT_RECORD, patient_record.pid, AuditOperation.READ
        ),
    )

    return ukrdc3.scalars(sorter.sort(stmt)).all()


# Treatments


@router.get(
    "/{pid}/treatments",
    response_model=list[TreatmentSchema],
    dependencies=[Security(auth.permission(Permissions.READ_RECORDS))],
)
def patient_treatments(
    patient_record: PatientRecord = Depends(_get_patientrecord),
    ukrdc3: Session = Depends(get_ukrdc3),
    sorter: SQLASorter = TREATMENT_SORTER,
    audit: Auditer = Depends(get_auditer),
):
    """Retreive a specific patient's treatments"""
    stmt = select(Treatment).where(Treatment.pid == patient_record.pid)
    treatments = ukrdc3.scalars(sorter.sort(stmt)).all()

    # Collect facility codes from treatments to find any satellite relationships
    facility_codes = {
        t.healthcarefacilitycode for t in treatments if t.healthcarefacilitycode
    }

    parent_lookup = get_facility_parent_unit(ukrdc3, facility_codes)

    audit.add_event(
        Resource.TREATMENTS,
        None,
        AuditOperation.READ,
        parent=audit.add_event(
            Resource.PATIENT_RECORD, patient_record.pid, AuditOperation.READ
        ),
    )

    result = []
    for t in treatments:
        treatment_parent_unit = (
            parent_lookup.get(t.healthcarefacilitycode) or t.healthcarefacilitycode
        )
        schema = TreatmentSchema.model_validate(t)
        schema.isexternallocation = (
            treatment_parent_unit != patient_record.sendingfacility
        )
        result.append(schema)

    return result


@router.get(
    "/{pid}/transplants",
    response_model=list[TransplantSchema],
    dependencies=[Security(auth.permission(Permissions.READ_RECORDS))],
)
def patient_transplants(
    patient_record: PatientRecord = Depends(_get_patientrecord),
    ukrdc3: Session = Depends(get_ukrdc3),
    sorter: SQLASorter = TRANSPLANT_SORTER,
    audit: Auditer = Depends(get_auditer),
):
    """Retreive a specific patient's transplant procedures"""
    stmt = select(Transplant).where(Transplant.pid == patient_record.pid)

    audit.add_event(
        Resource.TRANSPLANTS,
        None,
        AuditOperation.READ,
        parent=audit.add_event(
            Resource.PATIENT_RECORD, patient_record.pid, AuditOperation.READ
        ),
    )

    return ukrdc3.scalars(sorter.sort(stmt)).all()


@router.get(
    "/{pid}/surveys",
    response_model=list[SurveySchema],
    dependencies=[Security(auth.permission(Permissions.READ_RECORDS))],
)
def patient_surveys(
    patient_record: PatientRecord = Depends(_get_patientrecord),
    ukrdc3: Session = Depends(get_ukrdc3),
    sorter: SQLASorter = SURVEY_SORTER,
    audit: Auditer = Depends(get_auditer),
):
    """Retreive a specific patient's surveys"""
    stmt = select(Survey).where(Survey.pid == patient_record.pid)

    audit.add_event(
        Resource.SURVEYS,
        None,
        AuditOperation.READ,
        parent=audit.add_event(
            Resource.PATIENT_RECORD, patient_record.pid, AuditOperation.READ
        ),
    )

    return ukrdc3.scalars(sorter.sort(stmt)).all()


@router.get(
    "/{pid}/observations",
    response_model=Page[ObservationSchema],
    dependencies=[Security(auth.permission(Permissions.READ_RECORDS))],
)
def patient_observations(
    patient_record: PatientRecord = Depends(_get_patientrecord),
    ukrdc3: Session = Depends(get_ukrdc3),
    code: list[str] | None = QueryParam([]),
    sorter: SQLASorter = OBSERVATION_SORTER,
    audit: Auditer = Depends(get_auditer),
):
    """Retreive a specific patient's lab orders"""
    stmt = select(Observation).where(Observation.pid == patient_record.pid)

    if code:
        stmt = stmt.where(Observation.observation_code.in_(code))

    audit.add_event(
        Resource.OBSERVATIONS,
        None,
        AuditOperation.READ,
        parent=audit.add_event(
            Resource.PATIENT_RECORD, patient_record.pid, AuditOperation.READ
        ),
    )

    return paginate(ukrdc3, sorter.sort(stmt))


@router.get(
    "/{pid}/observations/trend",
    response_model=list[ObservationTrendPointSchema],
    dependencies=[Security(auth.permission(Permissions.READ_RECORDS))],
)
def patient_observation_trend(
    code: str,
    patient_record: PatientRecord = Depends(_get_patientrecord),
    ukrdc3: Session = Depends(get_ukrdc3),
    audit: Auditer = Depends(get_auditer),
):
    """Retrieve every observation of one type for a patient, oldest first, for charting"""
    stmt = (
        select(Observation)
        .where(Observation.pid == patient_record.pid)
        .where(Observation.observation_code == code)
        .where(Observation.observation_time.is_not(None))
        .order_by(Observation.observation_time.asc())
    )

    audit.add_event(
        Resource.OBSERVATIONS,
        None,
        AuditOperation.READ,
        parent=audit.add_event(
            Resource.PATIENT_RECORD, patient_record.pid, AuditOperation.READ
        ),
    )

    return ukrdc3.scalars(stmt).all()


@router.get(
    "/{pid}/dialysissessions",
    response_model=Page[DialysisSessionSchema],
    dependencies=[Security(auth.permission(Permissions.READ_RECORDS))],
)
def patient_dialysis_sessions(
    patient_record: PatientRecord = Depends(_get_patientrecord),
    ukrdc3: Session = Depends(get_ukrdc3),
    sorter: SQLASorter = DIALYSIS_SESSION_SORTER,
    audit: Auditer = Depends(get_auditer),
):
    """Retreive a specific patient's lab orders"""
    stmt = select(DialysisSession).where(DialysisSession.pid == patient_record.pid)

    audit.add_event(
        Resource.DIALYSISSESSIONS,
        None,
        AuditOperation.READ,
        parent=audit.add_event(
            Resource.PATIENT_RECORD, patient_record.pid, AuditOperation.READ
        ),
    )

    return paginate(ukrdc3, sorter.sort(stmt))


# Available codes used to filter other resources


@router.get(
    "/{pid}/observation_codes",
    response_model=list[str],
    dependencies=[Security(auth.permission(Permissions.READ_RECORDS))],
)
def patient_observation_codes(
    patient_record: PatientRecord = Depends(_get_patientrecord),
    ukrdc3: Session = Depends(get_ukrdc3),
):
    """Retreive a list of observation codes available for a specific patient"""
    stmt = (
        select(Observation.observation_code)
        .where(Observation.pid == patient_record.pid)
        .distinct()
    )
    return ukrdc3.scalars(stmt).all()


@router.get(
    "/{pid}/result_services",
    response_model=list[ResultItemServiceSchema],
    dependencies=[Security(auth.permission(Permissions.READ_RECORDS))],
)
def patient_result_services(
    patient_record: PatientRecord = Depends(_get_patientrecord),
    ukrdc3: Session = Depends(get_ukrdc3),
):
    """Retreive a list of resultitem services available for a specific patient"""
    stmt = (
        select(ResultItem)
        .join(LabOrder)
        .where(LabOrder.pid == patient_record.pid)
        .ext(distinct_on(ResultItem.service_id))
    )

    services = ukrdc3.scalars(stmt).all()

    return [
        ResultItemServiceSchema(
            id=item.service_id,
            description=item.service_id_description,
            standard=item.service_id_std,
        )
        for item in services
    ]
