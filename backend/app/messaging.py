"""Email through Resend, SMS and WhatsApp through Twilio. A channel with no keys is reported as unavailable."""
import logging

import httpx

from .config import get_settings

log = logging.getLogger("campusly.messaging")


class NotConfigured(Exception):
    pass


def send(channel: str, to: str | None, subject: str, body: str) -> None:
    """Send one message or raise. Never logs the message, because it may hold a sign-in code."""
    cfg = get_settings()
    if channel == "in_app":
        return
    if not cfg.channels.get(channel):
        raise NotConfigured(f"{channel} is not set up on this server")
    if not to:
        raise ValueError("no contact address on the account")
    if channel == "email":
        r = httpx.post("https://api.resend.com/emails", timeout=15,
                       headers={"Authorization": f"Bearer {cfg.resend_api_key}"},
                       json={"from": cfg.email_from, "to": [to], "subject": subject, "text": body})
    else:
        prefix = "whatsapp:" if channel == "whatsapp" else ""
        sender = cfg.twilio_whatsapp_from if channel == "whatsapp" else cfg.twilio_sms_from
        r = httpx.post(f"https://api.twilio.com/2010-04-01/Accounts/{cfg.twilio_account_sid}/Messages.json",
                       timeout=15, auth=(cfg.twilio_account_sid, cfg.twilio_auth_token),
                       data={"From": prefix + sender.removeprefix("whatsapp:"), "To": prefix + to, "Body": body})
    if r.is_error:
        log.warning("%s provider returned %s", channel, r.status_code)
        raise RuntimeError(f"{channel} provider returned {r.status_code}")


def try_send(channel: str, to: str | None, subject: str, body: str) -> str | None:
    """Send and return an error message instead of raising."""
    try:
        send(channel, to, subject, body)
        return None
    except (NotConfigured, ValueError, RuntimeError, httpx.HTTPError) as e:
        return str(e)[:300] or type(e).__name__
