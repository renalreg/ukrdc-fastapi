from datetime import datetime

from tests.conftest import NI_1, UKRDCID_1, create_basic_patient
from ukrdc_fastapi.config import configuration

ALLOWED_PID = "PYTEST01MB"


def _commit_allowed_record(ukrdc3, jtrace):
    """
    Create a record type that allows demographics updates (a PKB membership)
    """
    create_basic_patient(
        7,
        ALLOWED_PID,
        UKRDCID_1,
        NI_1,
        "PKB",
        "UKRDC",
        "00000000G",
        "Test",
        "Patient",
        datetime(1984, 3, 17),
        ukrdc3,
        jtrace,
    )


async def test_record_update_demographics(
    ukrdc3_session, jtrace_session, client_superuser
):
    _commit_allowed_record(ukrdc3_session, jtrace_session)

    demographics = {
        "name": {
            "family": "NEWFAMILY",
            "given": "NEWGIVEN",
        },
        "birth_time": "1985-01-01T00:00:00",
        "gender": "9",
        "address": {
            "street": "1 TEST STREET",
            "town": "TEST TOWN",
            "county": "TESTFORDSHIRE",
            "postcode": "XX0 1TT",
            "country_code": "GB",
            "country_description": "United Kingdom",
        },
    }
    response = await client_superuser.post(
        f"{configuration.base_url}/patientrecords/{ALLOWED_PID}/update/demographics",
        json=demographics,
    )

    assert response.status_code == 200
    assert (
        response.json().get("message")
        == """
<?xml version="1.0" encoding="UTF-8"?>
<ns0:PatientRecord xmlns:ns0="http://www.rixg.org.uk/"><SendingFacility>PKB</SendingFacility><SendingExtract>UKRDC</SendingExtract><Patient><PatientNumbers><PatientNumber><Number>888888888</Number><Organization>NHS</Organization><NumberType>NI</NumberType></PatientNumber></PatientNumbers><Names><Name use="L"><Family>NEWFAMILY</Family><Given>NEWGIVEN</Given></Name></Names><BirthTime>1985-01-01T00:00:00</BirthTime><Gender>9</Gender><Addresses><Address><Street>1 TEST STREET</Street><Town>TEST TOWN</Town><County>TESTFORDSHIRE</County><Postcode>XX0 1TT</Postcode><Country><CodingStandard>ISO3166-1</CodingStandard><Code>GB</Code><Description>United Kingdom</Description></Country></Address></Addresses></Patient></ns0:PatientRecord>
    """.strip()
    )


async def test_record_update_demographics_no_address(
    ukrdc3_session, jtrace_session, client_superuser
):
    _commit_allowed_record(ukrdc3_session, jtrace_session)

    demographics = {
        "name": {
            "family": "NEWFAMILY",
            "given": "NEWGIVEN",
        },
        "birth_time": "1985-01-01T00:00:00",
        "gender": "9",
    }
    response = await client_superuser.post(
        f"{configuration.base_url}/patientrecords/{ALLOWED_PID}/update/demographics",
        json=demographics,
    )

    # assert response.status_code == 200
    assert (
        response.json().get("message")
        == """
<?xml version="1.0" encoding="UTF-8"?>
<ns0:PatientRecord xmlns:ns0="http://www.rixg.org.uk/"><SendingFacility>PKB</SendingFacility><SendingExtract>UKRDC</SendingExtract><Patient><PatientNumbers><PatientNumber><Number>888888888</Number><Organization>NHS</Organization><NumberType>NI</NumberType></PatientNumber></PatientNumbers><Names><Name use="L"><Family>NEWFAMILY</Family><Given>NEWGIVEN</Given></Name></Names><BirthTime>1985-01-01T00:00:00</BirthTime><Gender>9</Gender></Patient></ns0:PatientRecord>
    """.strip()
    )


async def test_record_update_demographics_denied(client_authenticated):
    response = await client_authenticated.post(
        f"{configuration.base_url}/patientrecords/PYTEST03PV/update/demographics",
        json={},
    )
    assert response.status_code == 403


async def test_record_update_demographics_record_type_not_allowed(client_superuser):
    response = await client_superuser.post(
        f"{configuration.base_url}/patientrecords/PYTEST01PV/update/demographics",
        json={},
    )
    assert response.status_code == 400
    assert "Cannot update demographics" in response.json()["detail"]
