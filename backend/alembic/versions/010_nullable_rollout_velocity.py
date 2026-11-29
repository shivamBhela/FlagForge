"""Represent unavailable rollout history as missing evidence, not a measurement.

Revision ID: 010_nullable_rollout_velocity
Revises: 009_encrypt_webhook_secrets
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "010_nullable_rollout_velocity"
down_revision: Union[str, None] = "009_encrypt_webhook_secrets"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("risk_assessments") as batch_op:
        batch_op.alter_column("velocity_score", existing_type=sa.Float(), nullable=True)


def downgrade() -> None:
    op.execute(sa.text("UPDATE risk_assessments SET velocity_score = 0.0 WHERE velocity_score IS NULL"))
    with op.batch_alter_table("risk_assessments") as batch_op:
        batch_op.alter_column("velocity_score", existing_type=sa.Float(), nullable=False)
