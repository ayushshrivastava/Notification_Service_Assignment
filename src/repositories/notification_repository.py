from datetime import datetime, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session
from src.db.models.notification import Notification
from src.db.models.delivery import NotificationDelivery
from src.db.models.channel import Channel
from src.db.models.preference import UserChannelPreference


def get_notification_by_idempotency(db: Session, key: str):
    return db.query(Notification).filter_by(idempotency_key=key).first()


def create_notification(db: Session, notification: Notification):
    db.add(notification)
    db.flush()
    return notification


def get_channels_by_names(db: Session, names: list[str]):
    return db.query(Channel).filter(Channel.name.in_(names)).all()


def create_deliveries(db: Session, deliveries: list[NotificationDelivery]):
    for d in deliveries:
        db.add(d)


def get_notification(db: Session, notification_id):
    return db.query(Notification).filter_by(id=notification_id).first()


def get_notification_deliveries(db: Session, notification_id):
    return (
        db.query(NotificationDelivery.id, NotificationDelivery.status, Channel.name)
        .join(Channel, Channel.id == NotificationDelivery.channel_id)
        .filter(NotificationDelivery.notification_id == notification_id)
        .all()
    )


def get_notifications_by_user(db: Session, user_id):
    return db.query(Notification).filter_by(user_id=user_id).all()


def get_deliveries_by_notification_ids(db: Session, notification_ids: list):
    return (
        db.query(
            NotificationDelivery.notification_id,
            NotificationDelivery.id,
            NotificationDelivery.status,
            Channel.name,
        )
        .join(Channel, Channel.id == NotificationDelivery.channel_id)
        .filter(NotificationDelivery.notification_id.in_(notification_ids))
        .all()
    )


def count_notifications_last_hour(db: Session, user_id):
    one_hour_ago = datetime.now(datetime.timezone.utc) - timedelta(hours=1)
    return (
        db.query(func.count(Notification.id))
        .filter(
            Notification.user_id == user_id, Notification.created_at >= one_hour_ago
        )
        .scalar()
    )
