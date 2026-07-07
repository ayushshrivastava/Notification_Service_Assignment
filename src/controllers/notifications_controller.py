from fastapi import HTTPException
from sqlalchemy.orm import Session

from src.services.notification_service import (
    create_notification_service,
    get_notification_by_id,
    get_notifications_by_user_service,
)


def create_notification_controller(db: Session, body):
    try:
        notification, deliveries = create_notification_service(db, body)

        return {
            "notification_id": str(notification.id),
            "status": notification.status,
            "priority": notification.priority,
            "user_id": notification.user_id,
            "deliveries": [
                {"delivery_id": str(d.id), "channel": ch, "status": d.status}
                for d, ch in deliveries
            ],
        }

    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def get_notification_controller(db: Session, notification_id: str):
    try:
        return get_notification_by_id(db, notification_id)
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(500, str(e))


def get_user_notifications_controller(db: Session, user_id: str):
    try:
        return get_notifications_by_user_service(db, user_id)

    except Exception as e:
        raise HTTPException(500, str(e))
