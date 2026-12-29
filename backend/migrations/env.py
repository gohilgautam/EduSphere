from alembic import context
from sqlalchemy import text

from app.core.db import engine
from app.models import SCHEMA, Base


def ours(name, type_, parent):
    """Only look at the campusly schema, so other tables in this database are never touched."""
    return name == SCHEMA if type_ == "schema" else True


with engine.connect() as conn:
    conn.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{SCHEMA}"'))
    conn.commit()
    context.configure(connection=conn, target_metadata=Base.metadata, include_schemas=True, include_name=ours,
                      version_table_schema=SCHEMA, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()
