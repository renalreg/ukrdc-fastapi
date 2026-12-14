import datetime

from ukrdc_sqla.ukrdc import LabOrder, ResultItem

from ukrdc_fastapi.config import configuration
from ukrdc_fastapi.schemas.patientrecord.laborder import (
    ResultItemSchema,
    ResultTrendPointSchema,
)


async def test_record_resultitems(client_superuser):
    response = await client_superuser.get(
        f"{configuration.base_url}/patientrecords/PYTEST01PV/results"
    )
    assert response.status_code == 200

    items = response.json().get("items", [])
    assert len(items) > 0
    assert [ResultItemSchema(**x) for x in items]


async def test_resultitems_list_filtered_service_id(client_superuser):
    # Filter by NI
    response = await client_superuser.get(
        f"{configuration.base_url}/patientrecords/PYTEST01PV/results?service_id=SERVICE_ID_2"
    )
    assert response.status_code == 200


async def test_resultitems_list_order(client_superuser, ukrdc3_session):
    # Results are sorted by observation time (newest first),
    # then alphabetically by type (service ID), then by result ID
    newer = datetime.datetime(2026, 1, 2, 9, 0)
    older = datetime.datetime(2026, 1, 1, 9, 0)
    ukrdc3_session.add(
        LabOrder(
            id="LABORDER_ORDERING",
            enteredatcode="TSF02",
            pid="PYTEST01PV",
            externalid="EXTERNAL_ID_ORDERING",
            ordercategorycode="ORDER_CATEGORY",
            specimencollectedtime=older,
        )
    )
    # Inserted out of order, so the test fails if the sort is removed
    results = [
        ("RESULTITEM_ORDERING_4", "SERVICE_ID_A", newer),
        ("RESULTITEM_ORDERING_1", "SERVICE_ID_C", newer),
        ("RESULTITEM_ORDERING_3", "SERVICE_ID_B", newer),
        ("RESULTITEM_ORDERING_2", "SERVICE_ID_A", newer),
        ("RESULTITEM_ORDERING_5", "SERVICE_ID_A", older),
    ]
    for result_id, service_id, observation_time in results:
        ukrdc3_session.add(
            ResultItem(
                id=result_id,
                order_id="LABORDER_ORDERING",
                serviceidcodestd="SERVICE_ID_STD",
                serviceidcode=service_id,
                serviceiddesc="SERVICE_ID_DESCRIPTION",
                resultvalue="VALUE",
                resultvalueunits="VALUE_UNITS",
                observationtime=observation_time,
            )
        )
    ukrdc3_session.commit()

    response = await client_superuser.get(
        f"{configuration.base_url}/patientrecords/PYTEST01PV/results?order_id=LABORDER_ORDERING"
    )
    assert response.status_code == 200
    assert [item["id"] for item in response.json()["items"]] == [
        "RESULTITEM_ORDERING_2",
        "RESULTITEM_ORDERING_4",
        "RESULTITEM_ORDERING_3",
        "RESULTITEM_ORDERING_1",
        "RESULTITEM_ORDERING_5",  # older, so last even though it's SERVICE_ID_A
    ]


async def test_record_resultitems_denied(client_authenticated):
    response = await client_authenticated.get(
        f"{configuration.base_url}/patientrecords/PYTEST03PV/results"
    )
    assert response.status_code == 403


async def test_resultitem_detail(client_superuser):
    response = await client_superuser.get(
        f"{configuration.base_url}/patientrecords/PYTEST01PV/results/RESULTITEM1"
    )
    assert response.status_code == 200


async def test_resultitem_detail_denied(client_authenticated):
    response = await client_authenticated.get(
        f"{configuration.base_url}/patientrecords/PYTEST03PV/results/RESULTITEM1"
    )
    assert response.status_code == 403


async def test_resultitem_delete(client_superuser, ukrdc3_session):
    # UI-288 : We add some extra result items to test orphaned laborder
    # behaviour
    ukrdc3_session.add(
        ResultItem(
            id="RESULTITEM1-1",
            order_id="LABORDER1",
            service_id="Table",
        )
    )
    ukrdc3_session.add(
        ResultItem(
            id="RESULTITEM1-2",
            order_id="LABORDER1",
            service_id="Door-to-door",
        )
    )
    ukrdc3_session.commit()

    response = await client_superuser.delete(
        f"{configuration.base_url}/patientrecords/PYTEST01PV/results/RESULTITEM1"
    )
    assert response.status_code == 204

    # Check the resultitem was deleted
    response = await client_superuser.get(
        f"{configuration.base_url}/patientrecords/PYTEST01PV/results/RESULTITEM1"
    )
    assert response.status_code == 404

    # Check parent lab order wasn't deleted
    response = await client_superuser.get(
        f"{configuration.base_url}/patientrecords/PYTEST01PV/laborders/LABORDER1"
    )
    assert response.status_code == 200

    # wipe out remaining results
    response = await client_superuser.delete(
        f"{configuration.base_url}/patientrecords/PYTEST01PV/results/RESULTITEM1-1"
    )
    assert response.status_code == 204
    response = await client_superuser.delete(
        f"{configuration.base_url}/patientrecords/PYTEST01PV/results/RESULTITEM1-2"
    )
    assert response.status_code == 204

    # This time the orphaned lab order should have been removed
    response = await client_superuser.get(
        f"{configuration.base_url}/patientrecords/PYTEST01PV/laborders/LABORDER1"
    )
    assert response.status_code == 404


async def test_resultitem_delete_denied(client_authenticated):
    response = await client_authenticated.delete(
        f"{configuration.base_url}/patientrecords/PYTEST03PV/results/RESULTITEM1"
    )
    assert response.status_code == 403


async def test_record_resultitem_services(client_superuser):
    response = await client_superuser.get(
        f"{configuration.base_url}/patientrecords/PYTEST01PV/result_services"
    )
    assert response.status_code == 200
    item_ids = {item.get("id") for item in response.json()}
    assert item_ids == {"SERVICE_ID_1", "SERVICE_ID_2"}


async def test_resultitems_trend(client_superuser):
    response = await client_superuser.get(
        f"{configuration.base_url}/patientrecords/PYTEST01PV/results/trend?service_id=SERVICE_ID_2"
    )
    assert response.status_code == 200

    items = response.json()
    assert len(items) > 0
    assert [ResultTrendPointSchema(**x) for x in items]


async def test_resultitems_trend_oldest_first(client_superuser, ukrdc3_session):
    # A second result of the same type is needed to test order
    ukrdc3_session.add(
        LabOrder(
            id="LABORDER_TREND",
            enteredatcode="TSF02",
            pid="PYTEST01PV",
            externalid="EXTERNAL_ID_TREND",
            ordercategorycode="ORDER_CATEGORY",
            specimencollectedtime=datetime.datetime.now() - datetime.timedelta(days=30),
        )
    )
    ukrdc3_session.add(
        ResultItem(
            id="RESULTITEM_TREND",
            order_id="LABORDER_TREND",
            serviceidcodestd="SERVICE_ID_STD",
            serviceidcode="SERVICE_ID_2",
            serviceiddesc="SERVICE_ID_DESCRIPTION",
            resultvalue="VALUE",
            resultvalueunits="VALUE_UNITS",
            observationtime=datetime.datetime.now() - datetime.timedelta(days=30),
        )
    )
    ukrdc3_session.commit()

    response = await client_superuser.get(
        f"{configuration.base_url}/patientrecords/PYTEST01PV/results/trend?service_id=SERVICE_ID_2"
    )
    assert response.status_code == 200

    times = [item["observationTime"] for item in response.json()]
    assert len(times) > 1
    assert times == sorted(times)


async def test_resultitems_trend_denied(client_authenticated):
    response = await client_authenticated.get(
        f"{configuration.base_url}/patientrecords/PYTEST03PV/results/trend?service_id=SERVICE_ID_2"
    )
    assert response.status_code == 403


async def test_resultitems_trend_matches_list(client_superuser):
    base = f"{configuration.base_url}/patientrecords/PYTEST01PV/results"

    list_response = await client_superuser.get(f"{base}?service_id=SERVICE_ID_2")
    trend_response = await client_superuser.get(f"{base}/trend?service_id=SERVICE_ID_2")

    assert list_response.status_code == 200
    assert trend_response.status_code == 200
    assert len(trend_response.json()) == list_response.json()["total"]
