import type { NewsItem, Topic } from "./types";

const BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:5000";

/** Fetches the list of available topics. */
export async function fetchTopics(): Promise<Topic[]> {
  const res = await fetch(`${BASE_URL}/api/topics`);
  if (!res.ok) {
    throw new Error(`API error: ${res.status} ${res.statusText}`);
  }
  return res.json() as Promise<Topic[]>;
}

/** Fetches news for the given topic. */
export async function fetchNews(topic = "ai"): Promise<NewsItem[]> {
  const res = await fetch(
    `${BASE_URL}/api/news?topic=${encodeURIComponent(topic)}`,
  );
  if (!res.ok) {
    throw new Error(`API error: ${res.status} ${res.statusText}`);
  }
  return res.json() as Promise<NewsItem[]>;
}

/** Searches news for a given topic matching *query*. */
export async function searchNews(
  query: string,
  topic = "ai",
): Promise<NewsItem[]> {
  const res = await fetch(
    `${BASE_URL}/api/news/search?q=${encodeURIComponent(query)}&topic=${encodeURIComponent(topic)}`,
  );
  if (!res.ok) {
    throw new Error(`API error: ${res.status} ${res.statusText}`);
  }
  return res.json() as Promise<NewsItem[]>;
}
