from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.modules.auth.dependencies import get_current_user
from app.modules.payments import repository as payments_repo
from app.modules.payments import service
from app.modules.payments.dependencies import get_payment_provider
from app.modules.payments.provider import PaymentProvider
from app.modules.payments.schemas import PaymentRead
from app.modules.users.models import User

router = APIRouter(tags=["payments"])


@router.get("/payments/{payment_id}", response_model=PaymentRead)
async def get_payment(
    payment_id: uuid.UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    provider: PaymentProvider = Depends(get_payment_provider),
) -> PaymentRead:
    """The redirect/return page polls this. It never marks anything successful itself — it
    triggers the same `verify_and_apply` the webhook uses and reflects whatever that decided
    (docs/payment-flow.md §4)."""
    payment = await service.get_payment_for_user(session, payment_id, user_id=user.id)
    if payment.status not in service.TERMINAL_PAYMENT_STATUSES:
        payment = await service.verify_and_apply(
            session,
            internal_reference=payment.internal_reference,
            provider=provider,
        )
    return PaymentRead.model_validate(payment)


@router.get("/payments/by-reference/{internal_reference}", response_model=PaymentRead)
async def get_payment_by_reference(
    internal_reference: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    provider: PaymentProvider = Depends(get_payment_provider),
) -> PaymentRead:
    """Chapa's `return_url` carries our internal reference, not the payment's UUID — this is
    what the frontend's payment-result page actually calls."""
    payment = await service.get_payment_by_reference_for_user(
        session, internal_reference, user_id=user.id
    )
    if payment.status not in service.TERMINAL_PAYMENT_STATUSES:
        payment = await service.verify_and_apply(
            session, internal_reference=payment.internal_reference, provider=provider
        )
    return PaymentRead.model_validate(payment)


@router.get("/me/payments", response_model=list[PaymentRead])
async def list_my_payments(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    limit: int = 20,
    offset: int = 0,
) -> list[PaymentRead]:
    capped_limit = min(limit, 100)
    payments = await payments_repo.list_for_user(session, user.id, limit=capped_limit, offset=offset)
    return [PaymentRead.model_validate(p) for p in payments]
