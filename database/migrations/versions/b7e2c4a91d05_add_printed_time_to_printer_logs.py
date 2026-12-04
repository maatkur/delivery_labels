"""add printed_time to printer_logs

Revision ID: b7e2c4a91d05
Revises: 6ee3390e97d0
Create Date: 2026-12-04 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7e2c4a91d05'
down_revision: Union[str, None] = '6ee3390e97d0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Registros antigos ficam com horário nulo (não há como recuperá-lo)
    op.add_column('printer_logs', sa.Column('printed_time', sa.Time(), nullable=True))


def downgrade() -> None:
    # SQLite não suporta DROP COLUMN direto: usa batch mode
    with op.batch_alter_table('printer_logs') as batch_op:
        batch_op.drop_column('printed_time')
