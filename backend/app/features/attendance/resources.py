"""Attendance records: lists."""
from ... import models as m
from ...core.resource import Resource as R

RESOURCES = [
    R("student_attendance", m.StudentAttendance, "student_attendance", "Attendance records", "", order="-date"),
    R("staff_attendance", m.StaffAttendance, "staff_attendance", "Attendance records", "", order="-date"),
]
