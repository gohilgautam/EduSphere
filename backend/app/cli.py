"""Setup and maintenance commands. Run from the backend folder: python -m app.cli --help"""
import argparse
import secrets
import sys
from datetime import datetime
from pathlib import Path

from sqlalchemy import select

from . import models as m
from .core.db import SessionLocal
from .core.security import hash_password
from .demo_school import demo
from .features.auth.codes import reset_link
from .features.auth.sessions import end_sessions
from .features.backup import service as backup


def init(args):
    """Create the first school, a super administrator and a school administrator."""
    with SessionLocal() as db:
        if db.scalar(select(m.User.id).where(m.User.role == "super_admin")):
            sys.exit("Already set up: a super administrator exists.")
        school = m.School(name=args.school, code=args.code.upper(), auth_levels={})
        db.add(school)
        db.flush()
        db.add(m.Branch(school_id=school.id, name="Main campus", code="MAIN", is_main=True))
        logins = []
        for username, name, role, sid in (("superadmin", "Super Administrator", "super_admin", None),
                                          ("schooladmin", "School Administrator", "school_admin", school.id)):
            password = secrets.token_urlsafe(12)
            db.add(m.User(username=username, full_name=name, role=role, school_id=sid, status="active",
                          password_hash=hash_password(password)))
            logins.append((username, password))
        db.commit()
    print(f"Created {args.school} (code {args.code.upper()}).\n")
    for username, password in logins:
        print(f"  {username:12} {password}")
    print("\nSave these now; they aren't stored anywhere readable.")


def _user(db, username):
    user = db.scalar(select(m.User).where(m.User.username == username.lower()))
    return user or sys.exit(f"No account called {username}.")


def recover(args):
    """Unlock an account and print a one-day link to set a new password."""
    with SessionLocal() as db:
        user = _user(db, args.username)
        user.failed_attempts, user.locked_until = 0, None
        end_sessions(db, user.id)
        link = reset_link(db, user, 24 * 60)
        db.add(m.AuditLog(school_id=user.school_id, user_id=user.id, username=user.username,
                          action="recovered from command line"))
        db.commit()
    print(link)


def make_backup(args):
    blob, counts = backup.create()
    path = Path(args.file or f"{datetime.now():%Y-%m-%d-%H%M}.campusly-backup")
    path.write_bytes(blob)
    print(f"Saved {sum(counts.values())} rows to {path}")


def test_backup(args):
    result = backup.verify(Path(args.file).read_bytes())
    print(f"Backup from {result['created_at']} restores correctly: {result['rows']} rows.")


def restore_backup(args):
    if not args.yes:
        sys.exit("This replaces ALL current school data with the backup. Add --yes to continue.")
    blob = Path(args.file).read_bytes()
    backup.verify(blob)
    print(f"Restored {sum(backup.restore(blob).values())} rows.")


def main():
    p = argparse.ArgumentParser(prog="python -m app.cli")
    sub = p.add_subparsers(required=True)
    c = sub.add_parser("init", help=init.__doc__)
    c.add_argument("--school", required=True)
    c.add_argument("--code", required=True)
    c.set_defaults(run=init)
    c = sub.add_parser("recover", help=recover.__doc__)
    c.add_argument("username")
    c.set_defaults(run=recover)
    c = sub.add_parser("demo", help=demo.__doc__)
    c.add_argument("--password")
    c.set_defaults(run=demo)
    c = sub.add_parser("backup", help="Save an encrypted backup")
    c.add_argument("file", nargs="?")
    c.set_defaults(run=make_backup)
    c = sub.add_parser("backup-test", help="Check that a backup restores, without changing anything")
    c.add_argument("file")
    c.set_defaults(run=test_backup)
    c = sub.add_parser("restore", help=restore_backup.__doc__ or "Replace all data with a backup")
    c.add_argument("file")
    c.add_argument("--yes", action="store_true")
    c.set_defaults(run=restore_backup)
    args = p.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
