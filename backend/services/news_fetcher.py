"""
Automated news fetching service using NewsAPI.

Fetches articles for tracked entities by searching their name + aliases.
Configurable per-entity or global interval.
"""
import logging
import os
from datetime import datetime, timezone, timedelta
from typing import Optional

import httpx

log = logging.getLogger(__name__)

# Config — API key from env or fallback
NEWS_API_KEY = os.getenv("NEWS_API_KEY", "")
NEWS_API_BASE = "https://newsapi.org/v2"

# How far back to look on each poll (NewsAPI free tier: max 30 days back)
FETCH_LOOKBACK_HOURS = 24
MAX_ARTICLES_PER_QUERY = 20


async def fetch_articles_for_entity(
    name: str,
    aliases: str = "",
    lookback_hours: int = FETCH_LOOKBACK_HOURS,
) -> list[dict]:
    """
    Fetch recent news articles for an entity by searching its name/aliases.

    Returns list of dicts with keys:
        title, source, url, content_snippet, published_at
    """
    if not NEWS_API_KEY:
        log.warning("NEWS_API_KEY not set — skipping live fetch")
        return await _mock_fetch(name, aliases)

    # Build query from name + aliases
    query_parts = [name]
    alias_list = [a.strip() for a in aliases.split(",") if a.strip()]
    query_parts.extend(alias_list)
    query = " OR ".join(f'"{q}"' for q in query_parts)

    since = (datetime.now(timezone.utc) - timedelta(hours=lookback_hours)).isoformat()

    params = {
        "q": query,
        "from": since,
        "sortBy": "publishedAt",
        "pageSize": MAX_ARTICLES_PER_QUERY,
        "language": "en",
    }

    async with httpx.AsyncClient(timeout=30) as client:
        try:
            resp = await client.get(f"{NEWS_API_BASE}/everything", params=params)
            resp.raise_for_status()
            data = resp.json()

            articles = []
            for item in data.get("articles", []):
                title = (item.get("title") or "").strip()
                if not title:
                    continue
                articles.append({
                    "title": title,
                    "source": (item.get("source") or {}).get("name", "NewsAPI") or "NewsAPI",
                    "url": (item.get("url") or "").strip(),
                    "content_snippet": (item.get("description") or item.get("content") or "")[:500],
                    "published_at": item.get("publishedAt", datetime.now(timezone.utc).isoformat()),
                })
            log.info("Fetched %d articles for '%s'", len(articles), name)
            return articles

        except httpx.HTTPStatusError as e:
            log.error("NewsAPI HTTP error for '%s': %s %s", name, e.response.status_code, e.response.text[:200])
            return []
        except Exception as e:
            log.error("Failed to fetch news for '%s': %s", name, str(e))
            return []


async def _mock_fetch(name: str, aliases: str = "") -> list[dict]:
    """
    Mock fetcher for when NEWS_API_KEY is not set.
    Returns simulated recent headlines using search terms.
    """
    # Try to actually fetch a simple web search as fallback
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            search_q = name.replace(" ", "+")
            url = f"https://news.google.com/rss/search?q={search_q}&hl=en-US&gl=US&ceid=US:en"
            resp = await client.get(url, headers={
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
            })
            if resp.status_code == 200:
                # Parse basic RSS
                articles = []
                import xml.etree.ElementTree as ET
                root = ET.fromstring(resp.text)
                # RSS 2.0 namespace
                ns = {"": "http://www.w3.org/2005/Atom"}
                for entry in root.iter("{http://www.w3.org/2005/Atom}entry") if False else []:
                    pass  # skip complex parsing
                # Simple string parsing fallback
                import re
                titles = re.findall(r"<title>(.*?)</title>", resp.text)
                links = re.findall(r"<link>(.*?)</link>", resp.text)
                descs = re.findall(r"<description>(.*?)</description>", resp.text)

                # Skip the first title which is the feed title
                for i in range(1, min(len(titles), 11)):
                    title = titles[i].strip()
                    if not title or title.startswith("<!["):
                        continue
                    # CDATA handling
                    title = title.replace("<![CDATA[", "").replace("]]>", "").strip()
                    link = links[i] if i < len(links) else ""
                    desc = descs[i] if i < len(descs) else ""
                    desc = desc.replace("<![CDATA[", "").replace("]]>", "").strip()
                    articles.append({
                        "title": title,
                        "source": "Google News",
                        "url": link,
                        "content_snippet": desc[:500],
                        "published_at": datetime.now(timezone.utc).isoformat(),
                    })
                if articles:
                    log.info("Fetched %d articles for '%s' via Google RSS", len(articles), name)
                    return articles
    except Exception as e:
        log.debug("Google RSS fallback failed: %s", str(e))

    log.info("No articles found for '%s' (no API key, no fallback)", name)
    return []
