import os

# ── Project paths ──────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "entity_chronicle.db")

# ── News API (free tier: 100 req/day) ──────────────────────────────
NEWSAPI_KEY = os.getenv("NEWSAPI_KEY", "")
NEWSAPI_BASE = "https://newsapi.org/v2"

# ── LLM API (optional, for enhanced reasoning) ─────────────────────
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
LLM_ENDPOINT = os.getenv("LLM_ENDPOINT", "https://api.openai.com/v1")

# ── AI Pipeline ────────────────────────────────────────────────────
# BGE models are optimized for asymmetric retrieval (query vs document)
EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
INDIRECT_THRESHOLD = 0.35      # cosine similarity threshold
ALERT_THRESHOLD = 0.40         # min relevance to generate alert
NEWS_POLL_INTERVAL_MIN = 30    # ingestion worker interval
SCHEDULER_ENABLED = os.getenv("SCHEDULER_ENABLED", "true").lower() in ("1", "true", "yes")

# ── App ────────────────────────────────────────────────────────────
APP_TITLE = "EntityChronicle MVP"
APP_VERSION = "0.1.0"

# ── SMTP ────────────────────────────────────────────────────────────
SMTP_HOST     = os.getenv("SMTP_HOST", "localhost")
SMTP_PORT     = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER     = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM     = os.getenv("SMTP_FROM", "noreply@entitychronicle.local")
SMTP_USE_TLS  = os.getenv("SMTP_USE_TLS", "true").lower() in ("1", "true", "yes")