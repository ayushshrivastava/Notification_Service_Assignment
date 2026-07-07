import uuid
from sqlalchemy import Column, String, Integer, ForeignKey, TIMESTAMP, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from src.db.base import Base


class NotificationDelivery(Base):
    __tablename__ = "notification_deliveries"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    notification_id = Column(UUID(as_uuid=True), ForeignKey("notifications.id"))
    channel_id = Column(UUID(as_uuid=True), ForeignKey("channels.id"))

    status = Column(String, default="pending")

    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)

    next_retry_at = Column(TIMESTAMP, nullable=True)

    provider_response = Column(JSON, nullable=True)

    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, onupdate=func.now())
