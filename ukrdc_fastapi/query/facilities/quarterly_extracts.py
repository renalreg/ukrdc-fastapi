"""Quarterly UKRR extracts for a facility, through the ukrr-extract-api service.

The counterpart of stats.py: instead of calculating in this process, each
function calls the extract service over HTTP. Submitting sends only the
facility code and the quarter; everything else is the service's default.

    submit_quarterly_extract          queue an extract, or reuse a recent identical one
    get_quarterly_extract             one extract's status and progress
    get_quarterly_extracts            the facility's recent extracts
    get_quarterly_extract_queue       the facility's extracts in the queue
    cancel_quarterly_extract          cancel a queued or running extract
    open_quarterly_extract_download   stream the zip of .rr files

An extract is only returned for the facility it was made for, so, as with
stats, the router only needs to check the user's permission for
``facility_code``.

The service's address comes from UKRR_EXTRACT_API_URL (default
http://extract-api:8000).
"""

import datetime
import os
import re
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

import httpx
from fastapi import HTTPException
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from ukrdc_sqla.ukrdc import Facility

from ukrdc_fastapi.exceptions import MissingFacilityError, ResourceNotFoundError
from ukrdc_fastapi.schemas.base import JSONModel

EXTRACT_ID = re.compile(r"[0-9a-f]{32}")
TIMEOUT_SECONDS = 30
DOWNLOAD_CHUNK_SIZE = 1024 * 1024
# The service lists extracts newest first without a facility filter, so the
# facility's history is picked out of this many of the most recent.
HISTORY_SCAN_LIMIT = 1000


# -- errors ------------------------------------------------------------------


class MissingQuarterlyExtractError(ResourceNotFoundError):
    """No such extract for this facility. A 404 through the app's
    ResourceNotFoundError handler; an extract made for another facility gives
    the same answer, so its existence isn't revealed."""

    def __init__(self, extract_id: str, detail: str | None = None):
        super().__init__(detail or f"Extract {extract_id} not found")


class QuarterlyExtractServiceError(HTTPException):
    """The extract service refused or failed. An HTTPException, like
    PermissionsError, so FastAPI answers with it as is: 409 (no files yet),
    410 (expired), 422 (invalid quarter), 502 (service error) or 503 (service
    unreachable)."""


# -- schemas -----------------------------------------------------------------


class QuarterlyExtractProgressSchema(JSONModel):
    stage: str | None = None
    current_centre: str | None = None
    centres_done: int = 0
    centres_total: int = 0
    elapsed_seconds: float | None = None
    last_log_line: str | None = None


class QuarterlyExtractFileSchema(JSONModel):
    name: str
    size_bytes: int


class QuarterlyExtractSchema(JSONModel):
    id: str
    facility: str
    quarter: int
    status: str = Field(
        description="queued, running, completed, failed, cancelled or expired"
    )
    submission: str | None = Field(
        None,
        description="Only when submitting: queued (new), already_queued (joined an "
        "identical waiting or running extract) or cached (an identical extract "
        "finished within the last week)",
    )
    created_at: datetime.datetime
    started_at: datetime.datetime | None
    finished_at: datetime.datetime | None
    expires_at: datetime.datetime | None = Field(
        None, description="When the files are deleted"
    )
    position: int | None = Field(
        None, description="Place in the whole queue; 1 is next"
    )
    cancel_requested: bool
    progress: QuarterlyExtractProgressSchema | None
    error: str | None = Field(
        None,
        description="First line of the error. The full traceback stays in the "
        "extract service (GET /extracts/{id} or its log).",
    )
    files: list[QuarterlyExtractFileSchema]
    downloadable: bool


class QuarterlyExtractQueueItemSchema(JSONModel):
    id: str
    quarter: int
    status: str
    position: int | None = Field(None, description="1 is next; null while running")
    created_at: datetime.datetime
    started_at: datetime.datetime | None
    cancel_requested: bool
    progress: QuarterlyExtractProgressSchema | None


class QuarterlyExtractQueueSchema(JSONModel):
    running: int = Field(description="Extracts running, for every facility")
    queued: int = Field(description="Extracts waiting, for every facility")
    worker_last_seen_at: datetime.datetime | None = Field(
        None, description="If this is old, the queue is not moving"
    )
    extracts: list[QuarterlyExtractQueueItemSchema] = Field(
        description="This facility's queued and running extracts"
    )


@dataclass
class QuarterlyExtractDownload:
    """A zip streaming from the extract service. Hand it to a
    StreamingResponse; the connection closes once ``chunks`` is used up."""

    chunks: Iterator[bytes]
    media_type: str
    headers: dict[str, str]


# -- talking to the service --------------------------------------------------


def _new_client() -> httpx.Client:
    return httpx.Client(
        base_url=os.environ.get("UKRR_EXTRACT_API_URL", "http://extract-api:8000"),
        timeout=TIMEOUT_SECONDS,
    )


@contextmanager
def _service(client: httpx.Client | None) -> Iterator[httpx.Client]:
    if client is not None:
        yield client
        return
    with _new_client() as http:
        yield http


def _detail(response: httpx.Response) -> Any:
    try:
        body = response.json()
    except ValueError:
        return response.text or response.reason_phrase
    return body.get("detail", body) if isinstance(body, dict) else body


def _raise_for_status(response: httpx.Response, extract_id: str = "") -> None:
    if response.is_success:
        return
    status = response.status_code
    detail = _detail(response)
    if status == 404:
        raise MissingQuarterlyExtractError(
            extract_id, detail if isinstance(detail, str) else None
        )
    if status in (409, 410, 422):
        raise QuarterlyExtractServiceError(status, detail)
    # anything else is the service's problem, not the user's request
    raise QuarterlyExtractServiceError(
        502, f"The quarterly extract service returned an error ({status})."
    )


def _unavailable(error: httpx.TransportError) -> QuarterlyExtractServiceError:
    return QuarterlyExtractServiceError(
        503, f"The quarterly extract service is unavailable ({type(error).__name__})."
    )


def _request(
    http: httpx.Client, method: str, path: str, extract_id: str = "", **kwargs: Any
) -> Any:
    try:
        response = http.request(method, path, **kwargs)
    except httpx.TransportError as error:
        raise _unavailable(error) from error
    _raise_for_status(response, extract_id)
    return response.json()


def _facility_code(ukrdc3: Session, facility_code: str) -> str:
    # Assert the facility exists
    stmt = select(Facility).where(Facility.facilitycode == facility_code)
    facility = ukrdc3.scalars(stmt).first()

    if not facility:
        raise MissingFacilityError(facility_code)

    return facility.facilitycode  # type:ignore


def _facility_job(http: httpx.Client, code: str, extract_id: str) -> dict[str, Any]:
    if not EXTRACT_ID.fullmatch(extract_id):
        raise MissingQuarterlyExtractError(extract_id)
    job = _request(http, "GET", f"/extracts/{extract_id}", extract_id)
    if job["request"]["centres"] != [code]:
        raise MissingQuarterlyExtractError(extract_id)
    return job


def _first_line(text: str | None) -> str | None:
    if not text:
        return None
    return next((line.strip() for line in text.splitlines() if line.strip()), None)


def _extract_schema(job: dict[str, Any], code: str) -> QuarterlyExtractSchema:
    return QuarterlyExtractSchema(
        id=job["id"],
        facility=code,
        quarter=job["request"]["quarter"],
        status=job["status"],
        submission=job.get("submission"),
        created_at=job["created_at"],
        started_at=job.get("started_at"),
        finished_at=job.get("finished_at"),
        expires_at=job.get("expires_at"),
        position=job.get("position"),
        cancel_requested=job.get("cancel_requested", False),
        progress=job.get("progress"),
        error=_first_line(job.get("error")),
        files=[
            QuarterlyExtractFileSchema(name=f["name"], size_bytes=f["size_bytes"])
            for f in job.get("files", [])
        ],
        downloadable=job.get("download_url") is not None,
    )


# -- facility extracts -------------------------------------------------------


def submit_quarterly_extract(
    ukrdc3: Session,
    facility_code: str,
    quarter: int,
    client: httpx.Client | None = None,
) -> QuarterlyExtractSchema:
    """Queue a quarterly extract for a facility

    An identical extract that is waiting or running is joined, and one that
    finished within the last week is returned straight away (see
    ``submission``).

    Args:
        ukrdc3 (Session): SQLAlchemy session
        facility_code (str): Facility/unit code
        quarter (int): Quarter number, as for the extract's -q option
        client (httpx.Client, optional): Client for the extract service (tests)

    Returns:
        QuarterlyExtractSchema: The new, joined or cached extract
    """
    code = _facility_code(ukrdc3, facility_code)
    with _service(client) as http:
        job = _request(
            http, "POST", "/extracts", json={"quarter": quarter, "centres": [code]}
        )
    return _extract_schema(job, code)


def get_quarterly_extract(
    ukrdc3: Session,
    facility_code: str,
    extract_id: str,
    client: httpx.Client | None = None,
) -> QuarterlyExtractSchema:
    """Status, progress and files of one of a facility's extracts

    Args:
        ukrdc3 (Session): SQLAlchemy session
        facility_code (str): Facility/unit code
        extract_id (str): Extract id

    Returns:
        QuarterlyExtractSchema: The extract
    """
    code = _facility_code(ukrdc3, facility_code)
    with _service(client) as http:
        return _extract_schema(_facility_job(http, code, extract_id), code)


def get_quarterly_extracts(
    ukrdc3: Session,
    facility_code: str,
    status: str | None = None,
    limit: int = 20,
    client: httpx.Client | None = None,
) -> list[QuarterlyExtractSchema]:
    """A facility's most recent extracts, newest first

    Args:
        ukrdc3 (Session): SQLAlchemy session
        facility_code (str): Facility/unit code
        status (str, optional): Only extracts with this status, e.g. failed
        limit (int): Most extracts to return

    Returns:
        list[QuarterlyExtractSchema]: The extracts
    """
    code = _facility_code(ukrdc3, facility_code)
    params: dict[str, Any] = {"limit": HISTORY_SCAN_LIMIT}
    if status:
        params["status"] = status
    with _service(client) as http:
        jobs = _request(http, "GET", "/extracts", params=params)
    mine = [job for job in jobs if job["request"]["centres"] == [code]]
    return [_extract_schema(job, code) for job in mine[:limit]]


def get_quarterly_extract_queue(
    ukrdc3: Session,
    facility_code: str,
    client: httpx.Client | None = None,
) -> QuarterlyExtractQueueSchema:
    """The facility's queued and running extracts, with the size of the
    whole queue

    Args:
        ukrdc3 (Session): SQLAlchemy session
        facility_code (str): Facility/unit code

    Returns:
        QuarterlyExtractQueueSchema: Queue counts and this facility's extracts
    """
    code = _facility_code(ukrdc3, facility_code)
    with _service(client) as http:
        queue = _request(http, "GET", "/queue")
    return QuarterlyExtractQueueSchema(
        running=queue["running"],
        queued=queue["queued"],
        worker_last_seen_at=queue.get("worker_last_seen_at"),
        extracts=[
            QuarterlyExtractQueueItemSchema(
                id=item["id"],
                quarter=item["quarter"],
                status=item["status"],
                position=item.get("position"),
                created_at=item["created_at"],
                started_at=item.get("started_at"),
                cancel_requested=item.get("cancel_requested", False),
                progress=item.get("progress"),
            )
            for item in queue["items"]
            if item["centres"] == [code]
        ],
    )


def cancel_quarterly_extract(
    ukrdc3: Session,
    facility_code: str,
    extract_id: str,
    client: httpx.Client | None = None,
) -> QuarterlyExtractSchema:
    """Cancel a queued extract, or ask the service to stop a running one
    (it shows as cancelled a few seconds later)

    Args:
        ukrdc3 (Session): SQLAlchemy session
        facility_code (str): Facility/unit code
        extract_id (str): Extract id

    Returns:
        QuarterlyExtractSchema: The extract after the request
    """
    code = _facility_code(ukrdc3, facility_code)
    with _service(client) as http:
        _facility_job(http, code, extract_id)
        job = _request(http, "DELETE", f"/extracts/{extract_id}", extract_id)
    return _extract_schema(job, code)


def open_quarterly_extract_download(
    ukrdc3: Session,
    facility_code: str,
    extract_id: str,
    client: httpx.Client | None = None,
) -> QuarterlyExtractDownload:
    """Start streaming the zip of an extract's .rr (and metadata) files

    Nothing is held in memory: use it as
    ``StreamingResponse(d.chunks, media_type=d.media_type, headers=d.headers)``.

    Args:
        ukrdc3 (Session): SQLAlchemy session
        facility_code (str): Facility/unit code
        extract_id (str): Extract id

    Returns:
        QuarterlyExtractDownload: The streaming zip and the headers to send with it
    """
    code = _facility_code(ukrdc3, facility_code)
    http = client or _new_client()
    owns_client = client is None
    try:
        _facility_job(http, code, extract_id)
        request = http.build_request("GET", f"/extracts/{extract_id}/download")
        response = http.send(request, stream=True)
    except httpx.TransportError as error:
        if owns_client:
            http.close()
        raise _unavailable(error) from error
    except BaseException:
        if owns_client:
            http.close()
        raise

    if not response.is_success:
        response.read()
        response.close()
        if owns_client:
            http.close()
        _raise_for_status(response, extract_id)

    def chunks() -> Iterator[bytes]:
        try:
            yield from response.iter_bytes(DOWNLOAD_CHUNK_SIZE)
        finally:
            response.close()
            if owns_client:
                http.close()

    return QuarterlyExtractDownload(
        chunks=chunks(),
        media_type=response.headers.get("content-type", "application/zip"),
        headers={
            name: response.headers[name]
            for name in ("content-disposition", "content-length")
            if name in response.headers
        },
    )