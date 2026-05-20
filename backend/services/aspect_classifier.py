"""
Aspect classification using sentence-transformers embeddings + cosine similarity.

For the MVP, we embed each aspect's label+description+keywords and the article text
separately, then compute cosine similarity between article embedding and each aspect
embedding. Articles relevant to an aspect score above the threshold.

If a more powerful LLM-based classifier is desired later, swap this module
without changing the router interface.
"""
import re
import logging
from typing import Optional
from functools import lru_cache

from sentence_transformers import SentenceTransformer

from config import EMBEDDING_MODEL, INDIRECT_THRESHOLD

log = logging.getLogger(__name__)


# ── Module-level singleton ─────────────────────────────────────────
_model: Optional[SentenceTransformer] = None


def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        log.info("Loading embedding model: %s", EMBEDDING_MODEL)
        _model = SentenceTransformer(EMBEDDING_MODEL)
    return _model


# ── Utility ────────────────────────────────────────────────────────
def _build_aspect_text(label: str, description: str, keywords: str) -> str:
    """Build a search-query-like string representing an aspect."""
    parts = [label]
    if description:
        parts.append(description)
    if keywords:
        # Convert comma-separated keywords into natural lang
        kw_list = [k.strip() for k in keywords.split(",") if k.strip()]
        if kw_list:
            parts.append(" ".join(kw_list))
    return " ".join(parts)


def _normalize(title: str, snippet: str) -> str:
    """Combine title + snippet into a single document string."""
    clean = re.sub(r"\s+", " ", f"{title} {snippet}".strip())
    return clean


# ── Classification ─────────────────────────────────────────────────
def _get_query_prefix() -> str:
    """BGE models require a query prefix for asymmetric search."""
    if "bge" in EMBEDDING_MODEL.lower():
        return "Represent this sentence for searching relevant passages: "
    return ""


def classify_article(
    title: str,
    snippet: str,
    aspects: list[dict],
) -> list[dict]:
    """
    Classify an article against a list of aspects.

    Parameters
    ----------
    title : str
        Article headline.
    snippet : str
        Article content snippet.
    aspects : list[dict]
        Each dict must have: id, label, description, keywords, active.

    Returns
    -------
    list[dict]
        For each aspect with relevance_score >= INDIRECT_THRESHOLD:
        {aspect_id, label, relevance_score, confidence, reasoning}
    """
    # Filter to active aspects only
    active = [a for a in aspects if a.get("active", True)]
    if not active:
        return []

    model = _get_model()
    article_text = _normalize(title, snippet)
    prefix = _get_query_prefix()

    # Build aspect queries with BGE query prefix (if applicable)
    aspect_queries = [
        prefix + _build_aspect_text(a["label"], a.get("description", ""),
                                     a.get("keywords", ""))
        for a in active
    ]

    # Embed all at once (more efficient than one-by-one)
    article_emb = model.encode([article_text], normalize_embeddings=True)
    aspect_embs = model.encode(aspect_queries, normalize_embeddings=True)

    # Cosine similarity = dot product for normalized vectors
    scores = (article_emb @ aspect_embs.T)[0]  # shape: (n_aspects,)

    results: list[dict] = []
    for i, aspect in enumerate(active):
        score = float(scores[i])
        if score >= INDIRECT_THRESHOLD:
            # Simple reasoning from top keywords / label match
            kw_matches = _keyword_overlap(article_text, aspect.get("keywords", ""))
            reasons = []
            if kw_matches:
                reasons.append(f"keywords matched: {', '.join(kw_matches[:3])}")
            reasons.append(f"semantic similarity: {score:.2f}")

            results.append({
                "aspect_id": aspect["id"],
                "label": aspect["label"],
                "relevance_score": round(score, 4),
                "confidence": round(min(score + 0.1, 1.0), 4),  # calibrated confidence
                "reasoning": "; ".join(reasons),
            })

    return results


def _keyword_overlap(text: str, keywords_csv: str) -> list[str]:
    """Return list of keywords that appear in the text."""
    if not keywords_csv:
        return []
    text_lower = text.lower()
    matched: list[str] = []
    for kw in keywords_csv.split(","):
        kw = kw.strip()
        if kw and kw.lower() in text_lower:
            matched.append(kw)
    return matched
