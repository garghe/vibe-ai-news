"""Tests for the Flask API endpoints."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from app import create_app


@pytest.fixture()
def client():
    """Creates a test client for the Flask app."""
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


# -----------------------------------------------------------------------
# Sample data
# -----------------------------------------------------------------------

SAMPLE_ITEMS = [
    {
        "title": f"AI Headline {i}",
        "summary": f"Summary for article {i}.",
        "url": f"https://example.com/article-{i}",
        "source": "TestSource",
        "published_at": f"2026-02-{25 - i:02d}T12:00:00+00:00",
    }
    for i in range(12)
]


class TestApiNews:
    """Tests for GET /api/news."""

    @patch("app.get_news")
    def test_success_returns_up_to_10_items(self, mock_get_news, client):
        """GET /api/news returns at most 10 items sorted by date desc."""
        mock_get_news.return_value = SAMPLE_ITEMS[:10]
        resp = client.get("/api/news")

        assert resp.status_code == 200
        data = resp.get_json()
        assert isinstance(data, list)
        assert len(data) <= 10

    @patch("app.get_news")
    def test_items_sorted_by_date_desc(self, mock_get_news, client):
        """Items should be sorted newest-first."""
        mock_get_news.return_value = SAMPLE_ITEMS[:10]
        resp = client.get("/api/news")
        data = resp.get_json()

        dates = [item["published_at"] for item in data]
        assert dates == sorted(dates, reverse=True)

    @patch("app.get_news")
    def test_schema_keys_present(self, mock_get_news, client):
        """Each item must have the required keys."""
        mock_get_news.return_value = SAMPLE_ITEMS[:3]
        resp = client.get("/api/news")
        data = resp.get_json()

        required = {"title", "summary", "url", "source", "published_at"}
        for item in data:
            assert required.issubset(item.keys())
            for key in required:
                assert isinstance(item[key], str)

    @patch("app.get_news")
    def test_schema_types_correct(self, mock_get_news, client):
        """All required fields must be strings."""
        mock_get_news.return_value = SAMPLE_ITEMS[:1]
        resp = client.get("/api/news")
        data = resp.get_json()

        for item in data:
            assert isinstance(item["title"], str)
            assert isinstance(item["url"], str)
            assert item["url"].startswith("https://")

    @patch("app.get_news", side_effect=Exception("boom"))
    def test_internal_error_returns_500(self, mock_get_news, client):
        """Unexpected errors should return 500 with a JSON body."""
        resp = client.get("/api/news")
        assert resp.status_code == 500
        assert "error" in resp.get_json()

    def test_health_endpoint(self, client):
        """GET /health should return 200 with status ok."""
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.get_json()["status"] == "ok"


class TestApiNewsSearch:
    """Tests for GET /api/news/search."""

    @patch("app.search_news")
    def test_search_returns_matching_items(self, mock_search, client):
        """Search endpoint returns filtered items."""
        mock_search.return_value = SAMPLE_ITEMS[:2]
        resp = client.get("/api/news/search?q=AI")
        assert resp.status_code == 200
        data = resp.get_json()
        assert isinstance(data, list)
        assert len(data) == 2
        mock_search.assert_called_once_with(query="AI", topic="ai", limit=10)

    def test_search_missing_query_returns_400(self, client):
        """Missing 'q' param should return 400."""
        resp = client.get("/api/news/search")
        assert resp.status_code == 400
        assert "error" in resp.get_json()

    def test_search_empty_query_returns_400(self, client):
        """Empty 'q' param should return 400."""
        resp = client.get("/api/news/search?q=")
        assert resp.status_code == 400

    @patch("app.search_news", side_effect=Exception("boom"))
    def test_search_error_returns_500(self, mock_search, client):
        """Unexpected errors should return 500."""
        resp = client.get("/api/news/search?q=test")
        assert resp.status_code == 500
        assert "error" in resp.get_json()


# -----------------------------------------------------------------------
# Topic endpoints
# -----------------------------------------------------------------------


class TestApiTopics:
    """Tests for GET /api/topics."""

    def test_returns_topic_list(self, client):
        """Should return a list of available topics."""
        resp = client.get("/api/topics")
        assert resp.status_code == 200
        data = resp.get_json()
        assert isinstance(data, list)
        assert len(data) >= 3
        keys = {t["key"] for t in data}
        assert {"ai", "london", "hackernews"}.issubset(keys)

    def test_topic_has_required_fields(self, client):
        """Each topic dict should have key, label, and default_limit."""
        resp = client.get("/api/topics")
        for t in resp.get_json():
            assert "key" in t
            assert "label" in t
            assert "default_limit" in t


class TestApiTopicParam:
    """Tests for topic query parameter on /api/news and /api/news/search."""

    def test_unknown_topic_returns_400(self, client):
        """Unknown topic should return 400."""
        resp = client.get("/api/news?topic=nonexistent")
        assert resp.status_code == 400
        assert "error" in resp.get_json()

    @patch("app.get_news")
    def test_topic_param_forwarded(self, mock_get, client):
        """Topic query param is forwarded to get_news."""
        mock_get.return_value = SAMPLE_ITEMS[:5]
        resp = client.get("/api/news?topic=london")
        assert resp.status_code == 200
        mock_get.assert_called_once()

    def test_search_unknown_topic_returns_400(self, client):
        """Unknown topic on search should return 400."""
        resp = client.get("/api/news/search?q=test&topic=nonexistent")
        assert resp.status_code == 400
        assert "error" in resp.get_json()

    @patch("app.search_news")
    def test_search_topic_forwarded(self, mock_search, client):
        """Topic param should be forwarded to search_news."""
        mock_search.return_value = SAMPLE_ITEMS[:1]
        resp = client.get("/api/news/search?q=test&topic=london")
        assert resp.status_code == 200
        mock_search.assert_called_once_with(query="test", topic="london", limit=10)
