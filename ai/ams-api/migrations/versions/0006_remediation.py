"""Root cause analysis and automated remediation (P13)

Revision ID: 0006
Revises: 0005
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("services", sa.Column("depends_on", postgresql.JSONB(), server_default="[]", nullable=False))
    op.add_column("analyses", sa.Column("causal_chain", postgresql.JSONB(), server_default="[]", nullable=False))
    op.add_column("proposed_actions", sa.Column("target", sa.String(), nullable=True))
    op.add_column("proposed_actions", sa.Column("command", sa.String(), nullable=True))
    op.create_table(
        "remediations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("action_id", sa.Uuid(), sa.ForeignKey("proposed_actions.id"), nullable=False),
        sa.Column("kind", sa.String(30), nullable=False),
        sa.Column("target", sa.String(), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("status_since", sa.DateTime(timezone=True), nullable=False),
        sa.Column("before", postgresql.JSONB(), nullable=False),
        sa.Column("detail", sa.String(), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("action_id"),
    )
    op.create_index("ix_remediations_target", "remediations", ["target"])
    op.create_index("ix_remediations_status", "remediations", ["status"])


def downgrade() -> None:
    op.drop_table("remediations")
    op.drop_column("proposed_actions", "command")
    op.drop_column("proposed_actions", "target")
    op.drop_column("analyses", "causal_chain")
    op.drop_column("services", "depends_on")
