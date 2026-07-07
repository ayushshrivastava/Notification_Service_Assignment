from uuid import UUID

from pydantic import BaseModel
from typing import List


class ChannelPreference(BaseModel):
    channel: str
    is_enabled: bool


class SetPreferencesRequest(BaseModel):
    preferences: List[ChannelPreference]


class PreferenceResponse(BaseModel):
    user_id: UUID
    preferences: List[ChannelPreference]
