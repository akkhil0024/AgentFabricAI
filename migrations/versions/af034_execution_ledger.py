"""AG-40 tenant-scoped execution ledger."""
from alembic import op
import sqlalchemy as sa
revision = "af034_execution_ledger"
down_revision = "af030_security_approvals"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("execution_operations",
        sa.Column("tenant_id", sa.String(100), primary_key=True),
        sa.Column("operation_id", sa.String(150), primary_key=True),
        sa.Column("workflow_id", sa.String(36), nullable=False),
        sa.Column("tool_id", sa.String(100), nullable=False),
        sa.Column("arguments_hash", sa.String(64), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("result", sa.JSON()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('INTENT','SUCCEEDED','FAILED','UNKNOWN')"))
    op.execute("ALTER TABLE execution_operations ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE execution_operations FORCE ROW LEVEL SECURITY")
    op.execute("CREATE POLICY execution_tenant ON execution_operations USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true))")

def downgrade():
    op.drop_table("execution_operations")
