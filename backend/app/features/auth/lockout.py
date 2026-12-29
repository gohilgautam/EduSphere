"""Pausing an account after failed sign-ins."""
from datetime import timedelta

from ... import models as m
from ...core.security import audit


def is_locked(user) -> bool:
    return bool(user.locked_until and user.locked_until > m.now())


def record_failure(db, user, ip, action="sign-in failed"):
    """Three misses pause the account for 30 seconds; five or more lock it for 15 minutes."""
    user.failed_attempts += 1
    if user.failed_attempts >= 3:
        user.locked_until = m.now() + (timedelta(minutes=15) if user.failed_attempts >= 5 else timedelta(seconds=30))
    audit(db, user, action, ip)
    db.commit()
