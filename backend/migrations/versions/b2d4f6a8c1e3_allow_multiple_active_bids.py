"""drop one-active-bid-per-participant unique index, add plain lookup index

Revision ID: b2d4f6a8c1e3
Revises: 9a1c2e5f7b3d
Create Date: 2026-11-30 00:00:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op

revision: str = 'b2d4f6a8c1e3'
down_revision: Union[str, None] = '9a1c2e5f7b3d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # This index enforced "at most one ACTIVE bid per participant" at the DB level, which is
    # wrong now that `allow_multiple_bids = true` is the default and must allow several
    # simultaneously-active bids per participant, up to `max_bids_per_user`. The race it used
    # to guard against is now guarded by a `SELECT ... FOR UPDATE` lock on the participant row
    # instead (bidding/service.py::_place_bid).
    op.drop_index('uq_bids_one_active_per_participant', table_name='bids')
    op.create_index('ix_bids_participant_id_status', 'bids', ['participant_id', 'status'])


def downgrade() -> None:
    op.drop_index('ix_bids_participant_id_status', table_name='bids')
    op.create_index(
        'uq_bids_one_active_per_participant',
        'bids',
        ['auction_id', 'participant_id'],
        unique=True,
        postgresql_where="status = 'ACTIVE'",
    )
