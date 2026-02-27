# AI News

A small demo app that aggregates the **top 10 AI news** from RSS feeds and displays them in a clean, tile-based UI.

| Layer    | Stack                              |
| -------- | ---------------------------------- |
| Backend  | Python 3.11 · Flask · feedparser   |
| Frontend | React 18 · Vite · TypeScript       |

---

## Quick Start (local, no Docker)

### 1. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # edit values if needed
python app.py                    # → http://localhost:5000
```

### 2. Frontend

```bash
cd frontend
npm install
cp .env.example .env             # set VITE_API_BASE_URL=http://localhost:5000
npm run dev                      # → http://localhost:5173
```

Open **http://localhost:5173** in your browser.

---

## Quick Start (Docker)

```bash
docker-compose up --build
```

- Backend → **http://localhost:5000**
- Frontend → **http://localhost:8080**

---

## Environment Variables

### Backend (`backend/.env`)

| Variable             | Default                                      | Description                            |
| -------------------- | -------------------------------------------- | -------------------------------------- |
| `PORT`               | `5000`                                       | Port the Flask server listens on       |
| `ALLOWED_ORIGINS`    | `*`                                          | Comma-separated CORS origins           |
| `CACHE_TTL_SECONDS`  | `300`                                        | In-memory cache duration (seconds)     |
| `NEWS_API_KEY`       | *(empty)*                                    | Optional NewsAPI.org key               |

### Frontend (`frontend/.env`)

| Variable              | Default                    | Description              |
| --------------------- | -------------------------- | ------------------------ |
| `VITE_API_BASE_URL`   | `http://localhost:5000`    | Backend API base URL     |

---

## Commands (Make)

```bash
make help              # list all targets
make install           # install both backend & frontend deps
make test              # run all tests
make lint              # lint everything
make format            # auto-format everything
make docker            # build & run with Docker Compose
```

### Backend only

```bash
make install-backend
make run-backend
make test-backend
make lint-backend
make format-backend
```

### Frontend only

```bash
make install-frontend
make run-frontend
make test-frontend
make lint-frontend
make format-frontend
```

---

## API

### `GET /api/news`

Returns up to 10 AI news articles sorted by recency.

**Response** (`200 OK`):

```json
[
  {
    "title": "GPT-5 Released",
    "summary": "OpenAI announces GPT-5 with improved reasoning…",
    "url": "https://example.com/article",
    "source": "The Verge - AI",
    "published_at": "2026-02-25T12:34:56+00:00"
  }
]
```

### `GET /health`

Returns `{"status": "ok"}`.

---

## Testing

```bash
# Backend
cd backend && python -m pytest tests/ -v

# Frontend
cd frontend && npm test
```

---

## Project Structure

```
ai-news/
├─ backend/
│  ├─ app.py                  # Flask app with /api/news endpoint
│  ├─ news_service/
│  │  ├─ __init__.py
│  │  ├─ aggregator.py        # RSS fetching, caching, dedup
│  │  ├─ rss_sources.py       # Feed URL definitions
│  │  └─ models.py            # NewsItem dataclass
│  ├─ tests/
│  │  ├─ conftest.py
│  │  ├─ test_api.py
│  │  └─ test_aggregator.py
│  ├─ requirements.txt
│  ├─ pyproject.toml
│  ├─ .flake8
│  ├─ .pylintrc
│  └─ .env.example
├─ frontend/
│  ├─ index.html
│  ├─ src/
│  │  ├─ main.tsx
│  │  ├─ App.tsx
│  │  ├─ api.ts
│  │  ├─ types.ts
│  │  ├─ index.css
│  │  ├─ components/
│  │  │  ├─ NewsGrid.tsx
│  │  │  └─ NewsTile.tsx
│  │  └─ __tests__/
│  │     └─ App.test.tsx
│  ├─ vite.config.ts
│  ├─ tsconfig.json
│  ├─ .eslintrc.cjs
│  ├─ .prettierrc
│  └─ .env.example
├─ docker-compose.yml
├─ Dockerfile.backend
├─ Dockerfile.frontend
├─ Makefile
└─ README.md
```

---

## Troubleshooting

| Issue                        | Fix                                                                 |
| ---------------------------- | ------------------------------------------------------------------- |
| **CORS errors in browser**   | Ensure `ALLOWED_ORIGINS` includes your frontend URL or is `*`.      |
| **Port already in use**      | Change `PORT` in `.env` or stop the conflicting process.            |
| **No news articles**         | RSS feeds may be temporarily down. Try again in a few minutes.      |
| **NewsAPI not working**      | Set `NEWS_API_KEY` in `backend/.env`. RSS fallback still works.     |
| **Frontend can't reach API** | Verify `VITE_API_BASE_URL` in `frontend/.env` matches the backend. |

---

## License

MIT
