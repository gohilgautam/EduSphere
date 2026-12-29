"""Transport: lists."""
from ... import models as m
from ...core.resource import Resource as R

RESOURCES = [
    R("routes", m.Route, "transport", "Routes", search=("name",), order="name"),
    R("route_students", m.RouteStudent, "transport", "Riders"),
    R("vehicles", m.Vehicle, "transport", "Vehicles", search=("registration_no",), order="registration_no"),
    R("drivers", m.Driver, "transport", "Drivers", search=("name",), order="name"),
    R("vehicle_positions", m.VehiclePosition, "transport", "GPS positions", "", order="-recorded_at", tab=False),
]
