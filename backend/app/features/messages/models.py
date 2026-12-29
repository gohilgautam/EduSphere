"""Private messages."""
from ...core.tables import Base, InSchool, moment, ref, text


class ChatMessage(InSchool, Base):
    __tablename__ = "chat_messages"
    sender_id = ref("users")
    recipient_id = ref("users")
    body = text(True)
    read_at = moment(False)
