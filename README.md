# 🔔 Notification Service

> A **multi-channel, priority-based, retry-enabled** notification delivery system — reliably delivering Email, SMS, and Push notifications, complete with user preferences, rate limiting, and full delivery tracking.

## 📖 Table of Contents

1. [Overview](#-overview)
2. [Features](#-features)
3. [Tech Stack & Rationale](#-tech-stack--rationale)
4. [Architecture Flow](#-architecture-flow)
5. [Folder Structure](#-folder-structure)
6. [Database Schema](#-database-schema)
7. [Setup Instructions](#-setup-instructions-local-development)
8. [Running the Services](#-running-the-services)
9. [API Documentation](#-api-documentation)
10. [Retry & Exponential Backoff Logic](#-retry--exponential-backoff-logic)
11. [Rate Limiting](#-rate-limiting)
12. [Idempotency](#-idempotency)
13. [Template Rendering](#-template-rendering)
14. [Testing](#-testing)
15. [Assumptions](#-assumptions)
16. [Design Trade-offs](#-design-trade-offs)
17. [Future Improvements](#-future-improvements)

---

## 🎯 Overview

This project is a **centralized Notification Service** that acts as the communication backbone for a platform. In simple terms — whenever a user needs to be notified about something ("Order Shipped", "OTP", "Payment Failed"), this service handles it **reliably, at scale, and across multiple channels**.

It solves three core problems:

- **Reliability** — If a delivery attempt fails, the system automatically retries it (no data loss).
- **Scale** — A Redis + Queue based architecture allows the system to handle high throughput (1000+ notifications/sec).
- **Visibility** — Every notification's status (pending/delivered/failed) is tracked, making debugging straightforward.

---

## ✨ Features

| Feature | What It Does |
|---|---|
| 📡 **Multi-Channel Delivery** | Send a notification across Email, SMS, and Push — all in a single request |
| ⚙️ **User Preferences** | Users can opt-in/opt-out of individual channels (e.g. disable SMS, keep only Email) |
| 🚦 **Priority Queues** | `critical → high → normal → low` — critical messages are always processed first |
| 📝 **Template Support** | Jinja2-style templates (`Hello {{name}}, order {{order_id}} shipped`) with **strict validation** — rendering fails if a required variable is missing (no silent bugs) |
| 📊 **Delivery Tracking** | Each channel's delivery has its own status: `pending → delivered / failed / partial` |
| 🔁 **Automatic Retries (Exponential Backoff)** | Up to 3 retries on failure, with increasing delay (5s → 10s → 20s) |
| 🔐 **Idempotency** | Sending the same `idempotency_key` twice will never create a duplicate notification |
| 🚫 **Rate Limiting** | Per-user limit — 100 notifications/hour (Redis counter based) |
| 📋 **Structured Logging** | JSON-formatted logs for easy debugging and monitoring |

---

## 🧰 Tech Stack & Rationale

| Tech | Why It Was Chosen |
|---|---|
| **FastAPI** | Fast, async-first, and gives automatic Swagger/OpenAPI docs with almost no extra effort |
| **PostgreSQL** | The data is relational (notifications ↔ deliveries ↔ channels) and needed strong consistency, so a SQL database was the best fit |
| **Redis** | Used for both rate-limit counters and as the queue backend — fast, in-memory, with built-in TTL-based expiry |
| **RQ (Redis Queue)** | A lightweight background job processor — a full Celery setup wasn't needed at this scale, and RQ's scheduler handles delayed retry jobs well |
| **SQLAlchemy** | ORM layer — clean models and queries, integrates smoothly with migrations |
| **Alembic** | Version-controlled DB migrations — makes tracking schema changes easy |
| **Pytest** | Unit + integration + worker tests — the most mature Python testing framework |
| **Jinja2** | Template rendering engine — `StrictUndefined` is used so missing variables aren't silently ignored, but instead cause a failure (protects data integrity) |

---

## 🏗️ Architecture Flow

```
                 ┌──────────────┐
                 │    Client    │
                 └──────┬───────┘
                        │ REST API
                        ▼
              ┌───────────────────┐
              │   FastAPI Server   │  ← Validation, Rate Limiting, Idempotency
              └─────────┬──────────┘
                        │
          ┌─────────────┴──────────────┐
          ▼                            ▼
 ┌─────────────────┐          ┌─────────────────┐
 │   PostgreSQL     │          │  Redis (Queue)   │
 │ (Notifications,  │          │ critical/high/   │
 │  Deliveries,     │          │ normal/low queues│
 │  Preferences,    │          └────────┬─────────┘
 │  Channels,       │                   │
 │  Templates)      │                   ▼
 └─────────────────┘          ┌─────────────────┐
                               │  RQ Worker(s)    │  ← Template render + Send + Retry
                               └────────┬─────────┘
                                        │
                                        ▼
                               ┌─────────────────┐
                               │  Mock Receiver   │  (simulates Email/SMS/Push provider)
                               └─────────────────┘
```

**Step-by-step flow:**

1. The client sends a `POST /notifications` request.
2. The API layer validates it — idempotency check, rate-limit check, channel validity, user preferences.
3. A `Notification` row is created, and one `NotificationDelivery` row is created for each enabled channel (status = `pending`).
4. Each delivery is enqueued onto its priority-specific Redis queue.
5. A background **worker** picks up the job → renders the template (if template-based) → makes an HTTP call to the mock provider.
6. On success → status becomes `delivered`. On failure → the job is re-queued with **exponential backoff** (up to 3 retries).

---

## 📁 Folder Structure

```
src/
├── main.py                     # FastAPI app entrypoint
├── config.py                   # Env-based settings (Pydantic)
├── controllers/                 # Request → Service orchestration
├── services/                    # Core business logic
├── repositories/                 # DB query layer (separation of concerns)
├── schemas/                      # Pydantic request/response models
├── db/
│   ├── models/                   # SQLAlchemy models (Notification, Delivery, Channel, Preference, Template)
│   └── session.py / deps.py       # DB session handling
├── queue/                        # Redis connection + priority queues
├── workers/
│   └── delivery_worker.py         # Actual sending + retry logic
├── middleware/
│   └── logging.py                 # Request logging middleware
└── utils/
    └── logger.py                  # Structured JSON logger

tests/
├── services/                     # Unit tests (business logic, mocked)
├── integration/                   # API-level tests
└── workers/                       # Worker + retry tests

alembic/                          # DB migrations
receiver.py                       # Mock external provider (Email/SMS/Push simulator)
```

This follows a **layered architecture** (`controller → service → repository`), which means:
- Business logic stays decoupled from DB queries
- Testing becomes easier (you can mock the repository layer to test services in isolation)
- The codebase remains readable and maintainable

---

## 🗄️ Database Schema

| Table | Columns | Purpose |
|---|---|---|
| **notifications** | `id, user_id, template_id, message, payload, priority, status, idempotency_key, created_at` | The main notification request record |
| **notification_deliveries** | `id, notification_id, channel_id, status, retry_count, max_retries, next_retry_at, provider_response, created_at, updated_at` | Individual delivery status + retry state per channel |
| **channels** | `id, name, is_active` | Pre-seeded channels: `email`, `sms`, `push` |
| **user_channel_preferences** | `id, user_id, channel_id, is_enabled` | Each user's opt-in/opt-out status per channel |
| **templates** | `id, name, channel_id, content, created_at` | Channel-specific message templates (Jinja2 syntax) |

**Relationship:** A `Notification` can have multiple `NotificationDelivery` rows (one per channel) — enabling **per-channel delivery tracking**, so if Email is delivered but SMS fails, both statuses are known independently.

The overall notification status is computed from its deliveries:
- All `delivered` → `delivered`
- All `failed` → `failed`
- Any `pending` → `pending`
- A mix → `partial`

---

## ⚙️ Setup Instructions (Local Development)

### 1. Clone the repository

```bash
git clone https://github.com/ayushshrivastava/Notification_Service_Assignment.git
cd notification-service
```

### 2. Create a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up environment variables

Create a `.env` file in the project root:

```env
DATABASE_URL=postgresql://user:password@localhost:5432/notifications
REDIS_HOST=localhost
REDIS_PORT=6379
```

> ⚠️ **Note:** Make sure PostgreSQL and Redis are both running locally on the given ports before proceeding.

### 5. Run database migrations

```bash
alembic upgrade head
```

These migrations create: `notifications`, `notification_deliveries`, `channels` (pre-seeded), `user_channel_preferences`, and `templates`.

---

## 🚀 Running the Services

To run this service, **3 separate processes** need to run in parallel (in separate terminal tabs):

### 1️⃣ FastAPI Server

```bash
uvicorn src.main:app --reload --port 8000
```

> Make sure the log folder exists beforehand.

### 2️⃣ Background Worker (with retry scheduler)

```bash
rq worker --with-scheduler critical high normal low
```

> The `--with-scheduler` flag is required because failed deliveries are scheduled for delayed retries.

### 3️⃣ Mock Receiver (simulated Email/SMS/Push provider)

```bash
uvicorn receiver:app --port 9000
```

> This receiver randomly returns a simulated failure on ~20% of requests, so the retry logic can be properly exercised.

---

## 📚 API Documentation

Once the server is running, docs are available automatically at:

- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`

### 🔑 Key Endpoints

#### ➕ Create Notification
```http
POST /notifications
```
```json
{
  "user_id": "uuid",
  "channels": ["email", "sms"],
  "priority": "high",
  "message": "Your order has shipped!",
  "idempotency_key": "unique-key-123"
}
```
> For a template-based notification, send `template_id` + `payload` instead of `message`.

#### 🔍 Get Notification Status
```http
GET /notifications/{id}
```
Returns the overall status along with a per-channel delivery breakdown.

#### 📜 Get User's Notification History
```http
GET /users/{userId}/notifications
```

#### ⚙️ Set User Channel Preferences
```http
POST /users/{userId}/preferences
```

#### 📖 Get User Channel Preferences
```http
GET /users/{userId}/preferences
```

---

## 🔁 Retry & Exponential Backoff Logic

Whenever a delivery fails (non-2xx response or an exception):

```
retry_count += 1
delay = 5 * (2 ^ (retry_count - 1))
```

| Attempt | Delay |
|---|---|
| Retry 1 | 5 seconds |
| Retry 2 | 10 seconds |
| Retry 3 | 20 seconds |
| After 3 retries | Status → `failed` (no more retries) |

Retries are re-enqueued into the RQ scheduler with a `next_retry_at` timestamp — this avoids wasting worker resources on busy-waiting.

> 📌 **Special case:** If template rendering itself fails (e.g. a missing variable), it is **not retried** — since that's a data problem, not a temporary provider issue. It's marked `failed` immediately.

---

## 🚫 Rate Limiting

- **Limit:** 100 notifications/hour per user
- **Mechanism:** A Redis key `rate_limit:user:{user_id}` — a counter with a `TTL = 3600s`
- Exceeding the limit returns a `429 Too Many Requests` response

---

## 🔐 Idempotency

Every notification request must include a unique `idempotency_key`. If the same key is sent again, the system **does not create a new notification** — it simply returns the existing record. This prevents duplicate messages caused by network retries or duplicate client-side submissions.

---

## 📝 Template Rendering

Templates follow **Jinja2** syntax:

```
Hello {{name}}, your order {{order_id}} has shipped!
```

`StrictUndefined` mode is used — meaning if any required variable is missing from the `payload`, rendering will **fail** (rather than producing a blank or broken message). This is a deliberate design choice so data-quality issues are caught early.

---

## 🧪 Testing

### Run all tests
```bash
pytest
```

### Run a specific test file
```bash
pytest tests/services/test_notification_service.py
```

### Test Coverage

| Type | Location | What It Covers |
|---|---|---|
| **Unit Tests** | `tests/services/` | Business logic — with mocked repositories |
| **Integration Tests** | `tests/integration/` | Full API endpoints — from request to response |
| **Worker Tests** | `tests/workers/` | Delivery processing + retry/backoff logic |

---

## 📌 Assumptions

- Channels are pre-seeded in the database (`email`, `sms`, `push`) — there's no separate API to manage them
- A notification is either a **plain message** or **template-based**, never both at once
- Template rendering is strict — a missing variable causes a failure (to avoid silent errors)
- The retry mechanism uses exponential backoff, up to a maximum of 3 retries
- Rate limiting is enforced via Redis — 100 notifications per user per hour
- External providers (Email/SMS/Push) are mocked through a separate receiver service
- Logging is in structured JSON format
- Priority is handled through multiple queues: `critical → high → normal → low`

---

## ⚖️ Design Trade-offs

| Decision | Benefit | Trade-off |
|---|---|---|
| Separate `notification_deliveries` table | Per-channel status is tracked clearly | More rows are created (one per channel per notification) |
| Used a mock receiver | Simple, no real provider API keys needed | Doesn't simulate real-world provider behavior (rate limits, actual failure modes) |
| Custom retry logic (RQ scheduler based) | Flexible, tailored control | Less mature than an ecosystem like Celery, some things had to be built manually |
| Strict template rendering | Data integrity — no silent bugs | An incomplete payload causes the entire delivery to fail |

---

## 🔮 Future Improvements

- 🔗 **Webhook support** — to push delivery status updates to clients
- 📦 **Batch API** — to notify multiple users at once
- 📊 **Analytics endpoint** — channel-wise sent/failed stats
- 🔌 **Circuit breaker** — to temporarily stop calls when a provider keeps failing
- 🐳 **Docker + docker-compose** — for one-command local setup
- ☸️ **Kubernetes manifests** — for production deployment

---

<p align="center">Built with ⚡ FastAPI, 🐘 PostgreSQL, and 🔴 Redis</p>
