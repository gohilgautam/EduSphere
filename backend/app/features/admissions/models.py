"""Admission applications."""
from ...core.tables import GENDERS, Base, InSchool, choice, day, ref, s, text


class Application(InSchool, Base):
    __tablename__ = "applications"
    __label__ = ("applicant_name",)
    applicant_name = s()
    date_of_birth = day(False)
    gender = choice(*GENDERS, req=False)
    class_id = ref("classes", False)
    guardian_name = s()
    guardian_phone = s(20)
    guardian_email = s(200, False)
    notes = text()
    status = choice("pending", "approved", "rejected", "enrolled", default="pending", readonly=True)
