# Notification Service – Design Document

## High-Level Architecture

![Architecture Diagram](arch_diagram.png)

### Overview

The system is designed as a queue-driven, asynchronous notification service.

Flow:

Client → API (FastAPI) → Database (PostgreSQL)
                           ↓
                     Queue (Redis + RQ)
                           ↓
                       Worker(s)
                           ↓
                 External Receiver (Mock)

### Key Components

- API Layer (FastAPI): Handles requests, validation, rate limiting
- Database (PostgreSQL): Storage
- Queue (Redis + RQ): Async processing
- Worker: Sends notifications
- Mock receiver: Simulates external systems

---

## 🗄️ Database Schema

### Notifications
- id, user_id, message, template_id, payload, priority, status, idempotency_key, created_at

### Notification Deliveries
- id, notification_id, channel_id, status, retry_count, max_retries, next_retry_at, provider_response

### Channels
- id, name

### User Preferences
- user_id, channel_id, is_enabled

### Templates
- id, channel_id, content

---

## Failure Handling & Retry Strategy

- Failure on non-2xx or exceptions
- Max retries: 3
- Exponential backoff:

delay = base * (2 ^ (retry_count - 1))

Example:
Retry 1 → 5 sec
Retry 2 → 10 sec
Retry 3 → 20 sec

---

## Scalability

- API: horizontally scalable
- Workers: multiple instances
- Queue decouples load
- Redis handles rate limiting
- Priority via multiple queues (critical → high → normal → low)

---

## ⚖️ Trade-offs

- Separate delivery table → clarity but more rows
- Mock receiver → simple but not real-world behavior
- Custom retry logic → flexible but added complexity

