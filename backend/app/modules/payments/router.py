from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import PAYMENT_RECONCILE, PAYMENT_REFUND, PAYMENT_VIEW
from app.db.session import get_db_session
from app.modules.auth.dependencies import CurrentPrincipal, get_current_user, require_permission
from app.modules.payments import repository as payments_repo
from app.modules.payments import service
from app.modules.payments.dependencies import get_payment_provider
from app.modules.payments.provider import PaymentProvider
from app.modules.payments.schemas import (
    AdminPaymentDetailRead,
    AdminPaymentListResponse,
    PaymentMethodRead,
    PaymentRead,
    RefundPaymentRequest,
    ValidatePaymentRequest,
)
from app.modules.users.models import User

router = APIRouter(tags=["payments"])
admin_router = APIRouter(prefix="/admin/payments", tags=["admin-payments"])


@router.get("/payments/methods", response_model=list[PaymentMethodRead])
async def list_payment_methods(
    provider: PaymentProvider = Depends(get_payment_provider),
) -> list[PaymentMethodRead]:
    """Methods actually usable for a direct charge right now — never hardcoded, since the
    provider can add/remove/disable these independently of a deploy here."""
    methods = await service.list_direct_charge_methods(provider)
    return [PaymentMethodRead(slug=m.slug, name=m.name) for m in methods]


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


@router.post("/payments/{internal_reference}/validate", response_model=PaymentRead)
async def validate_direct_charge(
    internal_reference: str,
    data: ValidatePaymentRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    provider: PaymentProvider = Depends(get_payment_provider),
) -> PaymentRead:
    """Call with no `otp` to poll a USSD-style direct charge (has the customer approved the
    prompt yet?), or once with the code they were sent for an OTP-style one."""
    payment = await service.get_payment_by_reference_for_user(
        session, internal_reference, user_id=user.id
    )
    if payment.status not in service.TERMINAL_PAYMENT_STATUSES:
        payment = await service.validate_direct_charge_payment(
            session, internal_reference=internal_reference, otp=data.otp, provider=provider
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


# ---- Admin (require_permission enforces RBAC + MFA — docs/security.md §3) ----


@admin_router.get("", response_model=AdminPaymentListResponse)
async def list_admin_payments(
    principal: CurrentPrincipal = Depends(require_permission(PAYMENT_VIEW)),
    session: AsyncSession = Depends(get_db_session),
    status: str | None = None,
    purpose: str | None = None,
    user_id: uuid.UUID | None = None,
    limit: int = 20,
    offset: int = 0,
) -> AdminPaymentListResponse:
    capped_limit = min(limit, 100)
    return await service.list_admin_payments(
        session, status=status, purpose=purpose, user_id=user_id, limit=capped_limit, offset=offset
    )


@admin_router.get("/{payment_id}", response_model=AdminPaymentDetailRead)
async def get_admin_payment(
    payment_id: uuid.UUID,
    principal: CurrentPrincipal = Depends(require_permission(PAYMENT_VIEW)),
    session: AsyncSession = Depends(get_db_session),
) -> AdminPaymentDetailRead:
    return await service.get_admin_payment_detail(session, payment_id)


@admin_router.post("/{payment_id}/reconcile", response_model=PaymentRead)
async def reconcile_payment(
    payment_id: uuid.UUID,
    principal: CurrentPrincipal = Depends(require_permission(PAYMENT_RECONCILE)),
    session: AsyncSession = Depends(get_db_session),
    provider: PaymentProvider = Depends(get_payment_provider),
) -> PaymentRead:
    """Manually re-triggers verify-and-apply for one payment — for when the webhook and the
    customer's own return_url poll have both failed to land."""
    payment = await service.reconcile_payment(session, payment_id, provider=provider)
    return PaymentRead.model_validate(payment)


@admin_router.post("/{payment_id}/refund", response_model=PaymentRead)
async def refund_payment(
    payment_id: uuid.UUID,
    data: RefundPaymentRequest,
    principal: CurrentPrincipal = Depends(require_permission(PAYMENT_REFUND)),
    session: AsyncSession = Depends(get_db_session),
) -> PaymentRead:
    """Records a refund in our own ledger and marks the payment REFUNDED. Does not call
    Chapa's API — there's no refund endpoint implemented — so the actual money movement back to
    the customer has to happen separately, through Chapa's own dashboard or support channel."""
    payment = await service.refund_payment(
        session, payment_id, actor_id=principal.user_id, reason=data.reason
    )
    return PaymentRead.model_validate(payment)
