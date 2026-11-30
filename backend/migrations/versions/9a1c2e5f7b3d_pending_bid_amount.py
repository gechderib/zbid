"""pending bid amount on auction participants

Revision ID: 9a1c2e5f7b3d
Revises: 4fa41dc82c4c
Create Date: 2026-11-30 00:00:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '9a1c2e5f7b3d'
down_revision: Union[str, None] = '4fa41dc82c4c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'auction_participants',
        sa.Column('pending_bid_amount', sa.Numeric(precision=14, scale=4), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('auction_participants', 'pending_bid_amount')
