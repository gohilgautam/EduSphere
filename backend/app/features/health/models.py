"""Health records."""
from sqlalchemy import Column, ForeignKey

from ...core.tables import Base, InSchool, s, text


class HealthRecord(InSchool, Base):
    __tablename__ = "health_records"
    student_id = Column(ForeignKey("students.id"), nullable=False, unique=True, info={"optional": True})
    allergies = text()
    conditions = text()
    medicines = text()
    emergency_name = s()
    emergency_phone = s(20)
    doctor = s(120, False)
    doctor_phone = s(20, False)
