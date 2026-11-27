from __future__ import annotations

import uuid

import pytest

from app.core.exceptions import ForbiddenError
from app.core.permissions import PAYMENT_REFUND
from app.modules.auth.dependencies import CurrentPrincipal, require_permission


async def _call(principal: CurrentPrincipal):
    dependency = require_permission(PAYMENT_REFUND)
    return await dependency(principal=principal)


async def test_rejects_missing_permission():
    principal = CurrentPrincipal(
        user_id=uuid.uuid4(), roles=["CUSTOMER"], permissions=[], mfa_verified=True
    )
    with pytest.raises(ForbiddenError, match="Missing required permission"):
        await _call(principal)


async def test_rejects_privileged_role_without_mfa():
    principal = CurrentPrincipal(
        user_id=uuid.uuid4(),
        roles=["FINANCE_MANAGER"],
        permissions=[PAYMENT_REFUND],
        mfa_verified=False,
    )
    with pytest.raises(ForbiddenError, match="requires MFA verification"):
        await _call(principal)


async def test_allows_privileged_role_with_mfa_and_permission():
    principal = CurrentPrincipal(
        user_id=uuid.uuid4(),
        roles=["FINANCE_MANAGER"],
        permissions=[PAYMENT_REFUND],
        mfa_verified=True,
    )
    result = await _call(principal)
    assert result is principal


async def test_allows_non_privileged_role_without_mfa():
    principal = CurrentPrincipal(
        user_id=uuid.uuid4(),
        roles=["AUCTION_MANAGER"],
        permissions=[PAYMENT_REFUND],  # hypothetical for this test, not a real default grant
        mfa_verified=False,
    )
    result = await _call(principal)
    assert result is principal
