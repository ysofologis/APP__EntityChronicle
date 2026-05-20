"""
Unified search across entities, news articles, and alerts.
"""
import logging
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import Entity, NewsItem, AnalysisResult, Alert, Aspect

log = logging.getLogger(__name__)
router = APIRouter()


@router.get("/search")
async def search(
    q: str = Query("", min_length=0, max_length=200, description="Search query"),
    type: str = Query("all", pattern="^(all|entities|news|alerts)$"),
    severity: str = Query("", pattern="^(|info|warning|critical)$"),
    unread: bool = Query(None),
    from_date: str = Query("", description="ISO date, e.g. 2026-05-01"),
    to_date: str = Query("", description="ISO date, e.g. 2026-05-17"),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Combined search across entities, news, and alerts."""
    q = q.strip()
    entities = []
    news_items = []
    alerts = []

    # ── Entities ─────────────────────────────────────────
    if type in ("all", "entities"):
        stmt = select(Entity)
        if q:
            like = f"%{q}%"
            stmt = stmt.where(
                or_(
                    Entity.name.ilike(like),
                    Entity.aliases.ilike(like),
                    Entity.normalized.ilike(like),
                )
            )
        stmt = stmt.order_by(Entity.name).limit(limit)
        rows = (await db.execute(stmt)).scalars().all()
        for e in rows:
            entities.append({
                "id": e.id,
                "name": e.name,
                "aliases": [a.strip() for a in e.aliases.split(",") if a.strip()] if e.aliases else [],
                "aspect_count": (
                    await db.execute(
                        select(func.count()).select_from(Aspect).where(Aspect.entity_id == e.id)
                    )
                ).scalar(),
                "alert_count": (
                    await db.execute(
                        select(func.count()).select_from(Alert).where(Alert.entity_id == e.id)
                    )
                ).scalar(),
                "updated_at": e.updated_at.isoformat() if e.updated_at else None,
            })

    # ── News ─────────────────────────────────────────────
    if type in ("all", "news"):
        stmt = select(NewsItem)
        conditions = []
        if q:
            like = f"%{q}%"
            conditions.append(
                or_(
                    NewsItem.title.ilike(like),
                    NewsItem.source.ilike(like),
                    NewsItem.content_snippet.ilike(like),
                )
            )
        if from_date:
            try:
                from_dt = datetime.fromisoformat(from_date)
                if from_dt.tzinfo is None:
                    from_dt = from_dt.replace(tzinfo=timezone.utc)
                conditions.append(NewsItem.published_at >= from_dt)
            except ValueError:
                raise HTTPException(400, "Invalid from_date format")
        if to_date:
            try:
                to_dt = datetime.fromisoformat(to_date)
                if to_dt.tzinfo is None:
                    to_dt = to_dt.replace(tzinfo=timezone.utc)
                conditions.append(NewsItem.published_at <= to_dt)
            except ValueError:
                raise HTTPException(400, "Invalid to_date format")
        if conditions:
            stmt = stmt.where(and_(*conditions))
        stmt = stmt.order_by(NewsItem.published_at.desc()).limit(limit)
        rows = (await db.execute(stmt)).scalars().all()
        for ni in rows:
            news_items.append({
                "id": ni.id,
                "title": ni.title,
                "source": ni.source,
                "url": ni.url,
                "content_snippet": ni.content_snippet[:300] if ni.content_snippet else "",
                "published_at": ni.published_at.isoformat() if ni.published_at else None,
                "entity_mentions": (
                    await db.execute(
                        select(func.count()).select_from(AnalysisResult)
                        .where(AnalysisResult.news_item_id == ni.id)
                    )
                ).scalar(),
            })

    # ── Alerts ───────────────────────────────────────────
    if type in ("all", "alerts"):
        stmt = (
            select(Alert)
            .join(Entity, Alert.entity_id == Entity.id)
        )
        conditions = []
        if q:
            like = f"%{q}%"
            conditions.append(Alert.title.ilike(like))
        if severity:
            conditions.append(Alert.severity == severity)
        if unread is not None:
            conditions.append(Alert.is_read == (not unread))
        if from_date:
            try:
                from_dt = datetime.fromisoformat(from_date)
                if from_dt.tzinfo is None:
                    from_dt = from_dt.replace(tzinfo=timezone.utc)
                conditions.append(Alert.created_at >= from_dt)
            except ValueError:
                raise HTTPException(400, "Invalid from_date format")
        if to_date:
            try:
                to_dt = datetime.fromisoformat(to_date)
                if to_dt.tzinfo is None:
                    to_dt = to_dt.replace(tzinfo=timezone.utc)
                conditions.append(Alert.created_at <= to_dt)
            except ValueError:
                raise HTTPException(400, "Invalid to_date format")
        if conditions:
            stmt = stmt.where(and_(*conditions))
        stmt = stmt.order_by(Alert.created_at.desc()).limit(limit)
        rows = (await db.execute(stmt)).scalars().all()
        for al in rows:
            entity = await db.get(Entity, al.entity_id)
            alerts.append({
                "id": al.id,
                "title": al.title,
                "severity": al.severity,
                "is_read": al.is_read,
                "entity_id": al.entity_id,
                "entity_name": entity.name if entity else "Unknown",
                "created_at": al.created_at.isoformat() if al.created_at else None,
            })

    return {
        "query": q,
        "total_entities": len(entities),
        "total_news": len(news_items),
        "total_alerts": len(alerts),
        "entities": entities,
        "news": news_items,
        "alerts": alerts,
    }
