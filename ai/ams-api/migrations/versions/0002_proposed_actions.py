"""proposed actions"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "proposed_actions",
        sa.Column("incident_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("reason", sa.String(), nullable=False),
        sa.Column("risk", sa.Enum("LOW", "MEDIUM", "HIGH", name="risk", native_enum=False, length=30), nullable=False),
        sa.Column(
            "status",
            sa.Enum("PENDING", "APPROVED", "REJECTED", name="actionstatus", native_enum=False, length=30),
            nullable=False,
        ),
        sa.Column("decided_by", sa.String(), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("comment", sa.String(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["incident_id"], ["incidents.id"], name=op.f("fk_proposed_actions_incident_id")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_proposed_actions")),
    )
    op.create_index(op.f("ix_proposed_actions_incident_id"), "proposed_actions", ["incident_id"], unique=False)
    op.create_index(op.f("ix_proposed_actions_status"), "proposed_actions", ["status"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_proposed_actions_status"), table_name="proposed_actions")
    op.drop_index(op.f("ix_proposed_actions_incident_id"), table_name="proposed_actions")
    op.drop_table("proposed_actions")
