import datetime

import pytest
from ukrdc_sqla.ukrdc import PatientRecord

from tests.conftest import NI_1, UKRDCID_1, create_basic_patient
from ukrdc_fastapi.query.mirth import rda
from ukrdc_fastapi.schemas.patientrecord.patient import AddressSchema, NameSchema


@pytest.mark.asyncio
async def test_create_pkb_membership(
    ukrdc3_session, jtrace_session, redis_session, mirth_session
):
    # Demographics can only be updated on allowed record types
    create_basic_patient(
        7,
        "PYTEST01MB",
        UKRDCID_1,
        NI_1,
        "PKB",
        "UKRDC",
        "00000000G",
        "Test",
        "Patient",
        datetime.datetime(1984, 3, 17),
        ukrdc3_session,
        jtrace_session,
    )
    record = ukrdc3_session.get(PatientRecord, "PYTEST01MB")

    response = await rda.update_patient_demographics(
        record,
        NameSchema(given="NEWGIVEN", family="NEWFAMILY"),
        datetime.datetime(1985, 1, 1),
        "9",
        AddressSchema(postcode="XX0 1TT"),
        mirth_session,
        redis_session,
    )
    assert response.status == "success"
    assert (
        response.message
        == """
<?xml version="1.0" encoding="UTF-8"?>
<ns0:PatientRecord xmlns:ns0="http://www.rixg.org.uk/"><SendingFacility>PKB</SendingFacility><SendingExtract>UKRDC</SendingExtract><Patient><PatientNumbers><PatientNumber><Number>888888888</Number><Organization>NHS</Organization><NumberType>NI</NumberType></PatientNumber></PatientNumbers><Names><Name use="L"><Family>NEWFAMILY</Family><Given>NEWGIVEN</Given></Name></Names><BirthTime>1985-01-01T00:00:00</BirthTime><Gender>9</Gender><Addresses><Address><Postcode>XX0 1TT</Postcode></Address></Addresses></Patient></ns0:PatientRecord>
    """.strip()
    )
