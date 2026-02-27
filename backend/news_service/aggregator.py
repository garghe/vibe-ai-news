"""News aggregator – fetches, deduplicates, and caches feeds.

Supports multiple topics via the topics registry.  Each topic can
use standard RSS/Atom feeds or a custom fetcher callable.

Implements retry with back-off, timeouts, HTML sanitisation, and
in-memory TTL caching.
"""

from __future__ import annotations

import html
import importlib
import logging
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlparse, urlunparse, urlencode, parse_qs

import certifi
import feedparser
from dateutil import parser as dateutil_parser

# Ensure urllib (used by feedparser) trusts the certifi CA bundle.
os.environ.setdefault("SSL_CERT_FILE", certifi.where())

from news_service.models import NewsItem
from news_service.topics import TOPICS, TopicConfig

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Configuration helpers
# ---------------------------------------------------------------------------

CACHE_TTL: int = int(os.environ.get("CACHE_TTL_SECONDS", "300"))
_FEED_TIMEOUT: int = int(os.environ.get("FEED_TIMEOUT", "15"))
_MAX_RETRIES: int = int(os.environ.get("MAX_RETRIES", "2"))
_RETRY_BACKOFF: float = float(os.environ.get("RETRY_BACKOFF", "1.0"))

# ---------------------------------------------------------------------------
# In-memory cache
# ---------------------------------------------------------------------------

_cache: dict[str, tuple[float, list[dict]]] = {}
_cache_lock = threading.Lock()


def _get_cached(key: str) -> Optional[list[dict]]:
    with _cache_lock:
        entry = _cache.get(key)
        if entry is None:
            return None
        ts, data = entry
        if time.time() - ts > CACHE_TTL:
            del _cache[key]
            return None
        return data


def _set_cached(key: str, data: list[dict]) -> None:
    with _cache_lock:
        _cache[key] = (time.time(), data)


def clear_cache() -> None:
    """Clears the entire in-memory cache."""
    with _cache_lock:
        _cache.clear()
    logger.info("Cache cleared")


# ---------------------------------------------------------------------------
# Text & URL helpers
# ---------------------------------------------------------------------------

_HTML_TAG_RE = re.compile(r"<[^>]+>")


def _strip_html(text: str) -> str:
    """Strips HTML tags and decodes HTML entities."""
    if not text:
        return ""
    cleaned = _HTML_TAG_RE.sub("", text)
    cleaned = html.unescape(cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def _canonical_url(url: str) -> str:
    """Normalises a URL for deduplication."""
    try:
        parsed = urlparse(url.strip())
        host = parsed.hostname or ""
        host = host.lower().removeprefix("www.")
        path = parsed.path.rstrip("/") or "/"
        qs = parse_qs(parsed.query)
        qs.pop("utm_source", None)
        qs.pop("utm_medium", None)
        qs.pop("utm_campaign", None)
        clean_query = urlencode(sorted(qs.items()), doseq=True) if qs else ""
        return urlunparse(("", host, path, "", clean_query, ""))
    except Exception:
        return url


def _parse_date(raw: str) -> Optional[datetime]:
    """Best-effort date parsing returning a UTC-aware datetime."""
    if not raw:
        return None
    try:
        dt = dateutil_parser.parse(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except (ValueError, OverflowError):
        return None


# ---------------------------------------------------------------------------
# Feed fetching
# ---------------------------------------------------------------------------


def _fetch_with_retry(
    url: str, retries: int = _MAX_RETRIES
) -> Optional[feedparser.FeedParserDict]:
    """Fetches an RSS/Atom feed URL with retry + exponential back-off."""
    last_error: Exception | None = None
    for attempt in range(1, retries + 2):
        try:
            feed = feedparser.parse(
                url, request_headers={"User-Agent": "NewsAggregator/1.0"}
            )
            if feed.bozo and not feed.entries:
                raise RuntimeError(f"Feed parse error: {feed.bozo_exception}")
            return feed
        except Exception as exc:
            last_error = exc
            logger.warning(
                "Attempt %d/%d failed for %s: %s",
                attempt,
                retries + 1,
                url,
                exc,
                exc_info=True,
            )
            if attempt <= retries:
                time.sleep(_RETRY_BACKOFF * (2 ** (attempt - 1)))
    logger.error(
        "All %d attempts failed for %s – last error: %s",
        retries + 1,
        url,
        last_error,
    )
    return None


def _entries_from_feed(source_name: str, source_url: str) -> list[NewsItem]:
    """Fetches a single RSS source and returns parsed NewsItems."""
    feed = _fetch_with_retry(source_url)
    if feed is None:
        return []

    items: list[NewsItem] = []
    for entry in feed.entries:
        title = _strip_html(entry.get("title", "")).strip()
        if not title:
            continue

        summary_raw = entry.get("summary", entry.get("description", ""))
        summary = _strip_html(summary_raw)[:500]

        link = entry.get("link", "")
        if not link or not link.startswith("http"):
            continue

        published_raw = entry.get("published", entry.get("updated", ""))
        published_dt = _parse_date(published_raw) if published_raw else None
        if published_dt is None:
            published_dt = datetime.now(timezone.utc)

        items.append(
            NewsItem(
                title=title,
                summary=summary,
                url=link,
                source=source_name,
                published_at=published_dt.isoformat(),
            )
        )
    logger.info("Fetched %d entries from %s", len(items), source_name)
    return items


# ---------------------------------------------------------------------------
# Deduplication
# ---------------------------------------------------------------------------


def _deduplicate(items: list[NewsItem]) -> list[NewsItem]:
    """Remove duplicates by canonical URL and normalised title."""
    seen_urls: set[str] = set()
    seen_titles: set[str] = set()
    unique: list[NewsItem] = []
    for item in items:
        canon = _canonical_url(item.url)
        norm_title = item.title.casefold().strip()
        if canon in seen_urls or norm_title in seen_titles:
            continue
        seen_urls.add(canon)
        seen_titles.add(norm_title)
        unique.append(item)
    return unique


# ---------------------------------------------------------------------------
# Custom fetcher resolution
# ---------------------------------------------------------------------------


def _resolve_custom_fetcher(dotted_path: str):
    """Dynamically imports and returns a callable from a dotted path."""
    module_path, _, func_name = dotted_path.rpartition(".")
    module = importlib.import_module(module_path)
    return getattr(module, func_name)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def get_available_topics() -> list[dict]:
    """Returns metadata for all registered topics.

    Returns:
        List of dicts with key, label, and default_limit.
    """
    return [
        {"key": t.key, "label": t.label, "default_limit": t.default_limit}
        for t in TOPICS.values()
    ]


def get_news(topic: str = "ai", limit: int | None = None) -> list[dict]:
    """Fetches news for the given topic.

    Args:
        topic: Topic key (must exist in TOPICS registry).
        limit: Max items to return; defaults to the topic's default_limit.

    Returns:
        List of NewsItem dicts sorted by published time desc.
    """
    config = TOPICS[topic]
    if limit is None:
        limit = config.default_limit

    cache_key = f"news_{topic}_{limit}"
    cached = _get_cached(cache_key)
    if cached is not None:
        logger.info(
            "Returning cached news for topic '%s' (%d items)", topic, len(cached)
        )
        return cached

    logger.info("Cache miss for topic '%s' – fetching", topic)

    all_items: list[NewsItem] = []

    if config.custom_fetcher:
        fetcher = _resolve_custom_fetcher(config.custom_fetcher)
        try:
            all_items = fetcher(limit=limit)
        except Exception:
            logger.exception("Custom fetcher failed for topic '%s'", topic)
    else:
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = {
                pool.submit(_entries_from_feed, src.name, src.url): src
                for src in config.rss_sources
            }
            for future in as_completed(futures):
                try:
                    all_items.extend(future.result())
                except Exception:
                    logger.exception(
                        "Unexpected error from feed %s", futures[future].name
                    )

    unique = _deduplicate(all_items)
    unique.sort(key=lambda n: n.published_at, reverse=True)

    result = [item.to_dict() for item in unique[:limit]]
    _set_cached(cache_key, result)

    logger.info("Returning %d fresh items for topic '%s'", len(result), topic)
    return result


def search_news(query: str, topic: str = "ai", limit: int = 10) -> list[dict]:
    """Searches news for the given topic matching *query*.

    Args:
        query: Search term (case-insensitive substring).
        topic: Topic key.
        limit: Max results.

    Returns:
        List of matching NewsItem dicts sorted by published time desc.
    """
    if not query or not query.strip():
        return []

    all_items = get_news(topic=topic, limit=100)

    needle = query.casefold()
    matched = [
        item
        for item in all_items
        if needle in item["title"].casefold()
        or needle in item["summary"].casefold()
    ]

    logger.info(
        "Search for '%s' in topic '%s' matched %d of %d items",
        query,
        topic,
        len(matched),
        len(all_items),
    )
    return matched[:limit]
