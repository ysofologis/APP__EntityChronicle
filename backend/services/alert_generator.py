"""
Generate user-facing alerts from analysis results.

Severity is assigned based on relevance score + presence of high-alert keywords.
"""
import logging
from typing import Optional

from config import ALERT_THRESHOLD

log = logging.getLogger(__name__)

# Keywords that escalate severity
CRITICAL_KEYWORDS = [
    "violation", "breach", "lawsuit", "fraud", "sanctions",
    "recall", "shutdown", "collapse", "bankruptcy", "layoff",
]

WARNING_KEYWORDS = [
    "risk", "delay", "investigation", "decline", "dispute",
    "protest", "strike", "shortage", "penalty", "fine",
]


def _assign_severity(article_text: str, relevance_score: float) -> str:
    """info | warning | critical"""
    text_lower = article_text.lower()

    for kw in CRITICAL_KEYWORDS:
        if kw in text_lower:
            return "critical"

    for kw in WARNING_KEYWORDS:
        if kw in text_lower:
            return "warning"

    if relevance_score > 0.9:
        return "warning"

    return "info"


def generate_alert_title(
    headline: str,
    entity_name: str,
    aspect_label: str,
    is_direct: bool,
) -> str:
    """Generate a concise, user-facing alert title."""
    if is_direct:
        return f"'{headline}' — flagged under {aspect_label} for {entity_name}"
    else:
        return f"Indirect: '{headline}' — possible {aspect_label} relevance for {entity_name}"


def generate_alerts(
    analysis_results: list[dict],
    headline: str,
    snippet: str,
    entity_name: str,
) -> list[dict]:
    """
    Take raw analysis results and produce alert payloads.

    Returns list of dicts: {title, severity, analysis_result}
    Only for results with relevance_score >= ALERT_THRESHOLD.
    """
    article_text = f"{headline} {snippet}"
    alerts: list[dict] = []

    for result in analysis_results:
        if result.get("relevance_score", 0) < ALERT_THRESHOLD:
            continue

        title = generate_alert_title(
            headline, entity_name,
            result.get("label", ""),
            result.get("is_direct", True),
        )
        severity = _assign_severity(article_text, result["relevance_score"])

        alerts.append({
            "title": title,
            "severity": severity,
            "analysis_result": result,
        })

    return alerts
