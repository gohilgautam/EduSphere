"""The activity log table."""
from sqlalchemy import JSON, Column, ForeignKey, Integer

from ...core.tables import Base, ref, s


class AuditLog(Base):
    __tablename__ = "audit_logs"
    school_id = Column(ForeignKey("schools.id"), index=True)
    user_id = ref("users", False)
    username = s(60, False)
    action = s(40)
    entity = s(60, False)
    entity_id = Column(Integer)
    changes = Column(JSON)
    ip = s(60, False)
