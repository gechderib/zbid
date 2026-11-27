"""POST /api/v1/webhooks/chapa — docs/payment-flow.md §6.

Order of operations is strict and intentional: read raw bytes, verify signature over those
exact bytes, THEN parse JSON, THEN dedup, THEN verify-and-apply. Each step is a hard gate —
never reordered, never short-circuited.
"""

from __future__ import annotations

import hashlib
import json

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.exceptions import UnauthorizedError, ValidationAppError
from app.db.session import get_db_session
from app.integrations.chapa.signatures import SIGNATURE_HEADER, verify_signature
from app.modules.admin.audit import write_audit_log
from app.modules.payments import repository as payments_repo
from app.modules.payments import service
from app.modules.payments.dependencies import get_payment_provider
from app.modules.payments.provider import PaymentProvider

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post("/chapa", status_code=200, response_model=None)
async def chapa_webhook(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
    provider: PaymentProvider = Depends(get_payment_provider),
) -> dict[str, str]:
    raw_body = await request.body()
    signature = request.headers.get(SIGNATURE_HEADER)

    if not signature or not verify_signature(
        raw_body, signature, webhook_secret=settings.chapa_webhook_secret
    ):
        await write_audit_log(
            session, action="payment.webhook_signature_invalid", metadata={"path": str(request.url)}
        )
        await session.commit()
        raise UnauthorizedError("Invalid webhook signature")

    signature_hash = hashlib.sha256(raw_body + signature.encode("utf-8")).hexdigest()
    is_new_delivery = await payments_repo.try_record_webhook_delivery(
        session, signature_hash=signature_hash
    )
    if not is_new_delivery:
        # Chapa may deliver the same event more than once — already processed, ack without
        # reprocessing (docs/payment-flow.md §6).
        await session.commit()
        return {"status": "duplicate_ignored"}

    try:
        payload = json.loads(raw_body)
    except ValueError as exc:
        await session.commit()
        raise ValidationAppError("Malformed webhook payload") from exc

    merchant_reference = payload.get("merchant_reference")
    if not merchant_reference:
        await session.commit()
        raise ValidationAppError("Webhook payload is missing merchant_reference")

    # The payload is used only as a trigger — verify_and_apply re-fetches the authoritative
    # status from Chapa's own verify endpoint rather than trusting any field here.
    await service.verify_and_apply(
        session,
        internal_reference=merchant_reference,
        provider=provider,
    )
    return {"status": "processed"}
