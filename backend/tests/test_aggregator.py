"""Tests for the news aggregator module."""

from __future__ import annotations

import time
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest

from news_service.aggregator import (
    _canonical_url,
    _deduplicate,
    _parse_date,
    _strip_html,
    clear_cache,
    get_available_topics,
    get_news,
    search_news,
)
from news_service.models import NewsItem


# -----------------------------------------------------------------------
# HTML stripping
# -----------------------------------------------------------------------


class TestStripHtml:
    """Tests for _strip_html helper."""

    def test_removes_tags(self):
        assert _strip_html("<p>Hello <b>world</b></p>") == "Hello world"

    def test_unescapes_entities(self):
        assert _strip_html("AT&amp;T") == "AT&T"

    def test_collapses_whitespace(self):
        assert _strip_html("  hello   world  ") == "hello world"


# -----------------------------------------------------------------------
# URL normalisation
# -----------------------------------------------------------------------


class TestCanonicalUrl:
    """Tests for _canonical_url helper."""

    def test_strips_utm_params(self):
        url = "https://example.com/article?utm_source=rss&id=7"
        assert "utm" not in _canonical_url(url)
        assert "id=7" in _canonical_url(url)

    def test_strips_fragment(self):
        url = "https://example.com/article#comments"
        assert "#" not in _canonical_url(url)

    def test_strips_trailing_slash(self):
        url = "https://example.com/article/"
        assert _canonical_url(url).endswith("article")


# -----------------------------------------------------------------------
# Date parsing
# -----------------------------------------------------------------------


class TestParseDate:
    """Tests for _parse_date helper."""

    def test_iso_format(self):
        dt = _parse_date("2026-02-25T12:00:00Z")
        assert dt is not None
        assert dt.tzinfo is not None
        assert dt.year == 2026

    def test_rfc2822(self):
        dt = _parse_date("Tue, 25 Feb 2026 12:00:00 GMT")
        assert dt is not None

    def test_invalid_returns_none(self):
        assert _parse_date("not-a-date") is None


# -----------------------------------------------------------------------
# Deduplication
# -----------------------------------------------------------------------


def _make_feed_entry(title: str, link: str, published: str):
    """Creates a minimal feedparser-like entry dict."""
    return MagicMock(
        get=lambda k, default="": {
            "title": title,
            "summary": f"Summary of {title}",
            "link": link,
            "published": published,
        }.get(k, default),
    )


class TestDeduplication:
    """Tests for deduplication logic inside get_news."""

    @patch("news_service.aggregator._fetch_with_retry")
    def test_deduplicates_by_url(self, mock_fetch):
        """Identical URLs should produce only one item."""
        clear_cache()

        entries = [
            {"title": "Article A", "summary": "Sum A", "link": "https://example.com/a", "published": "2026-02-25T10:00:00Z"},
            {"title": "Article A Copy", "summary": "Sum A2", "link": "https://example.com/a", "published": "2026-02-25T09:00:00Z"},
            {"title": "Article B", "summary": "Sum B", "link": "https://example.com/b", "published": "2026-02-25T08:00:00Z"},
        ]

        feed_mock = MagicMock()
        feed_mock.bozo = False
        feed_mock.entries = []
        for e in entries:
            entry = MagicMock()
            entry.get = lambda k, default="", _e=e: _e.get(k, default)
            feed_mock.entries.append(entry)

        mock_fetch.return_value = feed_mock

        items = get_news(limit=10)
        urls = [i["url"] for i in items]
        assert len(urls) == len(set(urls)), "Duplicate URLs found"

    @patch("news_service.aggregator._fetch_with_retry")
    def test_deduplicates_by_title(self, mock_fetch):
        """Same title (case-insensitive) from different URLs should dedupe."""
        clear_cache()

        entries = [
            {"title": "Same Title", "summary": "Sum", "link": "https://a.com/1", "published": "2026-02-25T10:00:00Z"},
            {"title": "same title", "summary": "Sum", "link": "https://b.com/2", "published": "2026-02-25T09:00:00Z"},
        ]

        feed_mock = MagicMock()
        feed_mock.bozo = False
        feed_mock.entries = []
        for e in entries:
            entry = MagicMock()
            entry.get = lambda k, default="", _e=e: _e.get(k, default)
            feed_mock.entries.append(entry)

        mock_fetch.return_value = feed_mock

        items = get_news(limit=10)
        titles = [i["title"].casefold() for i in items]
        assert len(titles) == len(set(titles)), "Duplicate titles found"


# -----------------------------------------------------------------------
# Caching
# -----------------------------------------------------------------------


class TestCaching:
    """Tests for in-memory TTL cache."""

    @patch("news_service.aggregator._fetch_with_retry")
    def test_cache_hit_skips_fetch(self, mock_fetch):
        """Second call within TTL should not re-fetch feeds."""
        clear_cache()

        feed_mock = MagicMock()
        feed_mock.bozo = False
        entry = MagicMock()
        entry.get = lambda k, default="": {
            "title": "Cached Article",
            "summary": "Cached summary",
            "link": "https://example.com/cached",
            "published": "2026-02-25T12:00:00Z",
        }.get(k, default)
        feed_mock.entries = [entry]
        mock_fetch.return_value = feed_mock

        # First call populates cache
        get_news(limit=10)
        call_count_after_first = mock_fetch.call_count

        # Second call should use cache
        get_news(limit=10)
        assert mock_fetch.call_count == call_count_after_first

    @patch("news_service.aggregator._fetch_with_retry")
    def test_cache_cleared(self, mock_fetch):
        """After clear_cache(), the next call should re-fetch."""
        clear_cache()

        feed_mock = MagicMock()
        feed_mock.bozo = False
        entry = MagicMock()
        entry.get = lambda k, default="": {
            "title": "Fresh Article",
            "summary": "Fresh",
            "link": "https://example.com/fresh",
            "published": "2026-02-25T12:00:00Z",
        }.get(k, default)
        feed_mock.entries = [entry]
        mock_fetch.return_value = feed_mock

        get_news(limit=10)
        first_count = mock_fetch.call_count

        clear_cache()
        get_news(limit=10)
        assert mock_fetch.call_count > first_count


# -----------------------------------------------------------------------
# Feed failure resilience
# -----------------------------------------------------------------------


class TestFeedResilience:
    """Tests that aggregator handles feed failures gracefully."""

    @patch("news_service.aggregator._fetch_with_retry")
    def test_returns_partial_when_feeds_fail(self, mock_fetch):
        """When some feeds fail the aggregator still returns available data."""
        clear_cache()

        call_count = {"n": 0}

        def side_effect(url, retries=3):
            call_count["n"] += 1
            if call_count["n"] % 2 == 0:
                return None  # simulate failure
            feed = MagicMock()
            feed.bozo = False
            entry = MagicMock()
            entry.get = lambda k, default="", _n=call_count["n"]: {
                "title": f"Article {_n}",
                "summary": f"Summary {_n}",
                "link": f"https://example.com/{_n}",
                "published": "2026-02-25T12:00:00Z",
            }.get(k, default)
            feed.entries = [entry]
            return feed

        mock_fetch.side_effect = side_effect

        items = get_news(limit=10)
        # Some feeds failed, but we should still have items from the others
        assert len(items) > 0


# -----------------------------------------------------------------------
# NewsItem model
# -----------------------------------------------------------------------


class TestNewsItemModel:
    """Tests for the NewsItem dataclass."""

    def test_to_dict(self):
        item = NewsItem(
            title="T",
            summary="S",
            url="https://x.com",
            source="Src",
            published_at="2026-02-25T00:00:00+00:00",
        )
        d = item.to_dict()
        assert d["title"] == "T"
        assert isinstance(d, dict)

    def test_validate_valid(self):
        d = {
            "title": "T",
            "summary": "S",
            "url": "https://x.com",
            "source": "Src",
            "published_at": "2026-02-25T00:00:00+00:00",
        }
        assert NewsItem.validate(d) is True

    def test_validate_missing_key(self):
        assert NewsItem.validate({"title": "T"}) is False

    def test_validate_wrong_type(self):
        d = {
            "title": 123,
            "summary": "S",
            "url": "https://x.com",
            "source": "Src",
            "published_at": "2026-02-25T00:00:00+00:00",
        }
        assert NewsItem.validate(d) is False


# -----------------------------------------------------------------------
# get_available_topics
# -----------------------------------------------------------------------


class TestGetAvailableTopics:
    """Tests for the topic listing function."""

    def test_returns_list_with_expected_topics(self):
        topics = get_available_topics()
        assert isinstance(topics, list)
        keys = {t["key"] for t in topics}
        assert "ai" in keys
        assert "london" in keys
        assert "hackernews" in keys

    def test_topic_dict_shape(self):
        for t in get_available_topics():
            assert "key" in t
            assert "label" in t
            assert "default_limit" in t
            assert isinstance(t["default_limit"], int)


# -----------------------------------------------------------------------
# Deduplication helper
# -----------------------------------------------------------------------


class TestDeduplicateHelper:
    """Tests for the extracted _deduplicate function."""

    def test_removes_duplicate_urls(self):
        item_a = NewsItem("A", "s", "https://example.com/1", "Src", "t")
        item_b = NewsItem("B", "s", "https://example.com/1", "Src", "t")
        assert len(_deduplicate([item_a, item_b])) == 1

    def test_removes_duplicate_titles(self):
        item_a = NewsItem("Same", "s", "https://a.com/1", "Src", "t")
        item_b = NewsItem("same", "s", "https://b.com/2", "Src", "t")
        assert len(_deduplicate([item_a, item_b])) == 1

    def test_keeps_unique(self):
        item_a = NewsItem("A", "s", "https://a.com/1", "Src", "t")
        item_b = NewsItem("B", "s", "https://b.com/2", "Src", "t")
        assert len(_deduplicate([item_a, item_b])) == 2


# -----------------------------------------------------------------------
# Topic-aware get_news
# -----------------------------------------------------------------------


class TestGetNewsTopicAware:
    """Tests for get_news with different topics."""

    @patch("news_service.aggregator._resolve_custom_fetcher")
    def test_hackernews_uses_custom_fetcher(self, mock_resolve):
        """The hackernews topic should use its custom fetcher."""
        clear_cache()
        mock_fn = MagicMock(return_value=[
            NewsItem(f"HN {i}", "s", f"https://hn.com/{i}", "HN", "t")
            for i in range(15)
        ])
        mock_resolve.return_value = mock_fn

        items = get_news(topic="hackernews", limit=15)
        mock_resolve.assert_called_once()
        mock_fn.assert_called_once_with(limit=15)
        assert len(items) == 15

    def test_unknown_topic_raises_key_error(self):
        with pytest.raises(KeyError):
            get_news(topic="nonexistent_topic")


# -----------------------------------------------------------------------
# search_news (topic-aware)
# -----------------------------------------------------------------------


class TestSearchNews:
    """Tests for the search_news function."""

    @patch("news_service.aggregator.get_news")
    def test_matches_title(self, mock_get):
        mock_get.return_value = [
            {"title": "AI breakthrough", "summary": "Details", "url": "u",
             "source": "S", "published_at": "t"},
            {"title": "Weather", "summary": "Sunny", "url": "v",
             "source": "S", "published_at": "t"},
        ]
        results = search_news(query="AI", topic="ai")
        assert len(results) == 1
        assert "AI" in results[0]["title"]

    @patch("news_service.aggregator.get_news")
    def test_matches_summary(self, mock_get):
        mock_get.return_value = [
            {"title": "Title", "summary": "London event today", "url": "u",
             "source": "S", "published_at": "t"},
        ]
        results = search_news(query="london", topic="london")
        assert len(results) == 1

    @patch("news_service.aggregator.get_news")
    def test_empty_query_returns_empty(self, mock_get):
        assert search_news(query="", topic="ai") == []
        mock_get.assert_not_called()

    @patch("news_service.aggregator.get_news")
    def test_respects_limit(self, mock_get):
        mock_get.return_value = [
            {"title": f"AI {i}", "summary": "AI stuff", "url": f"u{i}",
             "source": "S", "published_at": "t"}
            for i in range(20)
        ]
        results = search_news(query="AI", topic="ai", limit=5)
        assert len(results) <= 5
