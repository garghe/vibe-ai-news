"""Hacker News fetcher – pulls top stories from the HN Firebase API.

Uses ``https://hacker-news.firebaseio.com/v0/`` to fetch the current
top-story IDs and then retrieves each item's details in parallel.
"""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from typing import Optional

import requests

from news_service.models import NewsItem

logger = logging.getLogger(__name__)

_HN_API = "https://hacker-news.firebaseio.com/v0"
_TIMEOUT = 5  # seconds


def _fetch_item(item_id: int) -> Optional[NewsItem]:
    """Fetches a single HN item by ID.

    Args:
        item_id: Hacker News item identifier.

    Returns:
        A NewsItem or None if the item cannot be fetched / is invalid.
    """
    try:
        resp = requests.get(f"{_HN_API}/item/{item_id}.json", timeout=_TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        logger.warning("Failed to fetch HN item %d", item_id)
        return None

    if not data or data.get("type") != "story":
        return None

    title = data.get("title", "").strip()
    if not title:
        return None

    url = data.get("url", f"https://news.ycombinator.com/item?id={item_id}")
    published_dt = datetime.fromtimestamp(
        data.get("time", 0), tz=timezone.utc
    )

    score = data.get("score", 0)
    descendants = data.get("descendants", 0)
    summary = f"Score: {score} · {descendants} comments"

    return NewsItem(
        title=title,
        summary=summary,
        url=url,
        source="Hacker News",
        published_at=published_dt.isoformat(),
    )


def fetch_hackernews(limit: int = 15) -> list[NewsItem]:
    """Fetches the top stories from Hacker News.

    Args:
        limit: Maximum number of stories to return.

    Returns:
        List of NewsItem instances sorted by HN ranking.
    """
    try:
        resp = requests.get(f"{_HN_API}/topstories.json", timeout=_TIMEOUT)
        resp.raise_for_status()
        story_ids: list[int] = resp.json()[:limit]
    except Exception:
        logger.exception("Failed to fetch HN top stories list")
        return []

    items: list[NewsItem] = []
    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = {pool.submit(_fetch_item, sid): sid for sid in story_ids}
        for future in as_completed(futures):
            result = future.result()
            if result is not None:
                items.append(result)

    # Preserve HN ranking order (by position in story_ids)
    id_order = {sid: idx for idx, sid in enumerate(story_ids)}
    items.sort(
        key=lambda n: id_order.get(
            int(n.url.split("id=")[-1]) if "item?id=" in n.url else -1, 999
        )
    )

    logger.info("Fetched %d stories from Hacker News", len(items))
    return items[:limit]
