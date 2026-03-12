"""Create service runtime state table."""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0001_create_service_runtime_state"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "service_runtime_state",
        sa.Column("service_name", sa.String(length=64), nullable=False),
        sa.Column("environment", sa.String(length=32), nullable=False),
        sa.Column("trading_mode", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("process_started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("details", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.PrimaryKeyConstraint("service_name", name=op.f("pk_service_runtime_state")),
    )
    op.create_index(
        op.f("ix_service_runtime_state_last_seen_at"),
        "service_runtime_state",
        ["last_seen_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_service_runtime_state_last_seen_at"), table_name="service_runtime_state")
    op.drop_table("service_runtime_state")
