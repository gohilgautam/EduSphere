"""Encrypted backups of the whole campusly schema, and a restore test that leaves nothing behind."""
import base64
import gzip
import json
from datetime import date, datetime, time
from decimal import Decimal

from cryptography.fernet import InvalidToken
from sqlalchemy import JSON, LargeBinary, func, insert, select, text

from .config import get_settings
from .db import engine
from .models import SCHEMA, Base, now
from .security import fernet

SKIP = {"login_sessions", "one_time_codes"}  # short-lived; everyone signs in again after a restore


class BadBackup(Exception):
    pass


def _tables():
    return [t for t in Base.metadata.sorted_tables if t.name not in SKIP]


def _key():
    cfg = get_settings()
    return fernet("backup:" + (cfg.backup_key or cfg.jwt_secret))


def _encode(v):
    if isinstance(v, (bytes, memoryview)):
        return base64.b64encode(bytes(v)).decode()
    if isinstance(v, (date, datetime, time)):
        return v.isoformat()
    return str(v) if isinstance(v, Decimal) else v


def _decode(col, v):
    if v is None:
        return None
    if isinstance(col.type, LargeBinary):
        return base64.b64decode(v)
    if isinstance(col.type, JSON):
        return v
    kind = col.type.python_type
    if kind in (date, datetime, time):
        return kind.fromisoformat(v)
    return Decimal(v) if kind is Decimal else v


def create() -> tuple[bytes, dict]:
    data, counts = {}, {}
    with engine.connect().execution_options(isolation_level="REPEATABLE READ") as conn:
        for t in _tables():
            rows = [[_encode(v) for v in row] for row in conn.execute(select(t).order_by(t.c.id))]
            data[t.name] = {"columns": [c.name for c in t.columns], "rows": rows}
            counts[t.name] = len(rows)
    body = {"app": "campusly", "version": 1, "created_at": now().isoformat(), "tables": data}
    return _key().encrypt(gzip.compress(json.dumps(body).encode())), counts


def _open(blob: bytes) -> dict:
    try:
        body = json.loads(gzip.decompress(_key().decrypt(blob)))
    except (InvalidToken, OSError, ValueError) as e:
        raise BadBackup("This file isn't a Campusly backup, is damaged, or was made with a different key.") from e
    return body


def _load(conn, body) -> dict:
    counts = {}
    for t in _tables():
        saved = body["tables"].get(t.name, {"columns": [], "rows": []})
        cols = [t.c[c] for c in saved["columns"]]
        rows = [{c.name: _decode(c, v) for c, v in zip(cols, r)} for r in saved["rows"]]
        for i in range(0, len(rows), 500):
            conn.execute(insert(t), rows[i:i + 500])
        counts[t.name] = conn.scalar(select(func.count()).select_from(t))
        if counts[t.name] != len(rows):
            raise BadBackup(f"{t.name}: {counts[t.name]} rows restored, {len(rows)} expected.")
    return counts


def verify(blob: bytes) -> dict:
    """Really restore the file into a temporary schema, count the rows, then roll everything back."""
    body = _open(blob)
    temp = f"{SCHEMA}_restore_test"
    with engine.connect().execution_options(schema_translate_map={SCHEMA: temp}) as conn:
        with conn.begin() as tx:
            conn.execute(text(f'CREATE SCHEMA "{temp}"'))
            Base.metadata.create_all(conn, checkfirst=False)
            counts = _load(conn, body)
            tx.rollback()
    return {"created_at": body["created_at"], "rows": sum(counts.values()),
            "tables": {k: v for k, v in counts.items() if v}}


def restore(blob: bytes) -> dict:
    """Replace all live data with the backup, in one transaction."""
    body = _open(blob)
    with engine.begin() as conn:
        names = ", ".join(f'"{SCHEMA}"."{t.name}"' for t in Base.metadata.sorted_tables)
        conn.execute(text(f"TRUNCATE {names}"))
        counts = _load(conn, body)
        for t in _tables():
            conn.execute(text(f"SELECT setval(pg_get_serial_sequence('{SCHEMA}.{t.name}', 'id'), "
                              f'coalesce((SELECT max(id) FROM "{SCHEMA}"."{t.name}"), 0) + 1, false)'))
    return counts
