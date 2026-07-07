import uuid
from sqlalchemy import Column, String, JSON, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from src.db.base import Base


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False)

    template_id = Column(UUID(as_uuid=True), nullable=True)
    message = Column(String, nullable=True)
    payload = Column(JSON, nullable=True)

    priority = Column(String, nullable=False)
    status = Column(String, default="pending")

    idempotency_key = Column(String, unique=True)

    created_at = Column(TIMESTAMP, server_default=func.now())
