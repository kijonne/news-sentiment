# News Sentiment Analysis Platform

![News Sentiment Analysis](https://via.placeholder.com/800x200?text=News+Sentiment+Analysis+Platform)

## Badges

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Backend: FastAPI](https://img.shields.io/badge/backend-FastAPI-009688)](https://fastapi.tiangolo.com/)
[![Frontend: React](https://img.shields.io/badge/frontend-React-61DAFB)](https://reactjs.org/)
[![Database: PostgreSQL](https://img.shields.io/badge/database-PostgreSQL-4169E1)](https://www.postgresql.org/)

## One-liner
A full-stack web application that scrapes Russian news sources, performs sentiment analysis using NLP models, and provides real-time analytics dashboards for media monitoring and public opinion tracking. Features role-based access control (RBAC) with 5 roles, community content publishing, and CBR currency rates.

---

## Table of Contents
- [Features](#features)
- [Getting Started](#getting-started)
- [Database Schema](#database-schema)
- [RBAC Roles & Permissions](#rbac-roles--permissions)
- [API Endpoints](#api-endpoints)
- [Test Users](#test-users)
- [Tech Stack](#tech-stack)
- [Architecture](#architecture)
- [Contributing](#contributing)
- [License](#license)

---

## Features

- **Russian News Aggregation**: Scrapes news from 12+ Russian sources (RBC, Kommersant, RIA, Lenta, Vedomosti, Interfax, etc.) via RSS and dedicated parsers
- **Sentiment Analysis**: Russian-specific NLP models for sentiment scoring (-1 to +1) with labels (positive/neutral/negative)
- **Real-time Analytics Dashboard**: Interactive charts showing sentiment trends, source distribution, keyword analysis
- **RBAC (Role-Based Access Control)**: 5 roles — unauthorized, authorized, contributor, moderator, admin
- **Community Publishing**: Users with contributor+ roles can create articles, reviews, critiques; moderation workflow
- **Currency Rates**: Official CBR (Central Bank of Russia) rates for RUB, USD, EUR, CNY with history
- **User Authentication**: Secure JWT-based auth with password hashing (bcrypt)
- **Scheduled Processing**: Automated scraping (30 min), parsing (10 min), currency rates (60 min) via APScheduler
- **Modern UI**: React 18, Vite, Tailwind-like CSS variables, Recharts, responsive design
- **RESTful API**: Well-documented FastAPI endpoints with Swagger UI at `/docs`
- **Dockerized Deployment**: Single `docker-compose.yml` for PostgreSQL, Backend, Frontend

---

## Getting Started

### Prerequisites
- Docker and Docker Compose (recommended)
- OR Python 3.11+, Node.js 18+, PostgreSQL 16+ (manual setup)

### Installation (Docker Compose)

```bash
# Clone the repository
git clone https://github.com/kijonne/news-sentiment.git
cd news-sentiment

# Start all services
docker compose up -d

# View logs
docker compose logs -f
```

Services will be available at:
- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **API Documentation (Swagger)**: http://localhost:8000/docs
- **PostgreSQL**: localhost:5432

### Manual Setup

#### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate  # Windows

pip install -r requirements.txt
cp ../.env.example .env
# Edit .env with your settings (DATABASE_URL, SECRET_KEY, etc.)

# Run database migrations
alembic upgrade head

# Start the server
uvicorn app.main:app --reload
```

#### Frontend
```bash
cd frontend
npm install  # or pnpm install
npm run dev  # Starts Vite dev server on http://localhost:5173
```

---

## Database Schema

### Core Tables

| Table | Description |
|-------|-------------|
| `roles` | 5 RBAC roles (unauthorized, authorized, contributor, moderator, admin) |
| `users` | User accounts with `role_id` FK, privacy consents, last_login_at |
| `categories` | 10 news categories (economy, tech-ai, politics, society, sports, culture, science, world, business, auto) |
| `news_sources` | RSS/web sources with language, country, active status |
| `articles` | Scraped news articles with sentiment_score, sentiment_label, category_id, source_id |
| `user_articles` | Community content (replaces old `community_posts`) with status workflow (draft→pending→approved/rejected) |
| `comments` | Comments on user_articles |
| `likes` | Likes on user_articles |
| `complaints` | User complaints on articles/user_articles with moderation resolution |
| `scraping_logs` | Log of each scraper run (articles found/created, errors) |
| `currency_rates` | CBR rates for RUB/USD/EUR/CNY with rate_date, source, history |
| `sentiment_analysis` | Per-article sentiment results with model_name, confidence, is_current |
| `consent_logs` | Privacy policy & terms acceptance audit trail |

### Key Changes from Previous Version
- ❌ Removed: `community_posts`, `market_indicators`, `market_observations`, `sentiment_logs`, `telegram_bot`, `redis`
- ✅ Added: `roles`, `user_articles`, `comments`, `likes`, `complaints`, `scraping_logs`, `currency_rates`, `sentiment_analysis`
- 🔄 Migrated: `community_posts` → `user_articles` (status mapping), `market_indicators` (currency) → `currency_rates` (RUB/USD/EUR/CNY only)

---

## RBAC Roles & Permissions

| Role | Description | Permissions |
|------|-------------|-------------|
| **unauthorized** | Not logged in | Register, login |
| **authorized** | Logged in user | View feed, filter/search, view sentiment stats & currency rates, view analytics, export reports, manage profile |
| **contributor** | Content creator | All authorized + create/edit own articles, reviews, critiques |
| **moderator** | Content reviewer | All authorized + approve/reject contributor content, handle complaints |
| **admin** | Full access | All moderator + manage users/roles, manage news sources, system config |

### Role Hierarchy
```
unauthorized (0) < authorized (1) < contributor (2) < moderator (3) < admin (4)
```

---

## API Endpoints

> **Access:** the application is intended for authenticated users. After logging in,
> all main sections (news feed, analytics, sources, community, profile, settings)
> are available; unauthenticated requests to protected endpoints return `401`.

### Authentication
- `POST /api/auth/register` — Register new user
- `POST /api/auth/login` — Login (returns JWT)
- `GET /api/auth/me` — Current user info
- `POST /api/auth/change-password` — Change password

### Profile
- `GET /api/profile` — Get profile
- `PATCH /api/profile` — Update profile (name, email)
- `POST /api/profile/avatar` — Upload avatar
- `DELETE /api/profile/avatar` — Delete avatar

### Roles
- `GET /api/roles` — List all roles
- `GET /api/roles/{id}` — Get role
- `POST /api/roles` — Create role (admin)
- `DELETE /api/roles/{id}` — Delete role (admin)

### Categories
- `GET /api/categories` — List categories (paginated, searchable)
- `GET /api/categories/{id}` — Get category
- `POST /api/categories` — Create category (admin)
- `PATCH /api/categories/{id}` — Update category (admin)
- `DELETE /api/categories/{id}` — Delete category (admin)

### News Sources
- `GET /api/sources` — List sources with stats
- `POST /api/sources` — Add source (admin)
- `PATCH /api/sources/{id}` — Update source (admin)
- `DELETE /api/sources/{id}` — Delete source (admin)
- `POST /api/sources/{id}/toggle` — Toggle active (admin)

### Articles (Scraped News)
- `GET /api/analytics/articles` — List articles (pagination, filters: source_id, category_id, sentiment_label, search, sort)
- `GET /api/analytics/articles/{id}` — Get article detail
- `GET /api/analytics/stats` — Sentiment statistics
- `GET /api/analytics/trend` — Sentiment trend over time
- `GET /api/analytics/keywords` — Top keywords

### Community (User Articles)
- `GET /api/user-articles` — List published articles (requires authorization)
- `GET /api/user-articles/me/articles` — My articles (author)
- `POST /api/user-articles` — Create article (contributor+)
- `GET /api/user-articles/{id}` — Get article
- `PUT /api/user-articles/{id}` — Update article (author/moderator)
- `DELETE /api/user-articles/{id}` — Delete article (author/admin)

### Comments
- `GET /api/comments/article/{article_id}` — List comments
- `POST /api/comments` — Add comment (authorized+)
- `PATCH /api/comments/{id}` — Update comment (author/moderator)
- `DELETE /api/comments/{id}` — Delete comment (author/moderator)

### Likes
- `POST /api/likes` — Like article (authorized+)
- `DELETE /api/likes/{article_id}` — Unlike
- `GET /api/likes/article/{article_id}/count` — Like count
- `GET /api/likes/article/{article_id}/me` — My like status

### Complaints
- `GET /api/complaints` — List complaints (own for users, all for moderators)
- `POST /api/complaints` — Create complaint (authorized+)
- `PATCH /api/complaints/{id}` — Resolve complaint (moderator+)
- `DELETE /api/complaints/{id}` — Delete (author/admin)

### Scraping Logs
- `GET /api/scraping-logs` — List scraper runs (admin)
- `GET /api/scraping-logs/stats` — Scraper statistics (admin)

### Currency Rates
- `GET /api/currency-rates` — List rates (pagination, filters)
- `GET /api/currency-rates/latest` — Latest rate per currency (RUB, USD, EUR, CNY)
- `GET /api/currency-rates/history/{currency_code}` — History for currency
- `GET /api/currency-rates/available-currencies` — Available currencies

### Sentiment Analysis
- `GET /api/sentiment-analysis` — List analyses
- `GET /api/sentiment-analysis/stats` — Model performance stats

---

## Test Users

After running migrations and seed script, these users are available:

| Role | Email | Password |
|------|-------|----------|
| authorized | user@example.com | user123 |
| moderator | moder@example.com | moder123 |
| contributor | contributor@example.com | contributor123 |
| admin | admin@example.com | admin123 |

All users have `privacy_policy_accepted=true`, `terms_accepted=true` with current versions.

---

## Tech Stack

### Frontend
- **React 18** — UI library
- **Vite** — Build tool & dev server
- **CSS Variables** — Custom design system (dark/light themes)
- **React Router 6** — Client-side routing
- **Axios** — HTTP client with interceptors
- **Recharts** — Charting library
- **Lucide React** — Icon set
- **date-fns** — Date formatting (Russian locale)
- **clsx** — Conditional class names

### Backend
- **FastAPI** — Web framework for APIs
- **Uvicorn** — ASGI server
- **SQLAlchemy 2.0** — Async ORM
- **PostgreSQL 16** — Primary database
- **APScheduler** — Background job scheduling
- **Pydantic v2** — Data validation & settings
- **Python-JOSE** — JWT handling
- **Passlib/bcrypt** — Password hashing
- **Feedparser, BeautifulSoup4, lxml** — RSS/HTML parsing
- **Transformers, dostoevsky** — NLP sentiment models
- **httpx** — Async HTTP client for CBR API
- **Alembic** — Database migrations

### DevOps
- **Docker** — Containerization
- **Docker Compose** — Multi-container orchestration
- **Alembic** — Database migrations
- **Git** — Version control

---

## Architecture

```mermaid
graph TD
    A[User Browser] -->|HTTPS| B(Frontend: React/Vite :5173)
    B -->|REST API| C[Backend: FastAPI :8000]
    C -->|SQL| D[(PostgreSQL 16 :5432)]
    C -->|HTTP| E[News Sources: RSS/Web]
    C -->|HTTP| F[CBR: XML_daily/dynamic]
    C -->|APScheduler| G[Background Jobs]
    G --> E
    G --> F
    style A fill:#f9f,stroke:#333
    style B fill:#bbf,stroke:#333
    style C fill:#bfb,stroke:#333
    style D fill:#fbb,stroke:#333
    style E fill:#9f9,stroke:#333
    style F fill:#f99,stroke:#333
    style G fill:#99f,stroke:#333
```

### Background Jobs
| Job | Interval | Description |
|-----|----------|-------------|
| `scraper_job` | 30 min | Fetches RSS feeds, creates articles |
| `parser_job` | 10 min | Runs dedicated parsers for complex sources |
| `currency_job` | 60 min | Fetches CBR daily rates, stores in currency_rates |

---

## Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## Authors

- **Lina** - [GitHub Profile](https://github.com/kijonne)

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## Acknowledgments

- [FastAPI](https://fastapi.tiangolo.com/) for the amazing backend framework
- [React](https://reactjs.org/) and the open-source frontend ecosystem
- [dostoevsky](https://github.com/nltk/dostoevsky) and Russian NLP libraries for sentiment analysis
- [Central Bank of Russia](https://cbr.ru/) for official currency rates API
- All contributors and maintainers of the libraries used in this project