import logging

import sentry_sdk
from fastapi import FastAPI
from sentry_sdk.integrations.asgi import SentryAsgiMiddleware
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.logging import LoggingIntegration
from sentry_sdk.integrations.redis import RedisIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
from sentry_sdk.integrations.starlette import StarletteIntegration

from ukrdc_fastapi.config import configuration
from ukrdc_fastapi.exceptions import (
    NoActiveMembershipError,
    PermissionsError,
    PKBOutboundDisabledError,
    RecordTypeError,
    ResourceNotFoundError,
)

logger = logging.getLogger(__name__)

# sentry-sdk 3.x replaced send_default_pii with data_collection, which collects
# more by default. This restores roughly what 2.x sent with send_default_pii=False.
_SENSITIVE_TERMS = ["forwarded", "-ip", "remote-", "via", "-user"]


def add_sentry(app: FastAPI):
    """Configure and initialise the Sentry API, if a DSN is available

    Args:
        app (FastAPI): App to attach Sentry to
    """
    if configuration.sentry_dsn:
        logger.warning("Sentry reporting is enabled")
        sentry_sdk.init(  # pylint: disable=abstract-class-instantiated
            dsn=configuration.sentry_dsn,
            integrations=[
                StarletteIntegration(),
                FastApiIntegration(),
                RedisIntegration(),
                SqlalchemyIntegration(),
                LoggingIntegration(
                    level=None, event_level=logging.ERROR
                ),  # No longer enabled by default in sentry-sdk 3.x.
            ],
            traces_sample_rate=1.0,
            environment=configuration.deployment_env,
            release=configuration.github_sha,
            profile_session_sample_rate=1.0,
            profile_lifecycle="trace",
            data_collection={
                "user_info": False,
                "http_bodies": [],
                "database_query_data": False,
                "queues": False,
                "http_headers": {
                    "request": {"mode": "denylist", "terms": _SENSITIVE_TERMS}
                },
                "cookies": {"mode": "denylist", "terms": _SENSITIVE_TERMS},
                "url_query_params": {"mode": "denylist", "terms": _SENSITIVE_TERMS},
                "stack_frame_variables": {"mode": "denylist"},
            },
            ignore_errors=[
                PermissionsError,
                ResourceNotFoundError,  # Ignore _all_ ResourceNotFoundError exceptions
                NoActiveMembershipError,
                PKBOutboundDisabledError,
                RecordTypeError,
            ],
        )
        app.add_middleware(SentryAsgiMiddleware)
    else:
        logger.warning("No Sentry DSN found. Sentry reporting disabled.")
