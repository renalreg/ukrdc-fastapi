from datetime import datetime

from tests.utils import create_basic_patient
from ukrdc_fastapi.config import configuration


def _create_related_records(ukrdc3_session, jtrace_session):
    ukrdcid = "999999511"
    f1 = "TSF01"
    f2 = "TSF02"
    dob = datetime(1975, 10, 9)
    # Own NHS number rather than patient 4's (888888885), so these records
    # share JTRACE master records only with each other
    nhs = "888888851"
    given = "GIVENNAME5"
    family = "FAMILYNAME5"

    # Local IDs must be unique per (sendingfacility, sendingextract), and
    # conftest already uses 00000000A/00000000B at TSF01 and TSF02

    # Basic record under facility 1
    create_basic_patient(
        105,
        "PYTEST02T1",
        ukrdcid,
        nhs,
        f1,
        "UKRDC",
        "00000000C",
        family,
        given,
        dob,
        ukrdc3_session,
        jtrace_session,
    )

    # Basic record under facility 1
    create_basic_patient(
        106,
        "PYTEST02T2",
        ukrdcid,
        nhs,
        f1,
        "UKRDC",
        "00000000D",
        family,
        given,
        dob,
        ukrdc3_session,
        jtrace_session,
    )

    # Basic record under facility 2
    create_basic_patient(
        107,
        "PYTEST02T3",
        ukrdcid,
        nhs,
        f2,
        "UKRDC",
        "00000000E",
        family,
        given,
        dob,
        ukrdc3_session,
        jtrace_session,
    )

    # PKB membership record
    create_basic_patient(
        108,
        "PYTEST02T4",
        ukrdcid,
        nhs,
        "PKB",
        "UKRDC",
        "00000000F",
        family,
        given,
        dob,
        ukrdc3_session,
        jtrace_session,
    )


async def test_get_record_superuser_direct(
    client_superuser, ukrdc3_session, jtrace_session
):
    # Direct permission to view record via sendingfacility
    _create_related_records(ukrdc3_session, jtrace_session)

    response = await client_superuser.get(
        f"{configuration.base_url}/patientrecords/PYTEST02T1"
    )
    assert response.status_code == 200


async def test_get_record_superuser_indirect(
    client_superuser, ukrdc3_session, jtrace_session
):
    # Indirect permissions, record sendingfacility is a multi-facility PKB membership
    _create_related_records(ukrdc3_session, jtrace_session)

    response = await client_superuser.get(
        f"{configuration.base_url}/patientrecords/PYTEST02T4"
    )
    assert response.status_code == 200


async def test_get_record_user_direct(
    client_authenticated, ukrdc3_session, jtrace_session
):
    # Direct permission to view record via sendingfacility
    _create_related_records(ukrdc3_session, jtrace_session)

    response = await client_authenticated.get(
        f"{configuration.base_url}/patientrecords/PYTEST02T1"
    )
    assert response.status_code == 200


async def test_get_record_user_indirect(
    client_authenticated, ukrdc3_session, jtrace_session
):
    # Indirect permissions, record sendingfacility is a multi-facility PKB membership
    _create_related_records(ukrdc3_session, jtrace_session)

    response = await client_authenticated.get(
        f"{configuration.base_url}/patientrecords/PYTEST02T4"
    )
    assert response.status_code == 200


async def test_get_record_user_direct_denied(
    client_authenticated, ukrdc3_session, jtrace_session
):
    # Direct permission to view record via sendingfacility denied
    _create_related_records(ukrdc3_session, jtrace_session)

    response = await client_authenticated.get(
        f"{configuration.base_url}/patientrecords/PYTEST02T3"
    )
    assert response.status_code == 403


async def test_record_missing(client_superuser):
    response = await client_superuser.get(
        f"{configuration.base_url}/patientrecords/PYTEST01:PV:MISSING"
    )
    assert response.status_code == 404
