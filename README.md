# News Sentiment Monolith

A full-stack news sentiment analysis application built with FastAPI, React, PostgreSQL, and Redis.

## Architecture

```
news-sentiment-monolith/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py             # FastAPI entry point with APScheduler
│   │   ├── config.py           # Pydantic settings
│   │   ├── database.py         # Async SQLAlchemy setup
│   │   ├── models.py           # SQLAlchemy 2.0 models
│   │   ├── schemas.py          # Pydantic schemas
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py         # JWT authentication
│   │   │   └── analytics.py    # Analytics endpoints
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── scraper.py      # RSS/HTML scraper
│   │       └── sentiment.py    # Sentiment analysis (dostoevsky + VADER)
│   ├── alembic/                # Database migrations
│   ├── alembic.ini
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/         # React components
│   │   ├── hooks/              # Custom hooks
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   ├── tailwind.config.js
│   └── Dockerfile
├── .env
├── .env.example
└── docker-compose.yml
```

## Quick Start

### Using Docker Compose (Recommended)

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

Services will be available at:
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

### Manual Setup

#### Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp ../.env.example .env
# Edit .env with your settings

# Run migrations
alembic upgrade head

# Start server
uvicorn app.main:app --reload
```

#### Frontend

```bash
cd frontend

# Install dependencies
npm install  # or pnpm install

# Start dev server
npm run dev
```

## Features

- **Authentication**: JWT-based auth with registration and login
- **News Scraping**: Automatic RSS/HTML scraping with configurable intervals
- **Sentiment Analysis**: Dual-model analysis (dostoevsky for Russian, VADER for English)
- **Analytics Dashboard**: Real-time charts with Recharts
- **Article Browser**: Filterable, paginated article list
- **Scheduled Jobs**: APScheduler for periodic scraping

## API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login (returns JWT)
- `GET /api/auth/me` - Get current user
- `PATCH /api/auth/me` - Update profile

### Analytics
- `GET /api/analytics/stats` - Overall sentiment statistics
- `GET /api/analytics/trend` - Sentiment trend over time
- `GET /api/analytics/by-source` - Sentiment grouped by source
- `GET /api/analytics/articles` - Paginated article list
- `GET /api/analytics/articles/{id}` - Single article
- `GET /api/analytics/sources` - List news sources

### Scraper
- `GET /api/scraper/status` - Scraper status
- `POST /api/scraper/run` - Trigger manual scrape

## Environment Variables

See `.env.example` for all available options.

## License

MIT