"""
Notifications router — CRUD for per-entity notification settings + test & log endpoints.
"""
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import (
    SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM, SMTP_USE_TLS,
)
from database import get_db
from models import Alert, Entity, NotificationLog, NotificationSettings
from schemas import (
    NotificationSettingsCreate,
    NotificationSettingsOut,
    NotificationSettingsTestResult,
    NotificationSettingsUpdate,
    NotificationLogOut,
)
from services.notification_service import send_email, send_webhook

router = APIRouter()

SEVERITIES = {"info", "warning", "critical"}
WEBHOOK_TYPES = {"generic", "slack", "discord", "teams"}


# ── Settings CRUD ────────────────────────────────────────────────────

@router.get("/entities/{entity_id}/notifications", response_model=NotificationSettingsOut | None)
async def get_notification_settings(entity_id: str, db: AsyncSession = Depends(get_db)):
    """Get notification settings for an entity. Returns null if none exist."""
    result = await db.execute(
        select(NotificationSettings).where(NotificationSettings.entity_id == entity_id)
    )
    settings = result.scalar_one_or_none()
    return settings


@router.post("/entities/{entity_id}/notifications", response_model=NotificationSettingsOut)
async def upsert_notification_settings(
    entity_id: str,
    payload: NotificationSettingsCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create or replace notification settings for an entity."""
    # Verify entity exists
    entity_result = await db.execute(select(Entity).where(Entity.id == entity_id))
    if not entity_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Entity not found")

    # Validate severity values
    for sev in [payload.email_min_severity, payload.webhook_min_severity]:
        if sev not in SEVERITIES:
            raise HTTPException(status_code=422, detail=f"Invalid severity: {sev}. Must be one of {SEVERITIES}")
    if payload.webhook_type not in WEBHOOK_TYPES:
        raise HTTPException(status_code=422, detail=f"Invalid webhook_type: {payload.webhook_type}. Must be one of {WEBHOOK_TYPES}")

    result = await db.execute(
        select(NotificationSettings).where(NotificationSettings.entity_id == entity_id)
    )
    existing = result.scalar_one_or_none()

    if existing:
        # Update fields
        for field, value in payload.model_dump(exclude_unset=True).items():
            if value is not None or field in ("email_recipients", "webhook_url"):
                setattr(existing, field, value)
        existing.updated_at = datetime.now(timezone.utc)
        settings = existing
    else:
        settings = NotificationSettings(
            entity_id=entity_id,
            email_enabled=payload.email_enabled,
            email_recipients=payload.email_recipients or "",
            email_min_severity=payload.email_min_severity,
            webhook_enabled=payload.webhook_enabled,
            webhook_url=payload.webhook_url or "",
            webhook_type=payload.webhook_type,
            webhook_min_severity=payload.webhook_min_severity,
        )
        db.add(settings)

    await db.commit()
    await db.refresh(settings)
    return settings


@router.patch("/entities/{entity_id}/notifications", response_model=NotificationSettingsOut)
async def update_notification_settings(
    entity_id: str,
    payload: NotificationSettingsUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Partially update notification settings for an entity."""
    result = await db.execute(
        select(NotificationSettings).where(NotificationSettings.entity_id == entity_id)
    )
    existing = result.scalar_one_or_none()
    if not existing:
        raise HTTPException(status_code=404, detail="Notification settings not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(existing, field, value)
    existing.updated_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(existing)
    return existing


@router.delete("/entities/{entity_id}/notifications")
async def delete_notification_settings(entity_id: str, db: AsyncSession = Depends(get_db)):
    """Remove notification settings for an entity."""
    result = await db.execute(
        select(NotificationSettings).where(NotificationSettings.entity_id == entity_id)
    )
    existing = result.scalar_one_or_none()
    if not existing:
        raise HTTPException(status_code=404, detail="Notification settings not found")

    await db.delete(existing)
    await db.commit()
    return {"status": "ok"}


# ── Test endpoints ───────────────────────────────────────────────────

@router.post("/entities/{entity_id}/notifications/test-email", response_model=NotificationSettingsTestResult)
async def test_email(entity_id: str, db: AsyncSession = Depends(get_db)):
    """Send a test email to verify SMTP configuration."""
    if not SMTP_HOST:
        return NotificationSettingsTestResult(
            channel="email", status="failed", error="SMTP_HOST not configured"
        )

    result = await db.execute(
        select(NotificationSettings).where(NotificationSettings.entity_id == entity_id)
    )
    settings = result.scalar_one_or_none()
    recipients = (
        [r.strip() for r in settings.email_recipients.split(",") if r.strip()]
        if settings and settings.email_recipients
        else []
    )
    if not recipients:
        return NotificationSettingsTestResult(
            channel="email", status="failed", error="No email recipients configured"
        )

    # Fake alert for test
    fake_alert = Alert(
        id="test-alert",
        entity_id=entity_id,
        aspect_id="test",
        analysis_id="test",
        title="🔔 Test notification from EntityChronicle",
        severity="info",
    )

    try:
        await send_email(
            recipients=recipients,
            subject="EntityChronicle — Test Notification",
            alert=fake_alert,
            entity_name="Test Entity",
            smtp_host=SMTP_HOST,
            smtp_port=SMTP_PORT,
            smtp_user=SMTP_USER,
            smtp_password=SMTP_PASSWORD,
            smtp_from=SMTP_FROM,
            use_tls=SMTP_USE_TLS,
        )
        return NotificationSettingsTestResult(channel="email", status="sent")
    except Exception as exc:
        return NotificationSettingsTestResult(channel="email", status="failed", error=str(exc))


@router.post("/entities/{entity_id}/notifications/test-webhook", response_model=NotificationSettingsTestResult)
async def test_webhook(entity_id: str, db: AsyncSession = Depends(get_db)):
    """Send a test webhook to verify URL configuration."""
    result = await db.execute(
        select(NotificationSettings).where(NotificationSettings.entity_id == entity_id)
    )
    settings = result.scalar_one_or_none()
    if not settings or not settings.webhook_url:
        return NotificationSettingsTestResult(
            channel="webhook", status="failed", error="No webhook URL configured"
        )

    # Fake alert for test
    fake_alert = Alert(
        id="test-alert",
        entity_id=entity_id,
        aspect_id="test",
        analysis_id="test",
        title="🔔 Test notification from EntityChronicle",
        severity="info",
    )

    try:
        await send_webhook(
            url=settings.webhook_url,
            webhook_type=settings.webhook_type or "generic",
            alert=fake_alert,
            entity_name="Test Entity",
        )
        return NotificationSettingsTestResult(
            channel=settings.webhook_type or "generic", status="sent"
        )
    except Exception as exc:
        return NotificationSettingsTestResult(
            channel=settings.webhook_type or "generic",
            status="failed",
            error=str(exc),
        )


# ── Log ──────────────────────────────────────────────────────────────

@router.get("/entities/{entity_id}/notification-logs", response_model=list[NotificationLogOut])
async def get_notification_logs(
    entity_id: str,
    status: Optional[str] = Query(None, description="Filter by status: pending|sent|failed|retrying"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """Fetch notification delivery log for an entity."""
    query = (
        select(NotificationLog)
        .where(NotificationLog.entity_id == entity_id)
        .order_by(NotificationLog.created_at.desc())
    )
    if status:
        query = query.where(NotificationLog.status == status)
    query = query.offset(offset).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()
