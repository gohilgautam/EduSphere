"""The activity log list."""
from ... import models as m
from ...core.resource import Resource as R

RESOURCES = [
    R("audit_logs", m.AuditLog, "logs", "Activity", "", search=("username", "action", "entity")),
]
