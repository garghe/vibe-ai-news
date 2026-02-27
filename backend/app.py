"""Flask application for the News Aggregator API.

Exposes REST endpoints for fetching and searching news across multiple
topics (AI, London, Hacker News, etc.).  Supports CORS, rate limiting,
structured logging, and configuration via environment variables.
"""

from __future__ import annotations

import logging
import os
import time
from collections import defaultdict

from flask import Flask, jsonify, request
from flask_cors import CORS

from news_service.aggregator import get_available_topics, get_news, search_news
from news_service.topics import TOPICS

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# App factory
# ---------------------------------------------------------------------------


def create_app() -> Flask:
    """Creates and configures the Flask application.

    Returns:
        Configured Flask app instance.
    """
    app = Flask(__name__)

    # CORS
    allowed_origins = os.environ.get("ALLOWED_ORIGINS", "*")
    CORS(app, origins=allowed_origins.split(","))

    # ------------------------------------------------------------------
    # Simple in-memory rate limiter (60 requests per minute per IP)
    # ------------------------------------------------------------------
    _rate_store: dict[str, list[float]] = defaultdict(list)
    _rate_limit = 60
    _rate_window = 60.0  # seconds

    @app.before_request
    def _rate_limit_check() -> tuple | None:
        """Enforces per-IP rate limiting on /api/* routes."""
        if not request.path.startswith("/api/"):
            return None

        ip = request.remote_addr or "unknown"
        now = time.time()

        # Prune old entries
        _rate_store[ip] = [
            ts for ts in _rate_store[ip] if now - ts < _rate_window
        ]

        if len(_rate_store[ip]) >= _rate_limit:
            logger.warning("Rate limit exceeded for %s", ip)
            return jsonify({"error": "Rate limit exceeded. Try again later."}), 429

        _rate_store[ip].append(now)
        return None

    # ------------------------------------------------------------------
    # Routes
    # ------------------------------------------------------------------

    @app.route("/api/topics", methods=["GET"])
    def api_topics():
        """Returns the list of available news topics.

        Returns:
            JSON array of topic objects with key, label, default_limit.
        """
        return jsonify(get_available_topics())

    @app.route("/api/news", methods=["GET"])
    def api_news():
        """Returns news items for a given topic.

        Query params:
            topic: Topic key (default "ai").

        Returns:
            JSON array of news item objects.
        """
        topic = request.args.get("topic", "ai").strip().lower()
        if topic not in TOPICS:
            return jsonify({"error": f"Unknown topic: {topic!r}"}), 400

        config = TOPICS[topic]
        logger.info("GET /api/news?topic=%s from %s", topic, request.remote_addr)
        try:
            items = get_news(topic=topic, limit=config.default_limit)
            logger.info("Responding with %d items for topic '%s'", len(items), topic)
            return jsonify(items)
        except Exception:
            logger.exception("Unexpected error in /api/news")
            return jsonify({"error": "Internal server error"}), 500

    @app.route("/api/news/search", methods=["GET"])
    def api_news_search():
        """Searches news for a given query string within a topic.

        Query params:
            q: Search term (required).
            topic: Topic key (default "ai").

        Returns:
            JSON array of matching news item objects.
        """
        query = request.args.get("q", "").strip()
        if not query:
            return jsonify({"error": "Missing required query parameter 'q'"}), 400

        topic = request.args.get("topic", "ai").strip().lower()
        if topic not in TOPICS:
            return jsonify({"error": f"Unknown topic: {topic!r}"}), 400

        logger.info(
            "GET /api/news/search?q=%s&topic=%s from %s",
            query, topic, request.remote_addr,
        )
        try:
            items = search_news(query=query, topic=topic, limit=10)
            logger.info("Search responded with %d items", len(items))
            return jsonify(items)
        except Exception:
            logger.exception("Unexpected error in /api/news/search")
            return jsonify({"error": "Internal server error"}), 500

    @app.route("/health", methods=["GET"])
    def health():
        """Health-check endpoint."""
        return jsonify({"status": "ok"})

    return app


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app = create_app()
    logger.info("Starting AI News API on port %d", port)
    app.run(host="0.0.0.0", port=port, debug=False)
