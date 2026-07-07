from fastapi import HTTPException
from sqlalchemy.orm import Session
from src.schemas.user_preferences_schema import SetPreferencesRequest
from src.services.user_preferences_service import (
    set_user_preferences,
    get_user_preferences,
)


def set_preferences_controller(db: Session, user_id: str, body: SetPreferencesRequest):
    try:
        set_user_preferences(db, user_id, body.preferences)
        prefs = get_user_preferences(db, user_id)

        return {"user_id": user_id, "preferences": prefs}
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def get_preferences_controller(db: Session, user_id: str):
    try:
        prefs = get_user_preferences(db, user_id)

        return {"user_id": user_id, "preferences": prefs}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
