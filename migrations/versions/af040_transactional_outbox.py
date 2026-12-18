"""AG-46 transactional outbox and consumer inbox."""
from alembic import op
import sqlalchemy as sa
revision = "af040_transactional_outbox"
down_revision = "af034_execution_ledger"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("execution_outbox",sa.Column("tenant_id",sa.String(100),primary_key=True),
        sa.Column("event_id",sa.String(64),primary_key=True),sa.Column("event_type",sa.String(100),nullable=False),
        sa.Column("payload",sa.JSON(),nullable=False),sa.Column("attempts",sa.Integer(),nullable=False),
        sa.Column("published_at",sa.DateTime(timezone=True)),sa.Column("created_at",sa.DateTime(timezone=True),nullable=False))
    op.create_table("execution_consumed_events",sa.Column("tenant_id",sa.String(100),primary_key=True),
        sa.Column("consumer",sa.String(100),primary_key=True),sa.Column("event_id",sa.String(64),primary_key=True))
    for table in ("execution_outbox","execution_consumed_events"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY tenant_only ON {table} USING (tenant_id=current_setting('app.tenant_id',true)) WITH CHECK (tenant_id=current_setting('app.tenant_id',true))")

def downgrade():
    op.drop_table("execution_consumed_events")
    op.drop_table("execution_outbox")
