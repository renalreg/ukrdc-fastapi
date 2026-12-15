import datetime

from mirth_client.mirth import MirthAPI
from redis import Redis
from ukrdc_sqla.ukrdc import PatientRecord

from ukrdc_fastapi.query.mirth.base import safe_send_mirth_message_to_name
from ukrdc_fastapi.schemas.patientrecord.patient import (
    AddressSchema,
    GenderType,
    NameSchema,
)
from ukrdc_fastapi.utils.mirth import MirthMessageResponseSchema
from ukrdc_fastapi.utils.mirth.messages.rda import build_demographic_update_message
from ukrdc_fastapi.utils.records import record_allows_demographics_update

from ukrdc_fastapi.exceptions import RecordTypeError


async def update_patient_demographics(
    record: PatientRecord,
    name: NameSchema | None,
    birth_time: datetime.datetime | None,
    gender: GenderType | None,
    address: AddressSchema | None,
    mirth: MirthAPI,
    redis: Redis,
) -> MirthMessageResponseSchema:
    """
    Update the demographic data of a given patient record

    Args:
        record (PatientRecord): Base patient record to update
        name (Optional[NameSchema]): New name to set
        birth_time (Optional[datetime.date]): New date of birth to set
        gender (Optional[GenderType]): New gender code to set
        address (Optional[AddressSchema]): New address to set
        mirth (MirthAPI): Mirth API session
        redis (Redis): Redis session

    Returns:
        MirthMessageResponseSchema: Mirth message response
    """

    if not record_allows_demographics_update(record):
        raise RecordTypeError(
            f"Cannot update demographics of a {record.sendingfacility}/{record.sendingextract} record"
        )

    return await safe_send_mirth_message_to_name(
        "Generic RDA Inbound",
        build_demographic_update_message(record, name, birth_time, gender, address),
        mirth,
        redis,
    )
