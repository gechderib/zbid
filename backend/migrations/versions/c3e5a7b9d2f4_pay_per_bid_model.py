"""pay-per-bid model: batch bid-fee payments + prize claim payments

Revision ID: c3e5a7b9d2f4
Revises: b2d4f6a8c1e3
Create Date: 2026-11-30 00:00:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'c3e5a7b9d2f4'
down_revision: Union[str, None] = 'b2d4f6a8c1e3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('payments', sa.Column('pending_bid_amounts', sa.JSON(), nullable=True))
    # Replaced by `payments.pending_bid_amounts` — every bid (not just the first) is now paid
    # for before it exists, so a participant row is never created in a "pending" state that
    # needed its own stashed amount.
    op.drop_column('auction_participants', 'pending_bid_amount')
    op.alter_column(
        'auction_participants', 'status',
        existing_type=sa.String(length=20),
        server_default='ELIGIBLE',
    )


def downgrade() -> None:
    op.alter_column(
        'auction_participants', 'status',
        existing_type=sa.String(length=20),
        server_default='PENDING_PAYMENT',
    )
    op.add_column(
        'auction_participants',
        sa.Column('pending_bid_amount', sa.Numeric(precision=14, scale=4), nullable=True),
    )
    op.drop_column('payments', 'pending_bid_amounts')
