"""Health records: the list."""
from ... import models as m
from ...core.resource import Resource as R
from ...core.rules import _pupil

RESOURCES = [
    R("health_records", m.HealthRecord, "health", "Health records", before=(_pupil,)),
]
