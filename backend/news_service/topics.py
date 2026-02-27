"""Topic registry – defines available news topics and their feed sources.

To add a new topic:
  1.  Add a new ``TopicConfig`` entry to ``TOPICS``.
  2.  If it uses standard RSS feeds, just populate ``rss_sources``.
  3.  If it needs a custom fetcher (like Hacker News), set
      ``custom_fetcher`` to the dotted path of a callable with
      signature ``(limit: int) -> list[NewsItem]``.

The topic *key* (e.g. ``"ai"``) is used in API query parameters and as
a cache-key prefix.  It must be a short, URL-safe, lowercase string.
"""

from __future__ import annotations

import dataclasses
from typing import Optional


@dataclasses.dataclass(frozen=True)
class FeedSource:
    """A single RSS/Atom feed.

    Attributes:
        name: Human-readable source label shown in the UI.
        url: Full URL to the RSS or Atom feed.
    """

    name: str
    url: str


@dataclasses.dataclass(frozen=True)
class TopicConfig:
    """Configuration for a news topic.

    Attributes:
        key: URL-safe identifier (e.g. ``"ai"``).
        label: Display name shown in dropdowns (e.g. ``"AI News"``).
        default_limit: Default number of items to return.
        rss_sources: List of RSS/Atom feeds to aggregate.
        custom_fetcher: Optional dotted path to a custom fetcher
            function with signature ``(limit: int) -> list[NewsItem]``.
            When set, RSS sources are ignored.
    """

    key: str
    label: str
    default_limit: int = 10
    rss_sources: tuple[FeedSource, ...] = ()
    custom_fetcher: Optional[str] = None


# -----------------------------------------------------------------------
# Topic definitions – add new topics here
# -----------------------------------------------------------------------

TOPICS: dict[str, TopicConfig] = {}


def _register(topic: TopicConfig) -> None:
    """Adds a topic to the global registry."""
    TOPICS[topic.key] = topic


# -- AI News -------------------------------------------------------------

_register(TopicConfig(
    key="ai",
    label="AI News",
    default_limit=10,
    rss_sources=(
        FeedSource("The Verge - AI", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"),
        FeedSource("MIT Technology Review - AI", "https://www.technologyreview.com/topic/artificial-intelligence/feed"),
        FeedSource("VentureBeat - AI", "https://venturebeat.com/category/ai/feed/"),
        FeedSource("Google AI Blog", "https://blog.google/technology/ai/rss/"),
        FeedSource("OpenAI Blog", "https://openai.com/blog/rss.xml"),
        FeedSource("Ars Technica - AI", "https://feeds.arstechnica.com/arstechnica/technology-lab"),
        FeedSource("TechCrunch - AI", "https://techcrunch.com/category/artificial-intelligence/feed/"),
        FeedSource("Hugging Face Blog", "https://huggingface.co/blog/feed.xml"),
    ),
))

# -- London News ----------------------------------------------------------

_register(TopicConfig(
    key="london",
    label="London News",
    default_limit=10,
    rss_sources=(
        FeedSource("BBC News - London", "https://feeds.bbci.co.uk/news/england/london/rss.xml"),
        FeedSource("Evening Standard", "https://www.standard.co.uk/rss"),
        FeedSource("The Guardian - London", "https://www.theguardian.com/uk/london/rss"),
        FeedSource("City A.M.", "https://www.cityam.com/feed/"),
        FeedSource("Londonist", "https://londonist.com/feed"),
        FeedSource("Time Out London", "https://www.timeout.com/london/news/rss"),
    ),
))

# -- Hacker News ----------------------------------------------------------

_register(TopicConfig(
    key="hackernews",
    label="Hacker News",
    default_limit=15,
    custom_fetcher="news_service.hackernews.fetch_hackernews",
))
