# GroupBite AI

**Eat Together. Pay Separately. Order Smarter.**

GroupBite AI is a full-stack, AI-powered collaborative group food ordering platform built for college students, hostel wings, roommates, and student communities.

> **Disclaimer:** GroupBite AI is an independent prototype. All restaurant listings (`(Sample)`), food prices, delivery tracking steps, and payment sandbox flows are simulated for demonstration purposes and do not represent live Swiggy listings or real transactions.

---

## Architecture & Tech Stack

- **Frontend:** Next.js 14 (App Router), React 18, TypeScript, Tailwind CSS, Lucide Icons, Recharts, React Hook Form + Zod
- **Backend:** Python 3.11+ (tested on 3.13), FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, PyJWT, bcrypt, WebSockets
- **Database:** PostgreSQL (via Docker / `DATABASE_URL`) with SQLite WAL fallback out of the box (`sqlite:///./groupbite.db`)
- **AI & Optimization:** Python constrained combinatorial budget optimizer using exact `Decimal` / paise arithmetic + **BiteBot AI** (OpenAI API when `OPENAI_API_KEY` is configured, deterministic Python NLP fallback when unset)
- **Payments & Invites:** Simulated Sandbox / Demo COD + Razorpay Test Mode HMAC verification, QR code generator (`qrcode`)
- **Testing:** Pytest (backend integration & WebSocket tests) + Playwright (multi-session real-time E2E tests)

---

## Project Structure

```text
GroupBite-AI/
├── frontend/                  # Next.js App Router frontend
│   ├── app/                   # Pages: /, /login, /register, /dashboard, /restaurants, /groups, /group/[id], /cart, /ai-assistant, /checkout, /orders, /profile, /admin
│   ├── components/            # Reusable UI primitives, AppShell, ProtectedRoute
│   ├── hooks/                 # useAuth, useToast, useGroupWebSocket
│   ├── lib/                   # Formatting & utility helpers
│   ├── services/              # Typed API client with JWT refresh
│   ├── types/                 # TypeScript domain interfaces
│   └── tests/                 # Playwright E2E specs
├── backend/                   # FastAPI backend & AI engine
│   ├── app/
│   │   ├── main.py            # FastAPI entrypoint + CORS + lifespan seeding
│   │   ├── core/              # Config, JWT/bcrypt security, rate limiting, logging
│   │   ├── database/          # Engine, SessionLocal, Base, idempotent seed.py
│   │   ├── models/            # 19 relational SQLAlchemy tables
│   │   ├── schemas/           # Pydantic request/response contracts
│   │   ├── api/               # REST routers (auth, users, dashboard, restaurants, groups, cart, ai, checkout, payments, notifications, admin)
│   │   ├── services/          # Group auth, cart snapshot, bill splitter, payment service
│   │   ├── ai/                # Python budget optimizer & BiteBot AI
│   │   ├── websocket/         # Authenticated group WebSocket manager & route
│   │   └── utils/             # Exact Decimal money & QR helpers
│   ├── alembic/               # Alembic migrations
│   ├── tests/                 # Pytest integration suite
│   └── requirements.txt
├── docker-compose.yml         # PostgreSQL + Redis + Backend + Frontend
├── .env.example
└── README.md
```

---

## Local Setup & Startup

### 1. Environment Variables

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

By default, the backend uses local SQLite (`sqlite:///./groupbite.db`) and runs BiteBot in deterministic Python fallback mode without requiring external API keys.

### 2. Backend Setup (Python 3.11+)

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.database.seed
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Frontend Setup (Node.js 20+)

```powershell
cd frontend
npm install
npm run dev
```

Visit:
- **Web App:** http://localhost:3000
- **Interactive API Docs (Swagger):** http://localhost:8000/docs
- **Health Check:** http://localhost:8000/health

### 4. Docker Compose (Optional Full Stack with PostgreSQL & Redis)

```bash
docker compose up --build
```

---

## Demo Login Credentials (Local Development Only)

| Role | Name | Email | Password |
| :--- | :--- | :--- | :--- |
| **Platform Admin** | Platform Admin | `admin@groupbite.in` | `Admin@123` |
| **Group Admin** | Arjun Mehta | `arjun@groupbite.in` | `Student@123` |
| **Student (Veg, Peanut Allergy)** | Priya Sharma | `priya@groupbite.in` | `Student@123` |
| **Student (Non-Veg)** | Rahul Verma | `rahul@groupbite.in` | `Student@123` |
| **Student (Veg, Nut Allergy)** | Sneha Iyer | `sneha@groupbite.in` | `Student@123` |
| **Student (Non-Veg)** | Vikram Nair | `vikram@groupbite.in` | `Student@123` |
| **Student (Vegan, Dairy Allergy)** | Ananya Das | `ananya@groupbite.in` | `Student@123` |

Seeded active demo group invitation code: **`CAMPUS24`**

---

## Running Automated Tests

### Backend Tests (Pytest)

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

### Frontend Build & Type Check

```powershell
cd frontend
npm run build
```

### End-to-End Multi-Session Tests (Playwright)

Ensure backend (`:8000`) and frontend (`:3000`) are running, then run:

```powershell
cd frontend
npx playwright install chromium
npm run test:e2e
```

---

## Core API Endpoints

- **Auth:** `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/refresh`, `GET /api/auth/me`, `POST /api/auth/forgot-password`, `POST /api/auth/reset-password`, `POST /api/auth/change-password`
- **Dashboard & Users:** `GET /api/dashboard`, `GET/PUT /api/users/profile`, `GET/PUT /api/users/preferences`, `GET/POST/DELETE /api/users/addresses`
- **Restaurants:** `GET /api/restaurants`, `GET /api/restaurants/{id}`, `GET /api/restaurants/{id}/menu`
- **Groups:** `POST /api/groups`, `GET /api/groups`, `GET /api/groups/{id}`, `POST /api/groups/join`, `POST /api/groups/{id}/invite`, `POST /api/groups/{id}/leave`, `PATCH /api/groups/{id}`, `DELETE /api/groups/{id}/members/{user_id}`, `POST /api/groups/{id}/cancel`
- **Cart & WebSocket:** `GET /api/groups/{id}/cart`, `POST /api/groups/{id}/cart/items`, `PUT /api/cart/items/{item_id}`, `DELETE /api/cart/items/{item_id}`, `WS /ws/groups/{id}?token=...`
- **AI Engine:** `POST /api/ai/optimize-budget`, `POST /api/ai/recommendations`, `GET /api/ai/recommendations/{id}`, `POST /api/ai/recommendations/{id}/action`, `POST /api/ai/chat`
- **Checkout, Orders & Payments:** `GET /api/groups/{id}/bill-preview`, `POST /api/groups/{id}/checkout`, `GET /api/orders`, `GET /api/orders/{id}`, `GET /api/orders/{id}/bill`, `POST /api/orders/{id}/advance-status`, `POST /api/payments/create`, `POST /api/payments/verify`, `GET /api/payments/{id}`
- **Admin:** `GET /api/admin/overview`, `GET /api/admin/users`, `PATCH /api/admin/users/{id}`, `POST /api/admin/restaurants`, `POST /api/admin/menu-items`

---

## Troubleshooting

1. **Windows App Control blocks `.venv\Scripts\alembic.exe` or `pytest.exe`:** Run via `.\.venv\Scripts\python.exe -m alembic` or `.\.venv\Scripts\python.exe -m pytest`.
2. **WebSocket shows "Reconnecting...":** Verify backend is running on `NEXT_PUBLIC_WS_URL` (`ws://localhost:8000`) and your JWT session is valid.
3. **Database reset:** Delete `backend/groupbite.db*` and re-run `alembic upgrade head` and `python -m app.database.seed`.
