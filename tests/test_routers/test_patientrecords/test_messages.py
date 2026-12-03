from ukrdc_sqla.errorsdb import Message as ErrorMessage

from tests.conftest import NI_1, PID_1
from ukrdc_fastapi.config import configuration

from ...utils import days_ago

MESSAGES_URL = f"{configuration.base_url}/patientrecords/{PID_1}/messages"


def _add_feed_messages(errorsdb_session):
    """Add a UKRDC and a PV message for PID_1's patient at its unit (TSF01)"""
    for id_, source in [(101, "UKRDC"), (102, "PV")]:
        errorsdb_session.add(
            ErrorMessage(
                id=id_,
                message_id=id_,
                channel_id="00000000-0000-0000-0000-000000000000",
                received=days_ago(1),
                msg_status="RECEIVED",
                ni=NI_1,
                filename=f"FILENAME_{source}.XML",
                facility="TSF01",
                source=source,
            )
        )
    errorsdb_session.commit()


async def test_record_messages_all(client_superuser, errorsdb_session):
    _add_feed_messages(errorsdb_session)

    response = await client_superuser.get(MESSAGES_URL)

    assert response.status_code == 200
    # Default - every message for the patient at the unit, including null sources (1, 2)
    assert {item["id"] for item in response.json()["items"]} == {1, 2, 101, 102}


async def test_record_messages_feed_only(client_superuser, errorsdb_session):
    _add_feed_messages(errorsdb_session)

    response = await client_superuser.get(f"{MESSAGES_URL}?feed_only=true")

    assert response.status_code == 200
    # Only the record's own feed - not the PV message at the same unit, or null sources
    assert {item["id"] for item in response.json()["items"]} == {101}


async def test_record_messages_feed_only_no_matches(client_superuser):
    # Fixture messages 1 and 2 have no source, so nothing matches the feed
    response = await client_superuser.get(f"{MESSAGES_URL}?feed_only=true")

    assert response.status_code == 200
    assert response.json()["items"] == []
