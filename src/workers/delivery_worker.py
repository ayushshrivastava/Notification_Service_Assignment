from datetime import datetime, timedelta
import random
from sqlalchemy.orm import Session
from src.db.session import SessionLocal
from src.db.models.delivery import NotificationDelivery
from src.db.models.notification import Notification
from src.db.models.channel import Channel
from src.db.models.template import Template
from jinja2 import Environment, StrictUndefined, Template as JinjaTemplate
import requests
from src.queue.queues import get_queue
from src.utils.logger import get_logger

logger = get_logger(__name__)


def process_delivery(delivery_id, channel_name):
    logger.info(
        "delivery_processing_started",
        extra={
            "extra_data": {"delivery_id": str(delivery_id), "channel": channel_name}
        },
    )
    db = SessionLocal()

    try:
        delivery = db.query(NotificationDelivery).filter_by(id=delivery_id).first()

        if not delivery or delivery.status == "delivered":
            return

        notification = (
            db.query(Notification).filter_by(id=delivery.notification_id).first()
        )

        try:
            message = build_message(db, notification, delivery.channel_id)

        except Exception as e:
            delivery.status = "failed"
            delivery.provider_response = {"error": str(e)}

            db.commit()
            # no retry for template errors
            return

        result = mock_send(channel_name, message)

        if result["success"]:
            logger.info(
                "delivery_success",
                extra={
                    "extra_data": {
                        "delivery_id": str(delivery.id),
                        "channel": channel_name,
                    }
                },
            )
            delivery.status = "delivered"
            delivery.provider_response = result["data"]
            db.commit()
            return

        handle_retry(
            db,
            delivery,
            channel_name,
        )

    except Exception as e:
        handle_retry(db, delivery, channel_name, error=str(e))

    finally:
        db.close()


def mock_send(channel, message):
    url = f"http://localhost:9000/send/{channel}"

    payload = {"message": message}

    response = requests.post(url, json=payload, timeout=2)

    if 200 <= response.status_code < 300:
        return {"success": True, "data": response.json()}

    return {
        "success": False,
        "error": response.text,
        "status_code": response.status_code,
    }


def build_message(db, notification, channel_id):
    if notification.template_id:
        template = (
            db.query(Template)
            .filter_by(id=notification.template_id, channel_id=channel_id)
            .first()
        )

        if not template:
            raise Exception("Template not found for channel")

        try:
            # Setting undefined=StrictUndefined doesn't allow missing variables in the template
            env = Environment(undefined=StrictUndefined)
            jinja_template = env.from_string(template.content)

            message = jinja_template.render(**notification.payload)

            return message

        except Exception as e:
            raise Exception(f"Template rendering failed: {str(e)}")

    return notification.message


def handle_retry(db, delivery, channel_name, error=None):
    logger.error(
        "delivery_failed",
        extra={
            "extra_data": {
                "delivery_id": str(delivery.id),
                "error": str(error),
                "retry_count": delivery.retry_count,
            }
        },
    )
    delivery.retry_count += 1

    delivery.provider_response = {"error": error}

    if delivery.retry_count > delivery.max_retries:
        delivery.status = "failed"
        db.commit()
        return

    # exponential backoff
    delay_seconds = 5 * (2 ** (delivery.retry_count - 1))

    delivery.next_retry_at = datetime.utcnow() + timedelta(seconds=delay_seconds)

    db.commit()

    # re-enqueue with delay
    queue = get_queue("normal")

    queue.enqueue_in(
        timedelta(seconds=delay_seconds), process_delivery, delivery.id, channel_name
    )
    logger.error(
        "delivery_failed",
        extra={
            "extra_data": {
                "delivery_id": str(delivery.id),
                "error": str(error),
                "retry_count": delivery.retry_count,
            }
        },
    )
