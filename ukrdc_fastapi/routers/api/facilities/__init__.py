import datetime
from http import HTTPStatus

from fastapi import APIRouter, Depends, HTTPException, Security
from fastapi import Query as QueryParam
from redis import Redis
from sqlalchemy.orm import Session
from starlette.requests import Request
from starlette.responses import Response

from ukrdc_fastapi.dependencies import get_errorsdb, get_redis, get_statsdb, get_ukrdc3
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
from ukrdc_fastapi.dependencies.cache import (
    EXTRACT_FACILITY_CACHE,
    FEEDSHARE_FACILITY_CACHE,
    ROOT_FACILITY_CACHE,
)
from ukrdc_fastapi.dependencies.sorters import ERROR_SORTER, FACILITY_ENUM_SORTER
from ukrdc_fastapi.permissions.facilities import (
    apply_facility_list_permissions,
    assert_facility_permission,
)
from ukrdc_fastapi.query.facilities import (
    FacilityDetailsSchema,
    FacilityExtractsSchema,
    FacilitySchema,
    all_feedshare,
    get_facilities,
    get_facility,
    get_facility_extracts,
    get_facility_satellites,
)
from ukrdc_fastapi.query.facilities.errors import (
    get_errors_history,
    query_patients_latest_errors,
)
from ukrdc_fastapi.schemas.common import HistoryPoint
from ukrdc_fastapi.schemas.message import MessageSchema
from ukrdc_fastapi.utils.cache import (
    DynamicCacheKey,
    FacilityCachePrefix,
    ResponseCache,
)
from ukrdc_fastapi.utils.paginate import Page, paginate
from ukrdc_fastapi.utils.sort import ObjectSorter, SQLASorter

from . import quarterly_extracts, reports, stats

router = APIRouter(tags=["Facilities"])
router.include_router(stats.router)
router.include_router(reports.router)
router.include_router(quarterly_extracts.router)


@router.get("", response_model=list[FacilityDetailsSchema])
def facility_list(
    include_inactive: bool = False,
    include_empty: bool = False,
    sorter: ObjectSorter = FACILITY_ENUM_SORTER,
    ukrdc3: Session = Depends(get_ukrdc3),
    errorsdb: Session = Depends(get_errorsdb),
    redis: Redis = Depends(get_redis),
    user: UKRDCUser = Security(get_current_user),
):
    """Retreive a list of on-record facilities"""
    facilities = get_facilities(
        ukrdc3,
        errorsdb,
        redis,
        include_inactive=include_inactive,
        include_empty=include_empty,
    )

    # Apply permissions to the list of facilities
    facilities = apply_facility_list_permissions(facilities, user)

    return sorter.sort(facilities)


@router.get("/feedshare", response_model=dict[str, list[str]])
def facility_feedshare(
    ukrdc3: Session = Depends(get_ukrdc3),
    user: UKRDCUser = Security(get_current_user),
    cache: ResponseCache = FEEDSHARE_FACILITY_CACHE,
):
    """Retreive all feedshare facility groupings, keyed by parent facility code.

    Feedshare relationships change very rarely, so this is cached for 1 hour
    rather than recomputed on every request.
    """
    # If no cached value exists, or the cached value has expired
    if not cache.exists:
        # Cache the computed mapping, and expire after 1 hour
        cache.set(all_feedshare(ukrdc3), expire=3600)

    # Add response cache headers to the response
    cache.prepare_response()

    # Fetch the cached value and return
    return cache.get()


@router.get("/satellites", response_model=list[FacilitySchema])
def facility_satellites(
    facility_code: str,
    request: Request,
    response: Response,
    ukrdc3: Session = Depends(get_ukrdc3),
    user: UKRDCUser = Security(get_current_user),
    redis: Redis = Depends(get_redis),
):
    """Retrieve id/description for satellites of a given main unit"""
    assert_facility_permission(facility_code, user)

    cachekey = DynamicCacheKey(FacilityCachePrefix.SATELLITES, facility_code)
    cache = ResponseCache(redis, cachekey, request, response)

    if not cache.exists:
        cache.set(get_facility_satellites(ukrdc3, facility_code), expire=3600)

    cache.prepare_response()
    result = cache.get()

    if not result:
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND,
            detail=f"Facility '{facility_code}' has no satellite facilities",
        )

    return result


@router.get("/{code}", response_model=FacilityDetailsSchema)
def facility(
    code: str,
    ukrdc3: Session = Depends(get_ukrdc3),
    errorsdb: Session = Depends(get_errorsdb),
    user: UKRDCUser = Security(get_current_user),
    cache: ResponseCache = ROOT_FACILITY_CACHE,
):
    """Retreive information and current status of a particular facility"""
    assert_facility_permission(code, user)

    # If no cached value exists, or the cached value has expired
    if not cache.exists:
        # Cache a computed value, and expire after 1 hour
        cache.set(get_facility(ukrdc3, errorsdb, code), expire=3600)

    # Add response cache headers to the response
    cache.prepare_response()

    # Fetch the cached value, coerse into the correct type, and return
    return FacilityDetailsSchema(**cache.get())


@router.get(
    "/{code}/patients_latest_errors",
    response_model=Page[MessageSchema],
    dependencies=[Security(auth.permission(Permissions.READ_MESSAGES))],
)
def facility_patients_latest_errors(
    code: str,
    channel: list[str] | None = QueryParam(None),
    program: list[str] | None = QueryParam(None),
    ukrdc3: Session = Depends(get_ukrdc3),
    errorsdb: Session = Depends(get_errorsdb),
    user: UKRDCUser = Security(get_current_user),
    sorter: SQLASorter = ERROR_SORTER,
    audit: Auditer = Depends(get_auditer),
):
    """Retreive time-series new error counts for the last year for a particular facility"""
    assert_facility_permission(code, user)

    stmt = query_patients_latest_errors(
        ukrdc3, errorsdb, code, channels=channel, programs=program
    )

    audit.add_event(
        Resource.MESSAGES,
        None,
        AuditOperation.READ,
        parent=audit.add_event(Resource.FACILITY, code, AuditOperation.READ),
    )

    return paginate(errorsdb, sorter.sort(stmt))


@router.get("/{code}/error_history", response_model=list[HistoryPoint])
def facility_errrors_history(
    code: str,
    since: datetime.date | None = None,
    until: datetime.date | None = None,
    ukrdc3: Session = Depends(get_ukrdc3),
    statsdb: Session = Depends(get_statsdb),
    user: UKRDCUser = Security(get_current_user),
):
    """Retreive time-series new error counts for the last year for a particular facility"""
    assert_facility_permission(code, user)

    return get_errors_history(ukrdc3, statsdb, code, since=since, until=until)


@router.get("/{code}/extracts", response_model=FacilityExtractsSchema)
def facility_extracts(
    code: str,
    ukrdc3: Session = Depends(get_ukrdc3),
    user: UKRDCUser = Security(get_current_user),
    cache: ResponseCache = EXTRACT_FACILITY_CACHE,
):
    """Retreive extract counts for a particular facility"""
    assert_facility_permission(code, user)

    # If no cached value exists, or the cached value has expired
    if not cache.exists:
        # Cache a computed value, and expire after 1 hour
        try:
            cache.set(get_facility_extracts(ukrdc3, code), expire=3600)
        except Exception as e:
            return e
    # Add response cache headers to the response
    cache.prepare_response()

    # Fetch the cached value, coerse into the correct type, and return
    return FacilityExtractsSchema(**cache.get())
