"""direct charge fields on payments

Revision ID: d4f7b1a9e6c2
Revises: c3e5a7b9d2f4
Create Date: 2026-11-30 00:00:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'd4f7b1a9e6c2'
down_revision: Union[str, None] = 'c3e5a7b9d2f4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('payments', sa.Column('payment_method', sa.String(length=30), nullable=True))
    op.add_column(
        'payments', sa.Column('direct_charge_auth_type', sa.String(length=20), nullable=True)
    )


def downgrade() -> None:
    op.drop_column('payments', 'direct_charge_auth_type')
    op.drop_column('payments', 'payment_method')
