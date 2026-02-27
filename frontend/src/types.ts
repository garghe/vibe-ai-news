/** Canonical shape of a news item returned by the API. */
export interface NewsItem {
  title: string;
  summary: string;
  url: string;
  source: string;
  published_at: string;
}

/** Shape of a topic returned by GET /api/topics. */
export interface Topic {
  key: string;
  label: string;
  default_limit: number;
}
