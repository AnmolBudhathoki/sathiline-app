# SathiLine — Full-Stack Dating Application

SathiLine is a mobile-first Nepali & diaspora dating platform built with:
- **Frontend:** Vanilla HTML5, CSS3, ES6+ JavaScript (Fetch API + WebSockets)
- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.x, Pydantic v2, Alembic
- **Database:** PostgreSQL 16 (with SQLite fallback option for quick local testing)
- **Auth & Security:** Bcrypt/PBKDF2 password hashing via Passlib/Argon2, JWT access & refresh tokens, server-side Google ID token verification, rate limiting, HTML escaping (XSS protection), MIME/size-checked uploads
- **Deployment:** Docker & Docker Compose

## Project Structure

```text
sathiline-app/
├── frontend/
│   ├── index.html
│   ├── login.html
│   ├── styles.css
│   ├── app.js
│   ├── js/
│   │   ├── utils.js          # XSS-safe escaping, formatting, toast
│   │   ├── api.js            # Fetch wrapper, JWT auth header, refresh
│   │   ├── auth.js           # Auth guard, logout, session helpers
│   │   ├── discovery.js      # Near Me / Abroad, filters, like/pass/wave
│   │   ├── matching.js       # Pending likes, mutual matches, accept/reject
│   │   ├── messaging.js      # REST history + WebSocket real-time chat
│   │   ├── profile.js        # Profile CRUD, photos, crop, privacy, plans
│   │   └── notifications.js  # In-app notification sync
│   └── assets/               # Place e sewa.webp and khalti.webp here
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/             # config, security, rate_limit, ws_manager
│   │   ├── database/         # session, base
│   │   ├── models/           # SQLAlchemy ORM models
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   ├── routers/          # REST & WebSocket routers
│   │   ├── services/         # geo, matching, uploads, billing
│   │   └── utils/            # validators
│   ├── migrations/           # Alembic migrations
│   ├── tests/                # Pytest test suite
│   ├── alembic.ini
│   └── requirements.txt
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## Quick Start with Docker Compose (Recommended)

1. Copy `.env.example` to `.env` and update `SECRET_KEY` and `POSTGRES_PASSWORD`.
2. Place your local `e sewa.webp` and `khalti.webp` files inside `frontend/assets/`.
3. Start all services:
   ```powershell
   docker compose up --build
   ```
4. Run database migrations:
   ```powershell
   docker compose exec backend alembic upgrade head
   ```
5. Open in your browser:
   - Frontend Login: `http://localhost:3000/login.html`
   - Frontend App: `http://localhost:3000/index.html`
   - FastAPI Docs (Swagger): `http://localhost:8000/docs`

## Local Development (Without Docker)

### Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy ..\.env.example .env
# Edit .env to point DATABASE_URL to your PostgreSQL (or sqlite:///./sathiline_dev.db)
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend
Open a second PowerShell terminal:
```powershell
cd frontend
npx serve . -l 3000
```
Then visit `http://localhost:3000/login.html`.

## Running Tests
```powershell
cd backend
pytest -v
```

## API Overview
- **Auth:** `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/google`, `POST /api/auth/refresh`, `GET /api/auth/me`, `DELETE /api/auth/account`
- **Profiles & Photos:** `GET/PUT /api/profiles/me`, `GET/PUT /api/preferences/me`, `POST /api/photos/upload`, `PATCH /api/photos/{id}/crop`, `DELETE /api/photos/{id}`, `POST /api/profiles/me/verify`
- **Discovery & Matching:** `GET /api/discovery`, `POST /api/likes`, `GET /api/likes/incoming`, `GET /api/likes/sent`, `POST /api/likes/{like_id}/respond`, `GET /api/matches`
- **Messaging (REST + WS):** `GET /api/matches/{match_id}/messages`, `POST /api/matches/{match_id}/messages`, `POST /api/matches/{match_id}/reveal`, `WS /ws/chat/{match_id}?token=<jwt>`
- **Notifications:** `GET /api/notifications`, `POST /api/notifications/{id}/read`, `POST /api/notifications/read-all`
- **Subscriptions:** `GET /api/subscriptions/plans`, `POST /api/subscriptions/apply-promo`, `POST /api/subscriptions/checkout` (multipart receipt upload), `GET /api/subscriptions/me`
- **Moderation & Admin:** `POST /api/reports`, `POST /api/blocks`, `GET /api/blocks`, `DELETE /api/blocks/{blocked_id}`, `GET /api/admin/reports`, `GET /api/admin/subscriptions/pending`, `POST /api/admin/subscriptions/{id}/review`

## Default Promo Codes
- `SATHI50` — Rs. 50 off first month
- `GOLD10` — Rs. 20 off + 3 bonus Speed Room passes
- `FREEWEEK` — Rs. 199 off first month (100% discount)

*Note: All merchant account details in `backend/app/services/billing.py` are placeholders—update them before production launch.*
