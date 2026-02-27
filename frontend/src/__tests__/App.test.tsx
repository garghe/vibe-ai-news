import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import App from "../App";
import * as api from "../api";
import type { NewsItem, Topic } from "../types";

/* ------------------------------------------------------------------ */
/* Mock data                                                           */
/* ------------------------------------------------------------------ */

const MOCK_TOPICS: Topic[] = [
  { key: "ai", label: "AI News", default_limit: 10 },
  { key: "london", label: "London News", default_limit: 10 },
  { key: "hackernews", label: "Hacker News", default_limit: 15 },
];

const MOCK_ITEMS: NewsItem[] = Array.from({ length: 5 }).map((_, i) => ({
  title: `AI Headline ${i + 1}`,
  summary: `Summary for article ${i + 1}.`,
  url: `https://example.com/article-${i + 1}`,
  source: "TestSource",
  published_at: new Date(Date.now() - i * 3600_000).toISOString(),
}));

const MOCK_LONDON_ITEMS: NewsItem[] = [
  {
    title: "London Bridge update",
    summary: "Major roadworks planned.",
    url: "https://london.example.com/1",
    source: "Evening Standard",
    published_at: new Date().toISOString(),
  },
];

/* ------------------------------------------------------------------ */
/* Tests                                                               */
/* ------------------------------------------------------------------ */

describe("App", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(api, "fetchTopics").mockResolvedValue(MOCK_TOPICS);
  });

  it("renders tiles from mock API data", async () => {
    vi.spyOn(api, "fetchNews").mockResolvedValue(MOCK_ITEMS);

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("AI Headline 1")).toBeInTheDocument();
    });

    // All tiles rendered
    for (const item of MOCK_ITEMS) {
      expect(screen.getByText(item.title)).toBeInTheDocument();
    }
  });

  it("shows loading skeletons initially", () => {
    vi.spyOn(api, "fetchNews").mockReturnValue(new Promise(() => {})); // never resolves

    render(<App />);

    expect(screen.getByLabelText("Loading news")).toBeInTheDocument();
  });

  it("shows error banner and retry button on failure", async () => {
    vi.spyOn(api, "fetchNews").mockRejectedValue(new Error("Network error"));

    render(<App />);

    await waitFor(() => {
      expect(screen.getByRole("alert")).toBeInTheDocument();
    });

    expect(screen.getByText(/Network error/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /retry/i })).toBeInTheDocument();
  });

  it("retries on clicking Retry button", async () => {
    const fetchSpy = vi
      .spyOn(api, "fetchNews")
      .mockRejectedValueOnce(new Error("fail"))
      .mockResolvedValueOnce(MOCK_ITEMS);

    render(<App />);

    await waitFor(() => {
      expect(screen.getByRole("alert")).toBeInTheDocument();
    });

    await userEvent.click(screen.getByRole("button", { name: /retry/i }));

    await waitFor(() => {
      expect(screen.getByText("AI Headline 1")).toBeInTheDocument();
    });

    expect(fetchSpy).toHaveBeenCalledTimes(2);
  });

  it("tiles link to articles with target=_blank", async () => {
    vi.spyOn(api, "fetchNews").mockResolvedValue(MOCK_ITEMS);

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("AI Headline 1")).toBeInTheDocument();
    });

    const tile = screen.getByLabelText("Read article: AI Headline 1");
    expect(tile).toHaveAttribute("href", "https://example.com/article-1");
    expect(tile).toHaveAttribute("target", "_blank");
    expect(tile).toHaveAttribute("rel", "noopener noreferrer");
  });

  it("tiles are keyboard navigable", async () => {
    vi.spyOn(api, "fetchNews").mockResolvedValue(MOCK_ITEMS);

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("AI Headline 1")).toBeInTheDocument();
    });

    const tile = screen.getByLabelText("Read article: AI Headline 1");
    expect(tile).toHaveAttribute("tabIndex", "0");
    expect(tile).toHaveAttribute("role", "link");
  });

  it("shows search results with green tiles on search", async () => {
    vi.spyOn(api, "fetchNews").mockResolvedValue(MOCK_ITEMS);
    vi.spyOn(api, "searchNews").mockResolvedValue([MOCK_ITEMS[0]]);

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("AI Headline 1")).toBeInTheDocument();
    });

    const input = screen.getByLabelText("Search news");
    await userEvent.type(input, "Headline 1");
    await userEvent.click(screen.getByRole("button", { name: /^search$/i }));

    await waitFor(() => {
      const tile = screen.getByLabelText("Read article: AI Headline 1");
      expect(tile).toHaveClass("tile--search");
    });
  });

  it("clears search and returns to default view", async () => {
    vi.spyOn(api, "fetchNews").mockResolvedValue(MOCK_ITEMS);
    vi.spyOn(api, "searchNews").mockResolvedValue([MOCK_ITEMS[0]]);

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("AI Headline 1")).toBeInTheDocument();
    });

    const input = screen.getByLabelText("Search news");
    await userEvent.type(input, "Headline");
    await userEvent.click(screen.getByRole("button", { name: /^search$/i }));

    await waitFor(() => {
      expect(screen.getByLabelText("Read article: AI Headline 1")).toHaveClass(
        "tile--search",
      );
    });

    await userEvent.click(screen.getByRole("button", { name: /clear search/i }));

    await waitFor(() => {
      const tile = screen.getByLabelText("Read article: AI Headline 1");
      expect(tile).not.toHaveClass("tile--search");
    });
  });

  it("shows empty state message for no search results", async () => {
    vi.spyOn(api, "fetchNews").mockResolvedValue(MOCK_ITEMS);
    vi.spyOn(api, "searchNews").mockResolvedValue([]);

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("AI Headline 1")).toBeInTheDocument();
    });

    const input = screen.getByLabelText("Search news");
    await userEvent.type(input, "zzz");
    await userEvent.click(screen.getByRole("button", { name: /^search$/i }));

    await waitFor(() => {
      expect(
        screen.getByText(/no articles matched your search/i),
      ).toBeInTheDocument();
    });
  });

  it("renders topic selector and switches topics", async () => {
    const fetchNewsSpy = vi
      .spyOn(api, "fetchNews")
      .mockResolvedValueOnce(MOCK_ITEMS)
      .mockResolvedValueOnce(MOCK_LONDON_ITEMS);

    render(<App />);

    // Wait for initial load
    await waitFor(() => {
      expect(screen.getByText("AI Headline 1")).toBeInTheDocument();
    });

    // Topic selector should be visible
    const selector = screen.getByLabelText("Select news topic");
    expect(selector).toBeInTheDocument();

    // Switch to London
    await userEvent.selectOptions(selector, "london");

    await waitFor(() => {
      expect(screen.getByText("London Bridge update")).toBeInTheDocument();
    });

    // fetchNews should have been called with 'london'
    expect(fetchNewsSpy).toHaveBeenCalledWith("london");
  });

  it("displays topic label as heading", async () => {
    vi.spyOn(api, "fetchNews").mockResolvedValue(MOCK_ITEMS);

    render(<App />);

    // Wait for topics to load and the heading to update
    await waitFor(() => {
      expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("AI News");
    });
  });
});
