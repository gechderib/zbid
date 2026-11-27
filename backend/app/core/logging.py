"""Structured JSON logging with secret redaction.

Brief rule: never log passwords, access tokens, API secrets, or full sensitive payment
payloads (docs/security.md §8). Redaction happens at the processor level so every log call
site is covered automatically rather than relying on each call site to remember.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Mapping, MutableMapping
from typing import Any, cast

import structlog

_REDACTED = "***REDACTED***"

_SECRET_KEY_PATTERN = re.compile(
    r"(password|secret|token|private_key|webhook_secret|authorization|api_key|refresh_token"
    r"|access_token|chapa_private_key|chapa_webhook_secret|bot_token)",
    re.IGNORECASE,
)


def _redact_value(key: str, value: Any) -> Any:
    if _SECRET_KEY_PATTERN.search(key):
        return _REDACTED
    if isinstance(value, dict):
        return {k: _redact_value(k, v) for k, v in value.items()}
    if isinstance(value, list):
        return [_redact_value(key, v) for v in value]
    return value


def _redact_processor(
    _logger: Any, _method_name: str, event_dict: MutableMapping[str, Any]
) -> Mapping[str, Any]:
    return {k: _redact_value(k, v) for k, v in event_dict.items()}


def configure_logging(log_level: str = "INFO") -> None:
    logging.basicConfig(format="%(message)s", level=log_level)

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            _redact_processor,
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.getLevelName(log_level)),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    return cast(structlog.stdlib.BoundLogger, structlog.get_logger(name))
