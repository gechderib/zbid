from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.logging import configure_logging, get_logger
from app.c
ore.redis import get_redis
from app.db.session import engine
from app.integrations.telegram.client import TelegramApiError, TelegramBotClient
from app.middleware.request_context import RequestContextMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware

settings = get_settings()
configure_logging(settings.log_level)
logger = get_logger(__name__)


async def _configure_telegram_bot() -> None:
    """Points the bot's webhook and default menu button at the *current* APP_URL/API_BASE_URL
    every time the app starts — not just a one-off setup step, since both tend to change
    often in local dev (a fresh Cloudflare quick tunnel gets a new domain every restart).
    Never fatal: a misconfigured or unreachable bot shouldn't block the app itself starting.
    """
    if not settings.telegram_bot_token or not settings.telegram_webhook_secret:
        return
    client = TelegramBotClient(bot_token=settings.telegram_bot_token)
    try:
        a = await client.set_webhook(
            url=f"{settings.api_base_url}/webhooks/telegram",
            secret_token=settings.telegram_webhook_secret,
        )
        await client.set_chat_menu_button(web_app_url=settings.app_url)
    except TelegramApiError as exc:
        logger.warning("telegram.bot_configure_failed", error=str(exc))


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    logger.info("app.startup", app_env=settings.app_env)
    await _configure_telegram_bot()
    yield
    logger.info("app.shutdown")
    await engine.dispose()
    await get_redis().aclose()


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        debug=settings.app_debug and not settings.is_production,
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        data = not settings.is_production,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestContextMiddleware)

    @app.exception_handler(AppError)
    async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.error_code, "message": exc.message}},
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.error("unhandled_exception", error=str(exc), exc_info=exc)
        detail = str(exc) if not settings.is_production else "Internal server error"
        return JSONResponse(
            status_code=500,
            content={"error": {"code": "INTERNAL_ERROR", "message": detail}},
        )

    app.include_router(api_router)

    return app


app = create_app()
