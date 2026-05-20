"""
Entity relationship graph endpoints.
"""
import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from database import get_db
from models import Entity, NewsItem, AnalysisResult, Alert

log = logging.getLogger(__name__)
router = APIRouter()


@router.get("/graph/entity/{entity_id}")
async def get_entity_graph(entity_id: str, max_articles: int = 50, db: AsyncSession = Depends(get_db)):
    """Graph centered on one entity: entity node + connected news articles + indirectly-related entities."""
    entity = await db.get(Entity, entity_id)
    if not entity:
        raise HTTPException(status_code=404, detail="Entity not found")

    # Fetch all analysis results for this entity, ordered by relevance
    analyses = (
        await db.execute(
            select(AnalysisResult)
            .where(AnalysisResult.entity_id == entity_id)
            .order_by(AnalysisResult.relevance_score.desc())
            .limit(max_articles)
        )
    ).scalars().all()

    analysis_map = {a.news_item_id: a for a in analyses}
    news_ids = list(analysis_map.keys())

    if not news_ids:
        return {
            "nodes": [
                {
                    "id": f"entity-{entity.id}",
                    "label": entity.name,
                    "type": "entity",
                    "group": 0,
                    "size": 30,
                }
            ],
            "edges": [],
        }

    # Fetch the news items
    news_items = (
        await db.execute(
            select(NewsItem).where(NewsItem.id.in_(news_ids))
        )
    ).scalars().all()

    news_map = {n.id: n for n in news_items}

    # Build nodes: central entity + articles
    nodes = [
        {
            "id": f"entity-{entity.id}",
            "label": entity.name,
            "type": "entity",
            "group": 0,
            "size": 35,
            "title": entity.name,
        }
    ]

    seen_entity_ids = {entity.id}
    edges = []

    for ni in news_items:
        analysis = analysis_map[ni.id]

        article_node = {
            "id": f"news-{ni.id}",
            "label": ni.title[:60] + ("…" if len(ni.title) > 60 else ""),
            "type": "article",
            "group": 1,
            "size": 15 + (analysis.relevance_score * 10),
            "title": f"{ni.title}\nSource: {ni.source}",
            "url": ni.url,
        }
        nodes.append(article_node)

        edge = {
            "source": f"entity-{entity.id}",
            "target": f"news-{ni.id}",
            "type": "direct" if analysis.is_direct else "indirect",
            "weight": analysis.relevance_score,
            "label": f"{'Direct' if analysis.is_direct else 'Indirect'}\n{analysis.relevance_score:.0%}",
            "dashes": not analysis.is_direct,
            "color": "#2dd36f" if analysis.is_direct else "#ffc409",
        }
        edges.append(edge)

        # If indirect, find other entities connected to the same article
        if not analysis.is_direct:
            other_analyses = (
                await db.execute(
                    select(AnalysisResult)
                    .where(
                        and_(
                            AnalysisResult.news_item_id == ni.id,
                            AnalysisResult.entity_id != entity_id,
                        )
                    )
                    .order_by(AnalysisResult.relevance_score.desc())
                    .limit(5)
                )
            ).scalars().all()

            for oa in other_analyses:
                if oa.entity_id not in seen_entity_ids:
                    other_entity = await db.get(Entity, oa.entity_id)
                    if other_entity:
                        nodes.append({
                            "id": f"entity-{other_entity.id}",
                            "label": other_entity.name,
                            "type": "entity",
                            "group": 0,
                            "size": 25,
                            "title": other_entity.name,
                        })
                        seen_entity_ids.add(oa.entity_id)

                # Edge from other entity to this same article
                edges.append({
                    "source": f"entity-{oa.entity_id}",
                    "target": f"news-{ni.id}",
                    "type": "direct" if oa.is_direct else "indirect",
                    "weight": oa.relevance_score,
                    "label": f"{'Direct' if oa.is_direct else 'Indirect'}\n{oa.relevance_score:.0%}",
                    "dashes": not oa.is_direct,
                    "color": "#2dd36f" if oa.is_direct else "#ffc409",
                })

    return {
        "nodes": nodes,
        "edges": edges,
        "center_entity": entity.name,
    }


@router.get("/graph/full")
async def get_full_graph(
    max_entities: int = 15,
    max_articles_per_entity: int = 5,
    db: AsyncSession = Depends(get_db),
):
    """Full graph: top entities + their recent connected articles."""
    entities = (
        await db.execute(
            select(Entity).order_by(Entity.updated_at.desc()).limit(max_entities)
        )
    ).scalars().all()

    all_nodes = []
    all_edges = []
    seen_nodes = set()
    seen_edges = set()

    for entity in entities:
        eid = f"entity-{entity.id}"
        if eid not in seen_nodes:
            all_nodes.append({
                "id": eid,
                "label": entity.name,
                "type": "entity",
                "group": 0,
                "size": 30,
                "title": entity.name,
            })
            seen_nodes.add(eid)

        analyses = (
            await db.execute(
                select(AnalysisResult)
                .where(AnalysisResult.entity_id == entity.id)
                .order_by(AnalysisResult.relevance_score.desc())
                .limit(max_articles_per_entity)
            )
        ).scalars().all()

        for a in analyses:
            nid = f"news-{a.news_item_id}"
            if nid not in seen_nodes:
                news_item = await db.get(NewsItem, a.news_item_id)
                if news_item:
                    all_nodes.append({
                        "id": nid,
                        "label": news_item.title[:50] + ("…" if len(news_item.title) > 50 else ""),
                        "type": "article",
                        "group": 1,
                        "size": 12,
                        "title": news_item.title,
                        "url": news_item.url,
                    })
                    seen_nodes.add(nid)

            edge_key = f"{eid}→{nid}"
            if edge_key not in seen_edges:
                all_edges.append({
                    "source": eid,
                    "target": nid,
                    "type": "direct" if a.is_direct else "indirect",
                    "weight": a.relevance_score,
                    "label": f"{a.relevance_score:.0%}",
                    "dashes": not a.is_direct,
                    "color": "#2dd36f" if a.is_direct else "#ffc409",
                })
                seen_edges.add(edge_key)

    return {"nodes": all_nodes, "edges": all_edges}
