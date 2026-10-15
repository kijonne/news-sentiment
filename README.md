# News Sentiment Analysis Platform

![News Sentiment Analysis](https://via.placeholder.com/800x200?text=News+Sentiment+Analysis+Platform)

## Badges

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Backend: FastAPI](https://img.shields.io/badge/backend-FastAPI-009688)](https://fastapi.tiangolo.com/)
[![Frontend: React](https://img.shields.io/badge/frontend-React-61DAFB)](https://reactjs.org/)
[![Database: PostgreSQL](https://img.shields.io/badge/database-PostgreSQL-4169E1)](https://www.postgresql.org/)
[![Cache: Redis](https://img.shields.io/badge/cache-Redis-DC382D)](https://redis.io/)

## One-liner
A full-stack web application that scrapes news from multiple sources, performs sentiment analysis using NLP models, and provides real-time analytics dashboards for media monitoring and public opinion tracking.

## Table of Contents
- [Features](#features)
- [Getting Started](#getting-started)
- [Usage](#usage)
- [Tech Stack](#tech-stack)
- [Architecture](#architecture)
- [Testing](#testing)
- [Contributing](#contributing)
- [License](#license)

## Features

- **Multi-source News Aggregation**: Scrapes news from RSS feeds and websites (RBC, Kommersant, RIA, Lenta, etc.)
- **Dual-language Sentiment Analysis**: Uses Russian-specific models (dostoevsky) and English models (VADER/Transformers)
- **Real-time Analytics Dashboard**: Interactive charts showing sentiment trends, source distribution, and keyword analysis
- **User Authentication**: Secure JWT-based auth with role-based access (user, analyst, admin)
- **Telegram Alerts**: Configurable bot for notifications on significant sentiment shifts
- **Scheduled Processing**: Automated scraping and analysis via APScheduler (15/10 minute intervals)
- **Responsive UI**: Built with React, Tailwind CSS, and Recharts for seamless experience across devices
- **RESTful API**: Well-documented FastAPI endpoints with Swagger UI
- **Dockerized Deployment**: Easy setup with docker-compose for development and production

## Getting Started

### Prerequisites
- Docker and Docker Compose (for containerized deployment)
- OR
- Python 3.11+ and Node.js 18+ (for manual setup)
- Git

### Installation

#### Option 1: Docker Compose (Recommended)
```bash
# Clone the repository
git clone https://github.com/your-username/news-sentiment.git
cd news-sentiment

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f
```

Services will be available at:
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/docs

#### Option 2: Manual Setup

##### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate  # Windows

pip install -r requirements.txt
cp ../.env.example .env
# Edit .env with your settings (database credentials, secret keys, etc.)

# Run database migrations
alembic upgrade head

# Start the server
uvicorn app.main:app --reload
```

##### Frontend
```bash
cd frontend
npm install  # or pnpm install
npm run dev  # Starts Vite dev server on http://localhost:5173
```

## Usage

### API Examples
```bash
# Get current sentiment statistics
curl -X GET "http://localhost:8000/api/analytics/stats"

# Get sentiment trend over last 7 days
curl -X GET "http://localhost:8000/api/analytics/trend?days=7"

# Get articles with pagination
curl -X GET "http://localhost:8000/api/analytics/articles?page=1&page_size=25"

# Trigger manual scraping
curl -X POST "http://localhost:8000/api/scraper/run"
```

### Web Interface
1. Register a new account at `/register`
2. Login at `/login`
3. Navigate through:
   - **Home**: News feed with sentiment coloring
   - **Analytics**: Charts and trends
   - **Sources**: Manage news sources (admin/analyst)
   - **Settings**: User preferences and Telegram notifications

## Tech Stack

### Frontend
- **React 18** - UI library
- **Vite** - Build tool and dev server
- **Tailwind CSS** - Utility-first CSS framework
- **React Router** - Client-side routing
- **Axios** - HTTP client
- **Recharts** - Charting library
- **Lucide React** - Icon set
- **date-fns** - Date manipulation
- **ESLint** - Code linting

### Backend
- **FastAPI** - Web framework for APIs
- **Uvicorn** - ASGI server
- **SQLAlchemy** - ORM with async support
- **PostgreSQL** - Primary database
- **Redis** - Caching and task queuing
- **APScheduler** - Background job scheduling
- **Pydantic** - Data validation and settings
- **Python-JOSE** - JWT handling
- **Bcrypt & Passlib** - Password hashing
- **Feedparser & BeautifulSoup4** - RSS/HTML parsing
- **LangDetect** - Language detection
- **Transformers & Sacremoses** - NLP models for sentiment analysis
- **Email-validator** - Email validation

### DevOps
- **Docker** - Containerization
- **Docker Compose** - Multi-container orchestration
- **Alembic** - Database migrations
- **Git** - Version control

## Architecture

```mermaid
graph TD
    A[User Browser] -->|HTTPS/WSS| B(Frontend: React/Vite)
    B -->|REST API| C[Backend: FastAPI]
    C -->|SQL| D[(PostgreSQL)]
    C -->|Pub/Sub| E[(Redis)]
    C -->|HTTP| F[News Sources: RSS/Web]
    C -->|Telegram API| G[Telegram Bot]
    C -->|APScheduler| H[Background Jobs: Scraping/Analysis]
    H --> F
    style A fill:#f9f,stroke:#333
    style B fill:#bbf,stroke:#333
    style C fill:#bfb,stroke:#333
    style D fill:#fbb,stroke:#333
    style E fill:#ffb,stroke:#333
    style F fill:#9f9,stroke:#333
    style G fill:#f99,stroke:#333
    style H fill:#99f,stroke:#333
```

## Testing

### Backend Tests
```bash
cd backend
pytest
```

### Frontend Tests
```bash
cd frontend
npm test
```

## Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

Please read [CONTRIBUTING.md](CONTRIBUTING.md) for details on our code of conduct and the process for submitting pull requests.

## Authors

- **Lina** - [GitHub Profile](https://github.com/your-username)

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- [FastAPI](https://fastapi.tiangolo.com/) for the amazing backend framework
- [React](https://reactjs.org/) and the open-source frontend ecosystem
- [dostoevsky](https://github.com/nltk/dostoevsky) and [VADER](https://github.com/cjhutto/vaderSentiment) for sentiment analysis
- All contributors and maintainers of the libraries used in this project