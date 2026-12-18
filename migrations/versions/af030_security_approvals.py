"""Sprint 3 approval checkpoint and tenant isolation."""
from alembic import op
import sqlalchemy as sa

revision = "af030_security_approvals"
down_revision = '4e8bf55412c5'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("workflow_approvals",
        sa.Column("workflow_id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(100), nullable=False),
        sa.Column("requested_by", sa.String(100), nullable=False),
        sa.Column("approved_by", sa.String(100)),
        sa.Column("state", sa.String(32), nullable=False),
        sa.Column("arguments", sa.JSON(), nullable=False),
        sa.Column("arguments_hash", sa.String(64), nullable=False),
        sa.Column("identity", sa.JSON(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("result", sa.JSON()),
        sa.CheckConstraint("state IN ('WAITING_FOR_APPROVAL','COMPLETED','REJECTED','EXPIRED','FAILED')", name="ck_approval_state"))
    op.create_index("ix_workflow_approvals_tenant_id", "workflow_approvals", ["tenant_id"])
    op.execute("ALTER TABLE workflow_approvals ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE workflow_approvals FORCE ROW LEVEL SECURITY")
    op.execute("""CREATE POLICY approval_tenant ON workflow_approvals
        FOR ALL USING (tenant_id = current_setting('app.tenant_id', true))
        WITH CHECK (tenant_id = current_setting('app.tenant_id', true))""")

def downgrade():
    op.drop_table("workflow_approvals")
