import { useCallback, useEffect, useState } from "react";
import { fetchNews, fetchTopics, searchNews } from "./api";
import NewsGrid from "./components/NewsGrid";
import SearchBox from "./components/SearchBox";
import TopicSelector from "./components/TopicSelector";
import type { NewsItem, Topic } from "./types";

function App() {
  const [topics, setTopics] = useState<Topic[]>([]);
  const [selectedTopic, setSelectedTopic] = useState("ai");
  const [items, setItems] = useState<NewsItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [isSearchResult, setIsSearchResult] = useState(false);

  // Load available topics on mount
  useEffect(() => {
    fetchTopics()
      .then(setTopics)
      .catch(() => {
        /* topics endpoint optional – fall back to empty list */
      });
  }, []);

  const load = useCallback(
    async (topic: string = selectedTopic) => {
      setLoading(true);
      setError(null);
      setIsSearchResult(false);
      setSearchQuery("");
      try {
        const data = await fetchNews(topic);
        setItems(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Unknown error");
      } finally {
        setLoading(false);
      }
    },
    [selectedTopic],
  );

  const handleSearch = useCallback(
    async (query: string) => {
      if (!query.trim()) {
        load();
        return;
      }
      setLoading(true);
      setError(null);
      setSearchQuery(query);
      setIsSearchResult(true);
      try {
        const data = await searchNews(query, selectedTopic);
        setItems(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Unknown error");
      } finally {
        setLoading(false);
      }
    },
    [load, selectedTopic],
  );

  const handleTopicChange = useCallback(
    (key: string) => {
      setSelectedTopic(key);
      load(key);
    },
    [load],
  );

  useEffect(() => {
    load();
  }, [load]);

  const topicLabel =
    topics.find((t) => t.key === selectedTopic)?.label ?? "News";

  return (
    <div className="app">
      <header className="app-header">
        <h1>{topicLabel}</h1>
        <p className="app-subtitle">Top stories from around the web</p>
        <div className="app-controls">
          {topics.length > 0 && (
            <TopicSelector
              topics={topics}
              selected={selectedTopic}
              onChange={handleTopicChange}
            />
          )}
          <SearchBox
            onSearch={handleSearch}
            onClear={() => load()}
            placeholder={`Search ${topicLabel.toLowerCase()}…`}
          />
        </div>
      </header>

      <main>
        {loading && <SkeletonGrid />}
        {error && (
          <ErrorBanner
            message={error}
            onRetry={
              isSearchResult
                ? () => handleSearch(searchQuery)
                : () => load()
            }
          />
        )}
        {!loading && !error && (
          <NewsGrid items={items} isSearchResult={isSearchResult} />
        )}
      </main>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Loading skeleton                                                    */
/* ------------------------------------------------------------------ */

function SkeletonGrid() {
  return (
    <div className="news-grid" aria-busy="true" aria-label="Loading news">
      {Array.from({ length: 6 }).map((_, i) => (
        <div className="tile tile--skeleton" key={i}>
          <div className="skeleton-line skeleton-line--title" />
          <div className="skeleton-line" />
          <div className="skeleton-line" />
          <div className="skeleton-line skeleton-line--short" />
        </div>
      ))}
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Error banner                                                        */
/* ------------------------------------------------------------------ */

interface ErrorBannerProps {
  message: string;
  onRetry: () => void;
}

function ErrorBanner({ message, onRetry }: ErrorBannerProps) {
  return (
    <div className="error-banner" role="alert">
      <p>Something went wrong: {message}</p>
      <button onClick={onRetry} className="retry-btn">
        Retry
      </button>
    </div>
  );
}

export default App;
