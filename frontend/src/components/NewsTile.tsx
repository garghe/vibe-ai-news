import type { NewsItem } from "../types";

interface NewsTileProps {
  item: NewsItem;
  variant?: "default" | "search";
}

/** Single news tile – click to open article in a new tab. */
function NewsTile({ item, variant = "default" }: NewsTileProps) {
  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      window.open(item.url, "_blank", "noopener,noreferrer");
    }
  };

  return (
    <a
      className={`tile${variant === "search" ? " tile--search" : ""}`}
      href={item.url}
      target="_blank"
      rel="noopener noreferrer"
      role="link"
      tabIndex={0}
      aria-label={`Read article: ${item.title}`}
      onKeyDown={handleKeyDown}
    >
      <h2 className="tile__title">{item.title}</h2>
      <p className="tile__summary">{item.summary}</p>
      <div className="tile__meta">
        <span className="tile__source">{item.source}</span>
        <time className="tile__time" dateTime={item.published_at}>
          {relativeTime(item.published_at)}
        </time>
      </div>
    </a>
  );
}

/* ------------------------------------------------------------------ */
/* Relative time helper                                                */
/* ------------------------------------------------------------------ */

const MINUTE = 60;
const HOUR = 3600;
const DAY = 86400;

function relativeTime(iso: string): string {
  const diff = (Date.now() - new Date(iso).getTime()) / 1000;
  if (diff < 0) return "just now";

  const rtf = new Intl.RelativeTimeFormat("en", { numeric: "auto" });

  if (diff < MINUTE) return "just now";
  if (diff < HOUR) return rtf.format(-Math.round(diff / MINUTE), "minute");
  if (diff < DAY) return rtf.format(-Math.round(diff / HOUR), "hour");
  return rtf.format(-Math.round(diff / DAY), "day");
}

export default NewsTile;
