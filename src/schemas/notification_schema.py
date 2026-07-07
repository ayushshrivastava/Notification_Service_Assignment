from pydantic import BaseModel
from typing import List, Optional, Dict
from uuid import UUID


class NotificationRequest(BaseModel):
    user_id: UUID
    channels: List[str]
    message: Optional[str] = None
    template_id: Optional[UUID] = None
    payload: Optional[Dict] = None
    priority: str
    idempotency_key: str


class Delivery(BaseModel):
    channel: str
    status: str
    delivery_id: UUID


class NotificationResponse(BaseModel):
    notification_id: UUID
    user_id: UUID
    priority: str
    status: str
    deliveries: List[Delivery]
