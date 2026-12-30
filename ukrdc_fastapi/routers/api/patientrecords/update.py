from fastapi import APIRouter, Depends, HTTPException, Security
from mirth_client.mirth import MirthAPI
from redis import Redis
from ukrdc_sqla.ukrdc import PatientRecord

from ukrdc_fastapi.dependencies import get_mirth, get_redis
from ukrdc_fastapi.dependencies.audit import (
    Auditer,
    AuditOperation,
    Resource,
    get_auditer,
)
from ukrdc_fastapi.dependencies.auth import Permissions, auth
from ukrdc_fastapi.exceptions import RecordTypeError
from ukrdc_fastapi.query.mirth.rda import update_patient_demographics
from ukrdc_fastapi.schemas.requests import DemographicUpdateRequest
from ukrdc_fastapi.utils.mirth import MirthMessageResponseSchema

from .dependencies import _get_patientrecord

router = APIRouter(tags=["Patient Records/Update"])


@router.post(
    "/demographics",
    response_model=MirthMessageResponseSchema,
    dependencies=[Security(auth.permission(Permissions.WRITE_RECORDS))],
)
async def patient_update_demographics(
    demographics: DemographicUpdateRequest,
    patient_record: PatientRecord = Depends(_get_patientrecord),
    mirth: MirthAPI = Depends(get_mirth),
    redis: Redis = Depends(get_redis),
    audit: Auditer = Depends(get_auditer),
):
    """
    Update the demographic data of a given patient record

    Args:
        demographics (DemographicUpdateSchema): [description]
        patient_record (PatientRecord, optional): [description]. Defaults to Depends(_get_patientrecord).
        mirth (MirthAPI, optional): [description]. Defaults to Depends(get_mirth).
        redis (Redis, optional): [description]. Defaults to Depends(get_redis).
        audit (Auditer, optional): [description]. Defaults to Depends(get_auditer).

    Returns:
        [type]: [description]
    """
    try:
        response = await update_patient_demographics(
            patient_record,
            demographics.name,
            demographics.birth_time,
            demographics.gender,
            demographics.address,
            mirth,
            redis,
        )
    except RecordTypeError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    audit.add_event(Resource.PATIENT_RECORD, patient_record.pid, AuditOperation.UPDATE)
    return response
