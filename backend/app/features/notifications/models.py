"""Sent messages and who received them."""
from ...core.tables import Base, InSchool, choice, moment, num, ref, s, text


class Notification(InSchool, Base):
    __tablename__ = "notifications"
    __label__ = ("title",)
    title = s(200)
    body = text(True)
    channel = choice("in_app", "email", "sms", "whatsapp")
    audience = s(40)
    sent = num(default=0)
    failed = num(default=0)


class Delivery(InSchool, Base):
    __tablename__ = "deliveries"
    notification_id = ref("notifications")
    user_id = ref("users")
    status = choice("sent", "failed")
    error = s(300, False)
    read_at = moment(False)
