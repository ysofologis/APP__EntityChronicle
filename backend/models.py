import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, Boolean, Text, ForeignKey, TIMESTAMP, UniqueConstraint
from sqlalchemy.orm import relationship
from database import Base


def _utcnow():
    return datetime.now(timezone.utc)


def _uuid():
    return str(uuid.uuid4())


# ── Entity ─────────────────────────────────────────────────────────
class Entity(Base):
    __tablename__ = "entities"

    id         = Column(String, primary_key=True, default=_uuid)
    name       = Column(String, nullable=False, unique=True)
    normalized = Column(String, nullable=False)
    aliases    = Column(String, default="")               # comma-separated
    created_at = Column(TIMESTAMP, default=_utcnow)
    updated_at = Column(TIMESTAMP, default=_utcnow, onupdate=_utcnow)

    aspects  = relationship("Aspect", back_populates="entity", cascade="all, delete-orphan")
    analyses = relationship("AnalysisResult", back_populates="entity", cascade="all, delete-orphan")
    alerts   = relationship("Alert", back_populates="entity", cascade="all, delete-orphan")


# ── Aspect ─────────────────────────────────────────────────────────
class Aspect(Base):
    __tablename__ = "aspects"

    id          = Column(String, primary_key=True, default=_uuid)
    entity_id   = Column(String, ForeignKey("entities.id", ondelete="CASCADE"), nullable=False)
    label       = Column(String, nullable=False)
    description = Column(Text, default="")
    keywords    = Column(String, default="")               # comma-separated
    active      = Column(Boolean, default=True)
    created_at  = Column(TIMESTAMP, default=_utcnow)

    entity = relationship("Entity", back_populates="aspects")


# ── News Item ──────────────────────────────────────────────────────
class NewsItem(Base):
    __tablename__ = "news_items"

    id              = Column(String, primary_key=True, default=_uuid)
    title           = Column(String, nullable=False)
    source          = Column(String, nullable=False)
    url             = Column(String, nullable=False, unique=True)
    content_snippet = Column(Text, default="")
    published_at    = Column(TIMESTAMP, nullable=False)
    fetched_at      = Column(TIMESTAMP, default=_utcnow)

    analyses = relationship("AnalysisResult", back_populates="news_item", cascade="all, delete-orphan")


# ── Analysis Result ────────────────────────────────────────────────
class AnalysisResult(Base):
    __tablename__ = "analysis_results"
    __table_args__ = (
        UniqueConstraint("news_item_id", "entity_id", "aspect_id",
                         name="uq_analysis"),
    )

    id              = Column(String, primary_key=True, default=_uuid)
    news_item_id    = Column(String, ForeignKey("news_items.id", ondelete="CASCADE"), nullable=False)
    entity_id       = Column(String, ForeignKey("entities.id", ondelete="CASCADE"), nullable=False)
    aspect_id       = Column(String, ForeignKey("aspects.id", ondelete="CASCADE"), nullable=False)
    relevance_score = Column(Float, nullable=False)
    is_direct       = Column(Boolean, nullable=False)
    ai_confidence   = Column(Float, nullable=False)
    ai_reasoning    = Column(Text, default="")
    created_at      = Column(TIMESTAMP, default=_utcnow)

    news_item = relationship("NewsItem", back_populates="analyses")
    entity    = relationship("Entity", back_populates="analyses")


# ── Alert ──────────────────────────────────────────────────────────
class Alert(Base):
    __tablename__ = "alerts"

    id          = Column(String, primary_key=True, default=_uuid)
    entity_id   = Column(String, ForeignKey("entities.id", ondelete="CASCADE"), nullable=False)
    aspect_id   = Column(String, ForeignKey("aspects.id", ondelete="CASCADE"), nullable=False)
    analysis_id = Column(String, ForeignKey("analysis_results.id", ondelete="CASCADE"), nullable=False)
    title       = Column(String, nullable=False)
    severity    = Column(String, default="info")          # info | warning | critical
    is_read     = Column(Boolean, default=False)
    created_at  = Column(TIMESTAMP, default=_utcnow)

    entity  = relationship("Entity", back_populates="alerts")


# ── NotificationSettings ──────────────────────────────────────────
class NotificationSettings(Base):
    """Per-entity notification delivery preferences."""
    __tablename__ = "notification_settings"

    id           = Column(String, primary_key=True, default=_uuid)
    entity_id    = Column(String, ForeignKey("entities.id", ondelete="CASCADE"), nullable=False, unique=True)
    # Email delivery
    email_enabled       = Column(Boolean, default=False)
    email_recipients     = Column(String, default="")        # comma-separated
    email_min_severity  = Column(String, default="info")    # info | warning | critical
    # Webhook delivery
    webhook_enabled     = Column(Boolean, default=False)
    webhook_url         = Column(String, default="")
    webhook_type        = Column(String, default="generic") # generic | slack | discord | teams
    webhook_min_severity = Column(String, default="info")
    created_at  = Column(TIMESTAMP, default=_utcnow)
    updated_at  = Column(TIMESTAMP, default=_utcnow, onupdate=_utcnow)


# ── NotificationLog ────────────────────────────────────────────────
class NotificationLog(Base):
    """Audit trail for every notification delivery attempt."""
    __tablename__ = "notification_logs"

    id             = Column(String, primary_key=True, default=_uuid)
    alert_id       = Column(String, ForeignKey("alerts.id", ondelete="SET NULL"), nullable=True)
    entity_id      = Column(String, nullable=False)
    channel        = Column(String, nullable=False)         # email | slack | discord | teams | generic
    recipient      = Column(String, nullable=False)         # email address or webhook URL
    subject        = Column(String, default="")
    payload        = Column(Text, default="")               # JSON payload or error details
    status         = Column(String, default="pending")      # pending | sent | failed | retrying
    attempts       = Column(String, default="0")            # comma-separated ISO timestamps
    last_error     = Column(Text, default="")
    sent_at        = Column(TIMESTAMP, nullable=True)
    created_at     = Column(TIMESTAMP, default=_utcnow)
