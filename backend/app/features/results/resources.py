"""Marks and report card remarks: lists."""
from ... import models as m
from ...core.resource import Resource as R
from ...core.rules import _owned, _stamp

RESOURCES = [
    R("marks", m.Mark, "results", "Marks", ""),
    R("report_remarks", m.ReportRemark, "results", "Report card remarks", before=(_owned, _stamp),
      before_delete=(_owned,)),
]
