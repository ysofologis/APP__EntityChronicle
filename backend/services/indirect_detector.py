"""
Detect indirect connections — news items that DON'T explicitly mention a tracked
entity but are semantically relevant to one of its aspects.
"""
import logging
from typing import Optional
from sentence_transformers import SentenceTransformer

from config import INDIRECT_THRESHOLD
from services.aspect_classifier import _get_model, _build_aspect_text, _normalize, _get_query_prefix

log = logging.getLogger(__name__)


def detect_indirect(
    title: str,
    snippet: str,
    entity_name: str,
    aspects: list[dict],
    is_explicitly_mentioned: bool,
) -> list[dict]:
    """
    Find indirect connections between this article and aspects of entities
    NOT mentioned explicitly.

    Parameters
    ----------
    title, snippet : str
        Article content.
    entity_name : str
        Name of the entity to check against.
    aspects : list[dict]
        Active aspects for this entity. Each must have: id, label, description, keywords.
    is_explicitly_mentioned : bool
        Whether the entity was explicitly found in the article text.

    Returns
    -------
    list[dict]
        Each entry: {aspect_id, label, relevance_score, confidence, reasoning, is_direct}
    """
    if is_explicitly_mentioned:
        # Indirect detection is specifically for entities NOT mentioned
        return []

    model = _get_model()
    article_text = _normalize(title, snippet)
    prefix = _get_query_prefix()

    active = [a for a in aspects if a.get("active", True)]
    if not active:
        return []

    aspect_queries = [
        prefix + _build_aspect_text(a["label"], a.get("description", ""),
                                     a.get("keywords", ""))
        for a in active
    ]

    article_emb = model.encode([article_text], normalize_embeddings=True)
    aspect_embs = model.encode(aspect_queries, normalize_embeddings=True)
    scores = (article_emb @ aspect_embs.T)[0]

    results: list[dict] = []
    for i, aspect in enumerate(active):
        score = float(scores[i])
        if score >= INDIRECT_THRESHOLD:
            results.append({
                "aspect_id": aspect["id"],
                "label": aspect["label"],
                "relevance_score": round(score, 4),
                "confidence": round(min(score + 0.05, 1.0), 4),
                "reasoning": (
                    f"Article about '{entity_name}' doesn't explicitly mention "
                    f"the tracked entity but is semantically similar to aspect "
                    f"'{aspect['label']}' (similarity: {score:.2f})"
                ),
                "is_direct": False,
            })

    return results
