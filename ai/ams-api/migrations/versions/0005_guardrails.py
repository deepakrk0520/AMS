"""Risk, approver and expiry of proposed actions, and warnings of the guardrails (P12)

Revision ID: 0005
Revises: 0004
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

NEW_COLUMNS = {
    "kind": sa.String(30),
    "ai_risk": sa.String(30),
    "score": sa.Integer(),
    "risk_reasons": postgresql.JSONB(),
    "approver": sa.String(30),
    "expires_at": sa.DateTime(timezone=True),
}


def upgrade() -> None:
    op.add_column("analyses", sa.Column("warnings", postgresql.JSONB(), server_default="[]", nullable=False))

    for name, type in NEW_COLUMNS.items():
        op.add_column("proposed_actions", sa.Column(name, type, nullable=True))
    # Older proposals were never assessed. An admin decides about those that are still open, within the usual time.
    op.execute("""
        UPDATE proposed_actions
        SET kind = 'OTHER', ai_risk = risk, score = 100, approver = 'ADMIN',
            risk = CASE status WHEN 'PENDING' THEN 'HIGH' ELSE risk END,
            risk_reasons = '["Proposed before there were rules"]', expires_at = created_at + interval '4 hours'
    """)
    for name in NEW_COLUMNS:
        op.alter_column("proposed_actions", name, nullable=False)


def downgrade() -> None:
    op.execute("UPDATE proposed_actions SET risk = ai_risk")
    op.execute("UPDATE proposed_actions SET status = 'REJECTED' WHERE status IN ('EXPIRED', 'BLOCKED')")
    for name in NEW_COLUMNS:
        op.drop_column("proposed_actions", name)
    op.drop_column("analyses", "warnings")
