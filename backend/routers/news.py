"""
News ingestion, analysis, and retrieval endpoints.
"""
import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import Entity, Aspect, NewsItem, AnalysisResult, Alert
from schemas import (
    ArticleAnalyzeRequest,
    ArticleAnalyzeResult,
    AnalysisOut,
    AnalysisWithNewsOut,
    NewsItemOut,
)
from services.entity_resolver import resolve_entity, extract_snippet
from services.aspect_classifier import classify_article
from services.indirect_detector import detect_indirect
from services.alert_generator import generate_alerts

log = logging.getLogger(__name__)

router = APIRouter()


# ── Analyze a single article (manual entry) ─────────────────────────
@router.post("/analyze/article", response_model=ArticleAnalyzeResult)
async def analyze_article(body: ArticleAnalyzeRequest, db: AsyncSession = Depends(get_db)):
    """
    Analyze a single article URL or text against ALL tracked entities + their aspects.

    This is the core intelligence endpoint for the MVP.
    """
    text = body.text or ""
    # If only URL is provided, we'd fetch it — for MVP we accept text directly

    if not text and not body.text:
        raise HTTPException(status_code=400, detail="Provide 'text' or 'url'")

    snippet = extract_snippet(text, max_chars=500)
    headline = text.split("\n")[0][:200] if "\n" in text else text[:200]

    # Fetch all entities with their active aspects
    result = await db.execute(select(Entity))
    entities = result.scalars().all()

    all_classified: list[dict] = []
    all_indirect: list[dict] = []

    for entity in entities:
        # Fetch aspects for this entity
        aspects_result = await db.execute(
            select(Aspect).where(Aspect.entity_id == entity.id, Aspect.active == True)  # noqa: E712
        )
        aspects = aspects_result.scalars().all()
        if not aspects:
            continue

        aspect_dicts = [
            {"id": a.id, "label": a.label, "description": a.description,
             "keywords": a.keywords, "active": a.active}
            for a in aspects
        ]

        # Check direct mention
        alias_list = [a.strip() for a in entity.aliases.split(",") if a.strip()]
        is_explicit = resolve_entity(text, entity.name, alias_list)

        if is_explicit:
            # Direct mention → classify against aspects
            classified = classify_article(headline, snippet, aspect_dicts)
            for c in classified:
                c["entity_id"] = entity.id
                c["entity_name"] = entity.name
                c["is_direct"] = True
            all_classified.extend(classified)
        else:
            # No direct mention → check for indirect connection
            indirect = detect_indirect(headline, snippet, entity.name,
                                           aspect_dicts, is_explicitly_mentioned=False)
            for c in indirect:
                c["entity_id"] = entity.id
                c["entity_name"] = entity.name
            all_indirect.extend(indirect)

    return ArticleAnalyzeResult(
        aspects_classified=all_classified,
        indirect_connections=all_indirect,
    )


# ── Persist analysis for a specific entity ──────────────────────────
@router.post("/entities/{entity_id}/analyze")
async def analyze_entity(entity_id: str, body: ArticleAnalyzeRequest,
                         db: AsyncSession = Depends(get_db)):
    """
    Analyze article content, persist results + alerts for a specific entity.
    """
    # Verify entity
    result = await db.execute(select(Entity).where(Entity.id == entity_id))
    entity = result.scalar_one_or_none()
    if not entity:
        raise HTTPException(status_code=404, detail="Entity not found")

    text = body.text or ""
    if not text:
        raise HTTPException(status_code=400, detail="Provide 'text' for analysis")

    snippet = extract_snippet(text, max_chars=500)
    headline = text.split("\n")[0][:200] if "\n" in text else text[:200]

    # Fetch active aspects
    aspects_result = await db.execute(
        select(Aspect).where(Aspect.entity_id == entity_id, Aspect.active == True)  # noqa: E712
    )
    aspects = aspects_result.scalars().all()
    if not aspects:
        raise HTTPException(status_code=400, detail="Entity has no active aspects. Add aspects first.")

    aspect_dicts = [
        {"id": a.id, "label": a.label, "description": a.description,
         "keywords": a.keywords, "active": a.active}
        for a in aspects
    ]

    alias_list = [a.strip() for a in entity.aliases.split(",") if a.strip()]
    is_explicit = resolve_entity(text, entity.name, alias_list)

    # Classify
    classified = classify_article(headline, snippet, aspect_dicts) if is_explicit else []
    indirect = (detect_indirect(headline, snippet, entity.name, aspect_dicts, is_explicitly_mentioned=False)
                if not is_explicit else [])

    all_results = classified + indirect

    # Create or find news item
    news_url = body.url or f"manual://{datetime.now(timezone.utc).timestamp()}"
    news_result = await db.execute(select(NewsItem).where(NewsItem.url == news_url))
    news_item = news_result.scalar_one_or_none()
    if not news_item:
        news_item = NewsItem(
            title=headline,
            source="Manual Entry",
            url=news_url,
            content_snippet=snippet,
            published_at=datetime.now(timezone.utc),
        )
        db.add(news_item)
        await db.flush()

    # Persist analysis results
    persisted: list[AnalysisResult] = []
    for ar in all_results:
        analysis = AnalysisResult(
            news_item_id=news_item.id,
            entity_id=entity_id,
            aspect_id=ar["aspect_id"],
            relevance_score=ar["relevance_score"],
            is_direct=ar.get("is_direct", True),
            ai_confidence=ar.get("confidence", ar["relevance_score"]),
            ai_reasoning=ar.get("reasoning", ""),
        )
        db.add(analysis)
        await db.flush()
        persisted.append(analysis)

        # Generate alerts
        alerts_list = generate_alerts(
            [ar], headline, snippet, entity.name
        )
        for alert_data in alerts_list:
            alert = Alert(
                entity_id=entity_id,
                aspect_id=ar["aspect_id"],
                analysis_id=analysis.id,
                title=alert_data["title"],
                severity=alert_data["severity"],
            )
            db.add(alert)

    await db.commit()

    return {
        "news_item_id": news_item.id,
        "analyses_count": len(persisted),
        "direct": len(classified),
        "indirect": len(indirect),
    }


# ── Get analyzed news for an entity ─────────────────────────────────
@router.get("/entities/{entity_id}/news", response_model=list[AnalysisWithNewsOut])
async def get_entity_news(
    entity_id: str,
    aspect_ids: Optional[str] = Query(None, description="Comma-separated aspect IDs or 'all'"),
    min_relevance: float = Query(0.0, ge=0.0, le=1.0),
    direct_only: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    # Base query: analysis results joined with news items
    query = (
        select(AnalysisResult, NewsItem)
        .join(NewsItem, AnalysisResult.news_item_id == NewsItem.id)
        .where(AnalysisResult.entity_id == entity_id)
        .where(AnalysisResult.relevance_score >= min_relevance)
    )

    if direct_only:
        query = query.where(AnalysisResult.is_direct == True)  # noqa: E712

    if aspect_ids and aspect_ids != "all":
        ids = [a.strip() for a in aspect_ids.split(",") if a.strip()]
        query = query.where(AnalysisResult.aspect_id.in_(ids))

    query = query.order_by(NewsItem.published_at.desc()).offset(offset).limit(limit)

    result = await db.execute(query)
    rows = result.all()

    output: list[AnalysisWithNewsOut] = []
    for analysis, news_item in rows:
        output.append(AnalysisWithNewsOut(
            analysis=AnalysisOut.model_validate(analysis),
            news_item=NewsItemOut.model_validate(news_item),
        ))
    return output
