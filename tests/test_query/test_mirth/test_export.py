import re

from ukrdc_sqla.ukrdc import PatientRecord, ProgramMembership

from tests.utils import days_ago
from ukrdc_fastapi.query.mirth import export


def _msg_type(message: str) -> str:
    return re.search(r"<msg_type>(.*?)</msg_type>", message).group(1)


async def test_export_all_to_pv(ukrdc3_session, redis_session, mirth_session):
    response = await export.export_all_to_pv(
        ukrdc3_session.get(PatientRecord, "PYTEST01PV"),
        mirth_session,
        redis_session,
    )
    assert response.status == "success"
    assert (
        response.message
        == "<result><pid>PYTEST01PV</pid><tests>FULL</tests><documents>FULL</documents></result>"
    )


async def test_record_export_tests(ukrdc3_session, redis_session, mirth_session):
    response = await export.export_tests_to_pv(
        ukrdc3_session.get(PatientRecord, "PYTEST01PV"),
        mirth_session,
        redis_session,
    )
    assert response.status == "success"
    assert (
        response.message == "<result><pid>PYTEST01PV</pid><tests>FULL</tests></result>"
    )


async def test_record_export_docs(ukrdc3_session, redis_session, mirth_session):
    response = await export.export_docs_to_pv(
        ukrdc3_session.get(PatientRecord, "PYTEST01PV"),
        mirth_session,
        redis_session,
    )
    assert response.status == "success"
    assert (
        response.message
        == "<result><pid>PYTEST01PV</pid><documents>FULL</documents></result>"
    )


async def test_record_export_radar(ukrdc3_session, redis_session, mirth_session):
    response = await export.export_all_to_radar(
        ukrdc3_session.get(PatientRecord, "PYTEST01PV"),
        mirth_session,
        redis_session,
    )
    assert response.status == "success"
    assert response.message == "<result><pid>PYTEST01PV</pid></result>"


async def test_export_all_to_mrc(ukrdc3_session, redis_session, mirth_session):
    # Ensure MRC membership
    pid_1 = "PYTEST01PV"
    membership = ProgramMembership(
        id="MEMBERSHIP_MRC",
        pid=pid_1,
        programname="MRC",
        fromtime=days_ago(365),
        totime=None,
    )
    ukrdc3_session.add(membership)
    ukrdc3_session.commit()

    response = await export.export_all_to_mrc(
        ukrdc3_session.get(PatientRecord, "PYTEST01PV"),
        ukrdc3_session,
        mirth_session,
        redis_session,
    )

    assert response.status == "success"
    assert response.message == "<result><pid>PYTEST01PV</pid></result>"


async def test_record_export_pkb(ukrdc3_session, redis_session, mirth_session):
    # Ensure PKB membership
    pid_1 = "PYTEST01PV"
    membership = ProgramMembership(
        id="MEMBERSHIP_PKB",
        pid=pid_1,
        programname="PKB",
        fromtime=days_ago(365),
        totime=None,
    )
    ukrdc3_session.add(membership)
    ukrdc3_session.commit()

    # Store responses
    messages = []

    # Iterate over each message response
    for response in await export.export_all_to_pkb(
        ukrdc3_session.get(PatientRecord, pid_1),
        ukrdc3_session,
        mirth_session,
        redis_session,
    ):
        messages.append(response.message)
        assert response.status == "success"

    expected = [
        "<result><msg_type>ADT_A28</msg_type><pid>PYTEST01PV</pid></result>",
        "<result><msg_type>MDM_T02_CP</msg_type><pid>PYTEST01PV</pid></result>",
        "<result><msg_type>MDM_T02_DOC</msg_type><pid>PYTEST01PV</pid><id>DOCUMENT_PDF</id></result>",
        "<result><msg_type>MDM_T02_DOC</msg_type><pid>PYTEST01PV</pid><id>DOCUMENT_TXT</id></result>",
        "<result><msg_type>ORU_R01_LAB</msg_type><pid>PYTEST01PV</pid><id>LABORDER1</id></result>",
        "<result><msg_type>ORU_R01_LAB</msg_type><pid>PYTEST01PV</pid><id>LABORDER2</id></result>",
        "<result><msg_type>ORU_R01_OBS</msg_type><pid>PYTEST01PV</pid><id>OBSERVATION1</id></result>",
        "<result><msg_type>ORU_R01_OBS</msg_type><pid>PYTEST01PV</pid><id>OBSERVATION_DIA_1</id></result>",
        "<result><msg_type>ORU_R01_OBS</msg_type><pid>PYTEST01PV</pid><id>OBSERVATION_SYS_1</id></result>",
    ]

    # Message types are sent in a fixed order, but the order of items within a
    # type comes from the database and depends on its collation (Windows sorts
    # OBSERVATION_DIA_1 before OBSERVATION1, Linux the other way round)
    assert [_msg_type(m) for m in messages] == [_msg_type(m) for m in expected]
    assert sorted(messages) == sorted(expected)
