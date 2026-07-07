import uuid
from sqlalchemy.orm import Session
from fastapi import HTTPException

from src.db.models.notification import Notification
from src.db.models.delivery import NotificationDelivery
from src.db.models.channel import Channel
from src.queue.queues import get_queue
from src.repositories.user_repository import get_user_preferences
from src.schemas.notification_schema import NotificationRequest
from src.workers.delivery_worker import process_delivery
from src.repositories.notification_repository import (
    get_notification_by_idempotency,
    create_notification,
    get_channels_by_names,
    create_deliveries,
    get_deliveries_by_notification_ids,
    get_notification,
    get_notification_deliveries,
    get_notifications_by_user,
)
from src.repositories.rate_limit_repository import check_and_increment_rate_limit
from src.utils.logger import get_logger

MAX_PER_HOUR = 100
logger = get_logger(__name__)


def create_notification_service(db: Session, data: NotificationRequest):
    logger.info(
        "notification_request_received",
        extra={
            "extra_data": {
                "user_id": str(data.user_id),
                "channels": data.channels,
                "priority": data.priority,
                "idempotency_key": data.idempotency_key,
            }
        },
    )
    # Idempotency check
    existing = get_notification_by_idempotency(db, data.idempotency_key)

    if existing:
        return existing, []

    # Rate limiting check
    allowed, count = check_and_increment_rate_limit(str(data.user_id))

    if not allowed:
        logger.warning(
            "rate_limit_exceeded", extra={"extra_data": {"user_id": str(data.user_id)}}
        )
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded: {count} requests in last hour",
        )

    # Validate message/template
    if not data.message and not data.template_id:
        raise HTTPException(400, "Either message or template_id required")

    if data.template_id and not data.payload:
        raise HTTPException(400, "Payload is required for template based notifications")

    if len(data.channels) == 0:
        raise HTTPException(400, "Channels cannot be empty!")

    # Validate channels (single query)
    channels = get_channels_by_names(db, data.channels)
    channel_map = {ch.name: ch for ch in channels}

    invalid_channels = [ch for ch in data.channels if ch not in channel_map]
    if invalid_channels:
        raise HTTPException(400, f"Invalid channels: {invalid_channels}")

    # Fetch user preferences
    prefs = get_user_preferences(db, data.user_id)
    pref_map = {p.channel_id: p.is_enabled for p in prefs}

    # Create notification
    notification = create_notification(
        db,
        Notification(
            id=uuid.uuid4(),
            user_id=data.user_id,
            message=data.message,
            template_id=data.template_id,
            payload=data.payload,
            priority=data.priority,
            status="pending",
            idempotency_key=data.idempotency_key,
        ),
    )

    deliveries = []

    # Create deliveries (respect preferences)
    for ch_name in data.channels:
        ch = channel_map[ch_name]

        if ch.id in pref_map and pref_map[ch.id] is False:
            continue  # skip disabled channel

        delivery = NotificationDelivery(
            id=uuid.uuid4(),
            notification_id=notification.id,
            channel_id=ch.id,
            status="pending",
        )

        deliveries.append((delivery, ch.name))

    create_deliveries(db, [d for d, _ in deliveries])
    db.commit()

    logger.info(
        "notification_created",
        extra={
            "extra_data": {
                "notification_id": str(notification.id),
                "delivery_count": len(deliveries),
            }
        },
    )

    for delivery, ch_name in deliveries:
        enqueue_delivery_job(delivery.id, ch_name, data.priority)

    return notification, deliveries


def enqueue_delivery_job(delivery_id, channel_name, priority):
    queue = get_queue(priority)
    queue.enqueue(
        process_delivery,
        delivery_id,
        channel_name,
    )


def compute_notification_status(delivery_statuses):
    if all(s == "delivered" for s in delivery_statuses):
        return "delivered"
    if all(s == "failed" for s in delivery_statuses):
        return "failed"
    if any(s == "pending" for s in delivery_statuses):
        return "pending"
    return "partial"


def get_notification_by_id(db: Session, notification_id: str):
    notification = get_notification(db, notification_id)

    if not notification:
        raise HTTPException(404, "Notification not found")

    rows = get_notification_deliveries(db, notification_id)

    deliveries = [
        {"delivery_id": str(r[0]), "channel": r[2], "status": r[1]} for r in rows
    ]

    overall_status = compute_notification_status([r[1] for r in rows])

    return {
        "notification_id": str(notification.id),
        "user_id": str(notification.user_id),
        "priority": notification.priority,
        "status": overall_status,
        "deliveries": deliveries,
    }


def get_notifications_by_user_service(db: Session, user_id: str):

    notifications = get_notifications_by_user(db, user_id)

    if not notifications:
        return []

    notification_ids = [n.id for n in notifications]

    rows = get_deliveries_by_notification_ids(db, notification_ids)

    # group deliveries by notification_id
    delivery_map = {}
    for r in rows:
        nid = r[0]
        if nid not in delivery_map:
            delivery_map[nid] = []

        delivery_map[nid].append(
            {"delivery_id": str(r[1]), "channel": r[3], "status": r[2]}
        )

    result = []

    for n in notifications:
        deliveries = delivery_map.get(n.id, [])
        statuses = [d["status"] for d in deliveries]

        result.append(
            {
                "notification_id": str(n.id),
                "user_id": user_id,
                "priority": n.priority,
                "status": compute_notification_status(statuses),
                "deliveries": deliveries,
            }
        )

    return result
