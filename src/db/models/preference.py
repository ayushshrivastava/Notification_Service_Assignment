import uuid
from sqlalchemy import Column, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from src.db.base import Base


class UserChannelPreference(Base):
    __tablename__ = "user_channel_preferences"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    user_id = Column(UUID(as_uuid=True), nullable=False)
    channel_id = Column(UUID(as_uuid=True), ForeignKey("channels.id"))

    is_enabled = Column(Boolean, default=True)
