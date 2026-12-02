from datetime import datetime

from ukrdc_sqla.empi import MasterRecord

from tests.utils import create_basic_patient
from ukrdc_fastapi.query import patientrecords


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


def test_get_patientrecords_related_to_masterrecord(ukrdc3_session, jtrace_session):
    _create_related_records(ukrdc3_session, jtrace_session)

    stmt = patientrecords.select_patientrecords_related_to_masterrecord(
        jtrace_session.get(MasterRecord, 105), jtrace_session
    )
    records = ukrdc3_session.scalars(stmt).all()

    assert {record.pid for record in records} == {
        "PYTEST02T1",
        "PYTEST02T2",
        "PYTEST02T3",
        "PYTEST02T4",
    }


def test_get_patientrecords_related_to_ni(ukrdc3_session, jtrace_session):
    _create_related_records(ukrdc3_session, jtrace_session)

    stmt = patientrecords.select_patientrecords_related_to_ni("888888851")
    records = ukrdc3_session.scalars(stmt).all()

    assert {record.pid for record in records} == {
        "PYTEST02T1",
        "PYTEST02T2",
        "PYTEST02T3",
        "PYTEST02T4",
    }


# TODO: Test records related to UKRDCID
