from typing import List

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from src.db.deps import get_db
from src.controllers.notifications_controller import get_user_notifications_controller
from src.db.session import SessionLocal
from src.schemas.notification_schema import NotificationResponse
from src.schemas.user_preferences_schema import (
    PreferenceResponse,
    SetPreferencesRequest,
)
from src.controllers.user_preferences_controller import (
    set_preferences_controller,
    get_preferences_controller,
)
from uuid import UUID

router = APIRouter()


# POST /users/:user_id/preferences # Set user channel preferences
@router.post("/users/{user_id}/preferences")
async def set_preferences(
    user_id: UUID, request: SetPreferencesRequest, db: Session = Depends(get_db)
) -> PreferenceResponse:

    return set_preferences_controller(db, user_id, request)


# GET /users/:user_id/preferences # Get user channel preferences
@router.get("/users/{user_id}/preferences")
def get_preferences(user_id: UUID, db: Session = Depends(get_db)) -> PreferenceResponse:
    return get_preferences_controller(db, user_id)


# GET /users/:user_id/notifications # Get notification history for a user
@router.get("/users/{user_id}/notifications")
def get_user_notifications(
    user_id: UUID, db: Session = Depends(get_db)
) -> List[NotificationResponse]:
    return get_user_notifications_controller(db, user_id)
