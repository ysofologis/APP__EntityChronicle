"""
Dashboard aggregation endpoints.
"""
import logging
from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import Entity, NewsItem, AnalysisResult, Alert

log = logging.getLogger(__name__)
router = APIRouter()


@router.get("/dashboard/stats")
async def get_dashboard_stats(db: AsyncSession = Depends(get_db)):
    """Aggregated counts across all entity types."""
    entity_count = (await db.execute(select(func.count(Entity.id)))).scalar() or 0
    news_count = (await db.execute(select(func.count(NewsItem.id)))).scalar() or 0
    analysis_count = (await db.execute(select(func.count(AnalysisResult.id)))).scalar() or 0
    alert_count = (await db.execute(select(func.count(Alert.id)))).scalar() or 0
    unread_count = (
        await db.execute(select(func.count(Alert.id)).where(Alert.is_read == False))  # noqa: E712
    ).scalar() or 0

    # Severity breakdown
    severity_rows = await db.execute(
        select(Alert.severity, func.count(Alert.id))
        .group_by(Alert.severity)
    )
    severity_breakdown = {sev: cnt for sev, cnt in severity_rows.all()}

    # News in last 24h
    from datetime import datetime, timezone, timedelta
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    news_24h = (
        await db.execute(
            select(func.count(NewsItem.id))
            .where(NewsItem.fetched_at >= since)
        )
    ).scalar() or 0

    return {
        "entities": entity_count,
        "news_items": news_count,
        "analyses": analysis_count,
        "alerts": alert_count,
        "alerts_unread": unread_count,
        "severity_breakdown": severity_breakdown,
        "news_last_24h": news_24h,
    }


@router.get("/dashboard/recent-activity")
async def get_recent_activity(limit: int = 20, db: AsyncSession = Depends(get_db)):
    """Most recent analysis results with news items and entity names."""
    query = (
        select(
            AnalysisResult,
            NewsItem,
            Entity.name.label("entity_name"),
        )
        .join(NewsItem, AnalysisResult.news_item_id == NewsItem.id)
        .join(Entity, AnalysisResult.entity_id == Entity.id)
        .order_by(AnalysisResult.created_at.desc())
        .limit(limit)
    )

    rows = await db.execute(query)
    results = []
    for analysis, news_item, entity_name in rows.all():
        results.append({
            "analysis_id": analysis.id,
            "relevance_score": analysis.relevance_score,
            "is_direct": analysis.is_direct,
            "ai_confidence": analysis.ai_confidence,
            "created_at": analysis.created_at.isoformat(),
            "news_item": {
                "id": news_item.id,
                "title": news_item.title,
                "source": news_item.source,
                "url": news_item.url,
                "published_at": news_item.published_at.isoformat(),
            },
            "entity_name": entity_name,
        })

    return results


@router.get("/dashboard/recent-alerts")
async def get_recent_alerts(limit: int = 20, db: AsyncSession = Depends(get_db)):
    """Most recent alerts across all entities."""
    from sqlalchemy.orm import joinedload

    query = (
        select(Alert)
        .options(joinedload(Alert.entity))
        .order_by(Alert.created_at.desc())
        .limit(limit)
    )

    rows = await db.execute(query)
    results = []
    for alert in rows.unique().scalars().all():
        results.append({
            "id": alert.id,
            "title": alert.title,
            "severity": alert.severity,
            "is_read": alert.is_read,
            "created_at": alert.created_at.isoformat(),
            "entity_name": alert.entity.name if alert.entity else "Unknown",
        })

    return results
