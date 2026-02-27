"""Data models for the AI news aggregator.

Defines the canonical schema for news items returned by the API.
"""

from __future__ import annotations

import dataclasses
import datetime


@dataclasses.dataclass(frozen=True)
class NewsItem:
    """Represents a single AI news article.

    Attributes:
        title: Headline of the article.
        summary: Short plain-text summary (HTML stripped).
        url: Absolute URL to the original article.
        source: Human-readable name of the news source.
        published_at: Publication timestamp in UTC ISO 8601.
    """

    title: str
    summary: str
    url: str
    source: str
    published_at: str

    def to_dict(self) -> dict:
        """Serialises the news item to a JSON-compatible dict."""
        return dataclasses.asdict(self)

    @staticmethod
    def validate(item: dict) -> bool:
        """Checks that a dict has all required keys with correct types.

        Args:
            item: Dictionary to validate.

        Returns:
            True if valid, False otherwise.
        """
        required_keys = {"title", "summary", "url", "source", "published_at"}
        if not required_keys.issubset(item.keys()):
            return False
        return all(isinstance(item[k], str) for k in required_keys)
