from datetime import datetime
from pydantic import BaseModel, Field
from typing import Optional


# ── Entity ─────────────────────────────────────────────────────────
class EntityCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    aliases: Optional[str] = ""


class EntityOut(BaseModel):
    id: str
    name: str
    aliases: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Aspect ─────────────────────────────────────────────────────────
class AspectCreate(BaseModel):
    label: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = ""
    keywords: Optional[str] = ""


class AspectUpdate(BaseModel):
    active: Optional[bool] = None
    label: Optional[str] = None
    description: Optional[str] = None
    keywords: Optional[str] = None


class AspectOut(BaseModel):
    id: str
    entity_id: str
    label: str
    description: str
    keywords: str
    active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ── News Item ──────────────────────────────────────────────────────
class NewsItemOut(BaseModel):
    id: str
    title: str
    source: str
    url: str
    content_snippet: str
    published_at: datetime
    fetched_at: datetime

    model_config = {"from_attributes": True}


# ── Analysis ───────────────────────────────────────────────────────
class AnalysisOut(BaseModel):
    id: str
    news_item_id: str
    entity_id: str
    aspect_id: str
    relevance_score: float
    is_direct: bool
    ai_confidence: float
    ai_reasoning: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AnalysisWithNewsOut(BaseModel):
    """Analysis result bundled with the news item for the frontend."""
    analysis: AnalysisOut
    news_item: NewsItemOut


# ── Article Analyze Request ────────────────────────────────────────
class ArticleAnalyzeRequest(BaseModel):
    url: Optional[str] = None
    text: Optional[str] = None
    entity_id: Optional[str] = None


class ArticleAnalyzeResult(BaseModel):
    aspects_classified: list[dict]  # [{aspect_id, label, relevance_score, is_direct, reasoning}]
    indirect_connections: list[dict] = []


# ── Alert ──────────────────────────────────────────────────────────
class AlertOut(BaseModel):
    id: str
    entity_id: str
    aspect_id: str
    analysis_id: str
    title: str
    severity: str
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ── NotificationSettings ────────────────────────────────────────────
class NotificationSettingsCreate(BaseModel):
    entity_id: str
    email_enabled: bool = False
    email_recipients: str = ""
    email_min_severity: str = "info"
    webhook_enabled: bool = False
    webhook_url: str = ""
    webhook_type: str = "generic"
    webhook_min_severity: str = "info"


class NotificationSettingsUpdate(BaseModel):
    email_enabled: bool | None = None
    email_recipients: str | None = None
    email_min_severity: str | None = None
    webhook_enabled: bool | None = None
    webhook_url: str | None = None
    webhook_type: str | None = None
    webhook_min_severity: str | None = None


class NotificationSettingsOut(BaseModel):
    id: str
    entity_id: str
    email_enabled: bool
    email_recipients: str
    email_min_severity: str
    webhook_enabled: bool
    webhook_url: str
    webhook_type: str
    webhook_min_severity: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class NotificationSettingsTestResult(BaseModel):
    channel: str
    status: str
    error: str | None = None


# ── NotificationLog ────────────────────────────────────────────────
class NotificationLogOut(BaseModel):
    id: str
    alert_id: str | None
    entity_id: str
    channel: str
    recipient: str
    subject: str
    payload: str
    status: str
    attempts: str
    last_error: str
    sent_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}
