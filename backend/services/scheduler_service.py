"""
Scheduler service — runs periodic news fetch + analysis for all tracked entities.

Uses APScheduler to run a configurable interval job.
"""
import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select, exists
from sqlalchemy.ext.asyncio import AsyncSession

from database import async_session, engine
from models import Entity, Aspect, NewsItem, AnalysisResult, Alert, NotificationLog, NotificationSettings
from services.news_fetcher import fetch_articles_for_entity
from services.entity_resolver import resolve_entity, extract_snippet
from services.aspect_classifier import classify_article
from services.indirect_detector import detect_indirect
from services.alert_generator import generate_alerts
from services.notification_service import dispatch_notification
from config import (
    SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM, SMTP_USE_TLS,
)

log = logging.getLogger(__name__)

# In-memory scheduler state
_scheduler: Optional[AsyncIOScheduler] = None
_last_run: Optional[str] = None
_run_count: int = 0
_is_running: bool = False


def get_status() -> dict:
    """Return current scheduler status."""
    global _last_run, _run_count, _is_running
    return {
        "active": _scheduler is not None and _scheduler.running if _scheduler else False,
        "is_running": _is_running,
        "last_run": _last_run,
        "total_runs": _run_count,
        "jobs": list(_scheduler.get_jobs()) if _scheduler else [],
    }


async def run_once(force: bool = False) -> dict:
    """
    Execute one full fetch → analyze → alert cycle.

    Called by the scheduler on interval, or manually via API.
    """
    global _last_run, _run_count, _is_running

    if _is_running and not force:
        return {"status": "skipped", "reason": "Already running"}
    _is_running = True

    stats = {
        "entities_checked": 0,
        "articles_fetched": 0,
        "articles_new": 0,
        "analyses_created": 0,
        "alerts_created": 0,
        "errors": 0,
    }

    try:
        async with async_session() as db:
            # Fetch all entities
            result = await db.execute(select(Entity))
            entities = result.scalars().all()
            stats["entities_checked"] = len(entities)

            for entity in entities:
                try:
                    # 1. Fetch news articles
                    articles = await fetch_articles_for_entity(entity.name, entity.aliases)
                    stats["articles_fetched"] += len(articles)

                    # Fetch active aspects
                    aspects_result = await db.execute(
                        select(Aspect).where(
                            Aspect.entity_id == entity.id,
                            Aspect.active == True,  # noqa: E712
                        )
                    )
                    aspects = aspects_result.scalars().all()
                    if not aspects and articles:
                        # No aspects defined — skip analysis but log
                        log.info("Entity '%s' has no active aspects, skipping analysis", entity.name)

                    aspect_dicts = [
                        {"id": a.id, "label": a.label, "description": a.description,
                         "keywords": a.keywords, "active": a.active}
                        for a in aspects
                    ]
                    alias_list = [a.strip() for a in entity.aliases.split(",") if a.strip()]

                    for article in articles:
                        # 2. Check for duplicate URL
                        exists_check = await db.execute(
                            select(NewsItem).where(NewsItem.url == article["url"])
                        )
                        if exists_check.scalar_one_or_none():
                            continue  # already processed
                        stats["articles_new"] += 1

                        text = f"{article['title']} {article['content_snippet']}"
                        snippet = extract_snippet(text, max_chars=500)

                        # 3. Create news item
                        try:
                            pub_date = datetime.fromisoformat(article["published_at"])
                        except (ValueError, TypeError):
                            pub_date = datetime.now(timezone.utc)

                        news_item = NewsItem(
                            title=article["title"],
                            source=article.get("source", "NewsAPI"),
                            url=article["url"],
                            content_snippet=snippet,
                            published_at=pub_date,
                        )
                        db.add(news_item)
                        await db.flush()

                        if not aspect_dicts:
                            continue

                        # 4. Entity resolution
                        is_explicit = resolve_entity(text, entity.name, alias_list)

                        if is_explicit:
                            classified = classify_article(article["title"], snippet, aspect_dicts)
                            for c in classified:
                                c["is_direct"] = True
                        else:
                            classified = detect_indirect(
                                article["title"], snippet, entity.name,
                                aspect_dicts, is_explicitly_mentioned=False
                            )
                            # Mark as indirect
                            for c in classified:
                                c["is_direct"] = False

                        # 5. Persist analysis results + alerts
                        for ar in classified:
                            analysis = AnalysisResult(
                                news_item_id=news_item.id,
                                entity_id=entity.id,
                                aspect_id=ar["aspect_id"],
                                relevance_score=ar["relevance_score"],
                                is_direct=ar.get("is_direct", True),
                                ai_confidence=ar.get("confidence", ar["relevance_score"]),
                                ai_reasoning=ar.get("reasoning", ""),
                            )
                            db.add(analysis)
                            await db.flush()
                            stats["analyses_created"] += 1

                            # Generate alerts
                            for alert_data in generate_alerts(
                                [ar], article["title"], snippet, entity.name
                            ):
                                alert = Alert(
                                    entity_id=entity.id,
                                    aspect_id=ar["aspect_id"],
                                    analysis_id=analysis.id,
                                    title=alert_data["title"],
                                    severity=alert_data["severity"],
                                )
                                db.add(alert)
                                stats["alerts_created"] += 1

                except Exception as e:
                    log.error("Error processing entity '%s': %s", entity.name, str(e))
                    stats["errors"] += 1

            await db.commit()

        # ── Dispatch notifications for newly created alerts ───────────
        if stats["alerts_created"] > 0:
            _dispatch_notifications_for_entity(entity.id, entity.name, db)

        _last_run = datetime.now(timezone.utc).isoformat()
        _run_count += 1
        log.info(
            "Scheduler run complete: %d entities, %d fetched, %d new, %d analyses, %d alerts",
            stats["entities_checked"], stats["articles_fetched"],
            stats["articles_new"], stats["analyses_created"], stats["alerts_created"],
        )
        return {"status": "completed", **stats}

    except Exception as e:
        log.error("Scheduler run failed: %s", str(e))
        return {"status": "error", "error": str(e)}

    finally:
        _is_running = False


async def scheduled_job():
    """Wrapper for APScheduler — runs the pipeline."""
    log.info("Scheduler job triggered")
    await run_once()


def start_scheduler(interval_minutes: int = 60):
    """Start the APScheduler background job."""
    global _scheduler
    if _scheduler and _scheduler.running:
        log.warning("Scheduler already running")
        return

    _scheduler = AsyncIOScheduler()
    _scheduler.add_job(
        scheduled_job,
        "interval",
        minutes=interval_minutes,
        id="entity_news_poll",
        name=f"Poll news every {interval_minutes}m",
        replace_existing=True,
        misfire_grace_time=300,
    )
    _scheduler.start()
    log.info("Scheduler started (interval=%d minutes)", interval_minutes)


def stop_scheduler():
    """Shut down the scheduler."""
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        log.info("Scheduler stopped")
    _scheduler = None


async def _dispatch_notifications_for_entity(entity_id: str, entity_name: str, db: AsyncSession):
    """
    Pull the most recent alerts for an entity and dispatch notifications
    for any that haven't been logged yet.
    """
    from models import Alert, NotificationLog, NotificationSettings
    from sqlalchemy import select, not_, exists

    # Load notification settings
    settings_result = await db.execute(
        select(NotificationSettings).where(NotificationSettings.entity_id == entity_id)
    )
    settings = settings_result.scalar_one_or_none()
    if not settings or (not settings.email_enabled and not settings.webhook_enabled):
        return  # Nothing enabled

    smtp_config = {
        "smtp_host": SMTP_HOST,
        "smtp_port": SMTP_PORT,
        "smtp_user": SMTP_USER,
        "smtp_password": SMTP_PASSWORD,
        "smtp_from": SMTP_FROM,
        "use_tls": SMTP_USE_TLS,
    }

    # Fetch recent unread alerts for this entity that haven't been notified
    recent_alerts_result = await db.execute(
        select(Alert)
        .where(Alert.entity_id == entity_id)
        .order_by(Alert.created_at.desc())
        .limit(20)
    )
    recent_alerts = recent_alerts_result.scalars().all()

    for alert in recent_alerts:
        # Check if we already have a notification log for this alert
        log_check = await db.execute(
            select(NotificationLog).where(NotificationLog.alert_id == alert.id)
        )
        if log_check.scalar_one_or_none():
            continue  # Already notified

        try:
            results = await dispatch_notification(
                alert=alert,
                entity_name=entity_name,
                settings=settings,
                smtp_config=smtp_config,
            )
            for res in results:
                log_entry = NotificationLog(
                    alert_id=alert.id,
                    entity_id=entity_id,
                    channel=res["channel"],
                    recipient=settings.email_recipients if res["channel"] == "email" else settings.webhook_url,
                    subject=alert.title,
                    status=res["status"],
                    last_error=res.get("error") or "",
                    attempts="1",
                    sent_at=datetime.now(timezone.utc) if res["status"] == "sent" else None,
                )
                db.add(log_entry)
        except Exception as exc:
            log.error("Notification dispatch failed for alert %s: %s", alert.id, str(exc))
            log_entry = NotificationLog(
                alert_id=alert.id,
                entity_id=entity_id,
                channel="unknown",
                recipient="",
                subject=alert.title,
                status="failed",
                last_error=str(exc),
                attempts="1",
            )
            db.add(log_entry)

    await db.commit()
