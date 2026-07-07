from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from src.db.deps import get_db
from src.db.session import SessionLocal
from src.controllers.notifications_controller import (
    create_notification_controller,
    get_notification_controller,
)
from src.schemas.notification_schema import NotificationRequest, NotificationResponse
from uuid import UUID

router = APIRouter()


# POST /notifications # Send a new notification
@router.post("/notifications")
def create_notification(
    notification: NotificationRequest, db: Session = Depends(get_db)
) -> NotificationResponse:
    return create_notification_controller(db, notification)


# GET /notifications/:id # Get notification status
@router.get("/notifications/{id}")
def get_notification(id: UUID, db: Session = Depends(get_db)) -> NotificationResponse:
    return get_notification_controller(db, notification_id=id)
