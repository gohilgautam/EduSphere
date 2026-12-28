"""profile pictures and school logos"""
from alembic import op
import sqlalchemy as sa


revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'pictures',
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('key', sa.String(length=32), nullable=False),
        sa.Column('content_type', sa.String(length=30), nullable=False),
        sa.Column('data', sa.LargeBinary(), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['campusly.users.id'], name=op.f('fk_pictures_user_id'),
                                ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_pictures')),
        sa.UniqueConstraint('key', name=op.f('uq_pictures_key')),
        sa.UniqueConstraint('user_id', name=op.f('uq_pictures_user_id')),
        schema='campusly')


def downgrade():
    op.drop_table('pictures', schema='campusly')
