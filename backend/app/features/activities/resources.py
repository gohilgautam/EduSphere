"""Clubs and members: lists."""
from ... import models as m
from ...core.resource import Resource as R

RESOURCES = [
    R("clubs", m.Club, "activities", "Clubs", search=("name",), order="name", create_needs="edit"),
    R("club_members", m.ClubMember, "activities", "Club members", ""),
]
