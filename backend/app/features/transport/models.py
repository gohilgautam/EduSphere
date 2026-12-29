"""Drivers, vehicles, routes, riders and GPS positions."""
from sqlalchemy import Column, Float, UniqueConstraint

from ...core.tables import Base, InSchool, day, moment, num, ref, s, text


class Driver(InSchool, Base):
    __tablename__ = "drivers"
    name = s()
    phone = s(20)
    license_no = s(40)
    license_expires_on = day(False)


class Vehicle(InSchool, Base):
    __tablename__ = "vehicles"
    __label__ = ("registration_no",)
    registration_no = s(20)
    model = s(60, False)
    capacity = num(default=40, minimum=1)
    __table_args__ = (UniqueConstraint("school_id", "registration_no"),)


class Route(InSchool, Base):
    __tablename__ = "routes"
    name = s(100)
    vehicle_id = ref("vehicles", False)
    driver_id = ref("drivers", False)
    stops = text(help="One stop per line, with the time")


class RouteStudent(InSchool, Base):
    __tablename__ = "route_students"
    route_id = ref("routes")
    student_id = ref("students")
    stop = s(100, False)
    __table_args__ = (UniqueConstraint("route_id", "student_id"),)


class VehiclePosition(InSchool, Base):
    __tablename__ = "vehicle_positions"
    vehicle_id = ref("vehicles")
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    speed_kmh = Column(Float)
    recorded_at = moment()
