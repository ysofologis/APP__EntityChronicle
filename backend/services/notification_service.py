"""
Notification service — dispatches alerts via email (SMTP) or webhook (Slack/Discord/Teams).

Each dispatch function:
  1. Formats the alert payload for the target channel
  2. Sends the notification
  3. On failure, raises an exception that callers log to NotificationLog
  4. Retry is handled by callers using exponential backoff
"""
import asyncio
import json
import logging
import smtplib
import uuid
from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional

import httpx

from models import Alert, Entity, NotificationLog, NotificationSettings

log = logging.getLogger(__name__)

# ── Severity ordering ────────────────────────────────────────────────
_SEVERITY_ORDER = {"info": 0, "warning": 1, "critical": 2}


def _meets_min_severity(alert_severity: str, min_severity: str) -> bool:
    return _SEVERITY_ORDER.get(alert_severity, 0) >= _SEVERITY_ORDER.get(min_severity, 0)


# ── Email helpers ────────────────────────────────────────────────────
def _build_email_body(alert: Alert, entity_name: str) -> str:
    severity_emoji = {"info": "ℹ️", "warning": "⚠️", "critical": "🚨"}.get(alert.severity, "📢")
    return f"""
{severity_emoji} [EntityChronicle] Alert — {alert.severity.upper()}

Entity:   {entity_name}
Alert:    {alert.title}
Severity: {alert.severity}
Time:     {alert.created_at.isoformat() if alert.created_at else 'N/A'}

View in EntityChronicle → /entities/{alert.entity_id}
""".strip()


def _build_email_html(alert: Alert, entity_name: str) -> str:
    severity_color = {"info": "#2196F3", "warning": "#FF9800", "critical": "#F44336"}.get(alert.severity, "#757575")
    severity_emoji = {"info": "ℹ️", "warning": "⚠️", "critical": "🚨"}.get(alert.severity, "📢")
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;padding:20px">
  <div style="border-left:4px solid {severity_color};padding:12px 16px;background:#f9f9f9;border-radius:4px">
    <p style="margin:0 0 8px">{severity_emoji} <strong style="color:{severity_color};text-transform:uppercase">{alert.severity}</strong> alert</p>
    <h2 style="margin:0 0 8px">{alert.title}</h2>
    <p style="margin:0 0 4px"><strong>Entity:</strong> {entity_name}</p>
    <p style="margin:0"><strong>Time:</strong> {alert.created_at.isoformat() if alert.created_at else 'N/A'}</p>
  </div>
  <p style="margin-top:16px;font-size:12px;color:#888">Sent by EntityChronicle MVP</p>
</body>
</html>"""


async def send_email(
    recipients: list[str],
    subject: str,
    alert: Alert,
    entity_name: str,
    *,
    smtp_host: str,
    smtp_port: int,
    smtp_user: str,
    smtp_password: str,
    smtp_from: str,
    use_tls: bool = True,
) -> dict:
    """
    Send an email notification via SMTP.
    Raises Exception on failure.
    """
    if not recipients:
        raise ValueError("No email recipients specified")

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = smtp_from
    msg["To"] = ", ".join(recipients)

    text_part = MIMEText(_build_email_body(alert, entity_name), "plain", "utf-8")
    html_part = MIMEText(_build_email_html(alert, entity_name), "html", "utf-8")
    msg.attach(text_part)
    msg.attach(html_part)

    def _sync_send():
        with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
            if use_tls:
                server.starttls()
            server.login(smtp_user, smtp_password)
            server.sendmail(smtp_from, recipients, msg.as_string())

    # Run blocking SMTP in thread pool
    await asyncio.to_thread(_sync_send)
    log.info("Email sent to %s for alert %s", recipients, alert.id)
    return {"status": "sent", "recipients": recipients}


# ── Webhook helpers ─────────────────────────────────────────────────
_WEBHOOK_FORMatters = {}


def _format_slack_payload(alert: Alert, entity_name: str) -> dict:
    color = {"info": "#36C5F0", "warning": "#FFA500", "critical": "#FF0000"}.get(alert.severity, "#AAAAAA")
    return {
        "attachments": [{
            "color": color,
            "title": f"[{alert.severity.upper()}] {alert.title}",
            "fields": [
                {"title": "Entity", "value": entity_name, "short": True},
                {"title": "Severity", "value": alert.severity, "short": True},
            ],
            "footer": "EntityChronicle",
            "ts": int(alert.created_at.timestamp()) if alert.created_at else None,
        }]
    }


def _format_discord_payload(alert: Alert, entity_name: str) -> dict:
    color = {"info": 0x3498DB, "warning": 0xFFA500, "critical": 0xFF0000}.get(alert.severity, 0xAAAAAA)
    return {
        "embed": {
            "title": f"[{alert.severity.upper()}] {alert.title}",
            "color": color,
            "fields": [
                {"name": "Entity", "value": entity_name, "inline": True},
                {"name": "Severity", "value": alert.severity, "inline": True},
            ],
            "footer": {"text": "EntityChronicle"},
            "timestamp": alert.created_at.isoformat() if alert.created_at else None,
        }
    }


def _format_teams_payload(alert: Alert, entity_name: str) -> dict:
    color = {"info": "3478F6", "warning": "FFA500", "critical": "FF0000"}.get(alert.severity, "AAAAAA")
    severity_emoji = {"info": "ℹ️", "warning": "⚠️", "critical": "🚨"}.get(alert.severity, "📢")
    return {
        "@type": "MessageCard",
        "@context": "http://schema.org/extensions",
        "themeColor": color,
        "summary": f"{severity_emoji} {alert.title}",
        "sections": [{
            "activityTitle": f"{severity_emoji} {alert.title}",
            "facts": [
                {"name": "Entity", "value": entity_name},
                {"name": "Severity", "value": alert.severity},
            ],
        }],
    }


def _format_generic_payload(alert: Alert, entity_name: str) -> dict:
    return {
        "event": "alert",
        "alert_id": alert.id,
        "entity_id": alert.entity_id,
        "entity_name": entity_name,
        "aspect_id": alert.aspect_id,
        "title": alert.title,
        "severity": alert.severity,
        "created_at": alert.created_at.isoformat() if alert.created_at else None,
    }


async def send_webhook(
    url: str,
    webhook_type: str,
    alert: Alert,
    entity_name: str,
) -> dict:
    """
    POST a formatted payload to a webhook URL.
    Raises Exception on failure.
    """
    if not url:
        raise ValueError("No webhook URL specified")

    formatters = {
        "slack":   _format_slack_payload,
        "discord": _format_discord_payload,
        "teams":   _format_teams_payload,
        "generic": _format_generic_payload,
    }
    formatter = formatters.get(webhook_type, _format_generic_payload)
    payload = formatter(alert, entity_name)

    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0)) as client:
        response = await client.post(url, json=payload)
        response.raise_for_status()

    log.info("Webhook %s sent for alert %s (type=%s)", url, alert.id, webhook_type)
    return {"status": "sent", "url": url, "type": webhook_type}


# ── Retry dispatcher ────────────────────────────────────────────────
async def dispatch_notification(
    alert: Alert,
    entity_name: str,
    settings: NotificationSettings,
    smtp_config: dict,
    max_retries: int = 3,
) -> list[dict]:
    """
    Check which channels are enabled and meet severity threshold,
    then dispatch. Retries each channel up to max_retries with
    exponential backoff.

    Returns list of results: [{"channel": str, "status": str, "error": str|None}]
    """
    results = []
    base_delay = 2  # seconds

    # ── Email ───────────────────────────────────────────────────────
    if settings.email_enabled and _meets_min_severity(
        alert.severity, settings.email_min_severity
    ):
        recipients = [r.strip() for r in settings.email_recipients.split(",") if r.strip()]
        if recipients:
            subject = f"[{alert.severity.upper()}] EntityChronicle — {alert.title}"
            last_error = None
            for attempt in range(max_retries):
                try:
                    await send_email(
                        recipients=recipients,
                        subject=subject,
                        alert=alert,
                        entity_name=entity_name,
                        **smtp_config,
                    )
                    results.append({"channel": "email", "status": "sent", "error": None})
                    break
                except Exception as exc:
                    last_error = str(exc)
                    delay = base_delay * (2 ** attempt)
                    log.warning(
                        "Email attempt %d/%d failed for alert %s: %s (retry in %ds)",
                        attempt + 1, max_retries, alert.id, last_error, delay,
                    )
                    if attempt < max_retries - 1:
                        await asyncio.sleep(delay)
            else:
                results.append({"channel": "email", "status": "failed", "error": last_error})

    # ── Webhook ─────────────────────────────────────────────────────
    if settings.webhook_enabled and _meets_min_severity(
        alert.severity, settings.webhook_min_severity
    ):
        if settings.webhook_url:
            last_error = None
            for attempt in range(max_retries):
                try:
                    await send_webhook(
                        url=settings.webhook_url,
                        webhook_type=settings.webhook_type or "generic",
                        alert=alert,
                        entity_name=entity_name,
                    )
                    results.append({
                        "channel": settings.webhook_type or "generic",
                        "status": "sent",
                        "error": None,
                    })
                    break
                except Exception as exc:
                    last_error = str(exc)
                    delay = base_delay * (2 ** attempt)
                    log.warning(
                        "Webhook attempt %d/%d failed for alert %s: %s (retry in %ds)",
                        attempt + 1, max_retries, alert.id, last_error, delay,
                    )
                    if attempt < max_retries - 1:
                        await asyncio.sleep(delay)
            else:
                results.append({
                    "channel": settings.webhook_type or "generic",
                    "status": "failed",
                    "error": last_error,
                })

    return results
