"""child claims: the child a parent names when registering"""
from alembic import op
import sqlalchemy as sa


revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('child_claims',
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('student_id', sa.Integer(), nullable=False),
    sa.Column('school_id', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['school_id'], ['campusly.schools.id'], ),
    sa.ForeignKeyConstraint(['student_id'], ['campusly.students.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['campusly.users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id'),
    schema='campusly'
    )
    op.create_index(op.f('ix_child_claims_school_id'), 'child_claims', ['school_id'], unique=False, schema='campusly')
    op.create_index(op.f('ix_child_claims_student_id'), 'child_claims', ['student_id'], unique=False, schema='campusly')


def downgrade():
    op.drop_table('child_claims', schema='campusly')
