import type { NewsItem } from "../types";
import NewsTile from "./NewsTile";

interface NewsGridProps {
  items: NewsItem[];
  isSearchResult?: boolean;
}

/** Responsive grid of news tiles. */
function NewsGrid({ items, isSearchResult = false }: NewsGridProps) {
  if (items.length === 0) {
    return (
      <p className="empty-state" role="status">
        {isSearchResult
          ? "No articles matched your search. Try a different query."
          : "No news articles found. Check back later!"}
      </p>
    );
  }

  return (
    <div className="news-grid">
      {items.map((item) => (
        <NewsTile key={item.url} item={item} variant={isSearchResult ? "search" : "default"} />
      ))}
    </div>
  );
}

export default NewsGrid;
