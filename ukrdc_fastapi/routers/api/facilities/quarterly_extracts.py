from fastapi import APIRouter, Depends, Security
from fastapi import Query as QueryParam
from sqlalchemy.orm import Session
from starlette.responses import Response, StreamingResponse

from ukrdc_fastapi.dependencies import get_ukrdc3
from ukrdc_fastapi.dependencies.audit import (
    Auditer,
    AuditOperation,
    Resource,
    get_auditer,
)
from ukrdc_fastapi.dependencies.auth import (
    Permissions,
    UKRDCUser,
    auth,
    get_current_user,
)
from ukrdc_fastapi.permissions.facilities import assert_facility_permission
from ukrdc_fastapi.query.facilities.quarterly_extracts import (
    QuarterlyExtractQueueSchema,
    QuarterlyExtractSchema,
    cancel_quarterly_extract,
    get_quarterly_extract,
    get_quarterly_extract_queue,
    get_quarterly_extracts,
    open_quarterly_extract_download,
    submit_quarterly_extract,
)
from ukrdc_fastapi.schemas.base import JSONModel

router = APIRouter(
    tags=["Facilities/Quarterly Extracts"], prefix="/{code}/quarterly_extracts"
)


class QuarterlyExtractRequest(JSONModel):
    quarter: int


@router.get(
    "",
    response_model=list[QuarterlyExtractSchema],
    dependencies=[Security(auth.permission(Permissions.EXPORT_RECORDS))],
)
def facility_quarterly_extracts(
    code: str,
    status: str | None = None,
    limit: int = QueryParam(20, ge=1, le=100),
    ukrdc3: Session = Depends(get_ukrdc3),
    user: UKRDCUser = Security(get_current_user),
):
    """Retrieve a facility's most recent quarterly extracts, newest first"""
    assert_facility_permission(code, user)
    return get_quarterly_extracts(ukrdc3, code, status=status, limit=limit)


@router.post(
    "",
    response_model=QuarterlyExtractSchema,
    status_code=202,
    responses={200: {"description": "An identical extract finished this week"}},
    dependencies=[Security(auth.permission(Permissions.EXPORT_RECORDS))],
)
def facility_quarterly_extract_submit(
    code: str,
    args: QuarterlyExtractRequest,
    response: Response,
    ukrdc3: Session = Depends(get_ukrdc3),
    user: UKRDCUser = Security(get_current_user),
    audit: Auditer = Depends(get_auditer),
):
    """Queue a quarterly extract for a facility. An identical extract that is
    waiting or running is joined, and one that finished in the last week is
    returned as is (200)"""
    assert_facility_permission(code, user)

    extract = submit_quarterly_extract(ukrdc3, code, args.quarter)
    if extract.submission == "cached":
        response.status_code = 200

    audit.add_event(
        Resource.QUARTERLY_EXTRACT,
        extract.id,
        AuditOperation.CREATE,
        parent=audit.add_event(Resource.FACILITY, code, AuditOperation.READ),
    )
    return extract


# Before /{extract_id}, so "queue" isn't taken for an extract id
@router.get(
    "/queue",
    response_model=QuarterlyExtractQueueSchema,
    dependencies=[Security(auth.permission(Permissions.EXPORT_RECORDS))],
)
def facility_quarterly_extract_queue(
    code: str,
    ukrdc3: Session = Depends(get_ukrdc3),
    user: UKRDCUser = Security(get_current_user),
):
    """Retrieve the facility's queued and running quarterly extracts, with
    the size of the whole queue"""
    assert_facility_permission(code, user)
    return get_quarterly_extract_queue(ukrdc3, code)


@router.get(
    "/{extract_id}",
    response_model=QuarterlyExtractSchema,
    dependencies=[Security(auth.permission(Permissions.EXPORT_RECORDS))],
)
def facility_quarterly_extract(
    code: str,
    extract_id: str,
    ukrdc3: Session = Depends(get_ukrdc3),
    user: UKRDCUser = Security(get_current_user),
):
    """Retrieve the status, progress and files of a quarterly extract"""
    assert_facility_permission(code, user)
    return get_quarterly_extract(ukrdc3, code, extract_id)


@router.delete(
    "/{extract_id}",
    response_model=QuarterlyExtractSchema,
    dependencies=[Security(auth.permission(Permissions.EXPORT_RECORDS))],
)
def facility_quarterly_extract_cancel(
    code: str,
    extract_id: str,
    ukrdc3: Session = Depends(get_ukrdc3),
    user: UKRDCUser = Security(get_current_user),
    audit: Auditer = Depends(get_auditer),
):
    """Cancel a queued quarterly extract, or stop a running one (it shows as
    cancelled a few seconds later)"""
    assert_facility_permission(code, user)

    extract = cancel_quarterly_extract(ukrdc3, code, extract_id)

    audit.add_event(
        Resource.QUARTERLY_EXTRACT,
        extract.id,
        AuditOperation.DELETE,
        parent=audit.add_event(Resource.FACILITY, code, AuditOperation.READ),
    )
    return extract


@router.get(
    "/{extract_id}/download",
    response_class=StreamingResponse,
    responses={200: {"content": {"application/zip": {}}}},
    dependencies=[Security(auth.permission(Permissions.EXPORT_RECORDS))],
)
def facility_quarterly_extract_download(
    code: str,
    extract_id: str,
    ukrdc3: Session = Depends(get_ukrdc3),
    user: UKRDCUser = Security(get_current_user),
    audit: Auditer = Depends(get_auditer),
):
    """Download a quarterly extract's .rr (and metadata) files as a zip"""
    assert_facility_permission(code, user)

    download = open_quarterly_extract_download(ukrdc3, code, extract_id)

    audit.add_event(
        Resource.QUARTERLY_EXTRACT,
        extract_id,
        AuditOperation.READ,
        parent=audit.add_event(Resource.FACILITY, code, AuditOperation.READ),
    )
    return StreamingResponse(
        download.chunks, media_type=download.media_type, headers=download.headers
    )