from typing import List

from fastapi import HTTPException
from sqlalchemy.orm import Session
from src.db.models.channel import Channel
from src.db.models.preference import UserChannelPreference
from src.schemas.user_preferences_schema import ChannelPreference
from src.repositories.user_repository import (
    get_channels_by_names,
    get_existing_preferences,
    create_preferences,
    get_user_preferences_with_channels,
)


def set_user_preferences(
    db: Session, user_id: str, preferences: List[ChannelPreference]
):
    requested_channels = list({p.channel for p in preferences})

    # IMPROVEMENT: instead of calling db everytime, we can cache the channels
    channels = get_channels_by_names(db, requested_channels)

    channel_map = {ch.name: ch for ch in channels}

    invalid_channels = [ch for ch in requested_channels if ch not in channel_map]
    if invalid_channels:
        raise HTTPException(
            status_code=400, detail=f"Invalid channels: {invalid_channels}"
        )

    # Fetch existing preferences
    existing_prefs = get_existing_preferences(db, user_id, [c.id for c in channels])

    existing_map = {pref.channel_id: pref for pref in existing_prefs}

    new_prefs = []

    for pref in preferences:
        channel = channel_map[pref.channel]

        if channel.id in existing_map:
            obj = existing_map[channel.id]
            if obj.is_enabled != pref.is_enabled:
                obj.is_enabled = pref.is_enabled
        else:
            new_prefs.append(
                UserChannelPreference(
                    user_id=user_id, channel_id=channel.id, is_enabled=pref.is_enabled
                )
            )

    create_preferences(db, new_prefs)

    db.commit()


def get_user_preferences(db: Session, user_id: str):
    rows = get_user_preferences_with_channels(db, user_id)

    return [{"channel": row[0], "is_enabled": row[1]} for row in rows]
