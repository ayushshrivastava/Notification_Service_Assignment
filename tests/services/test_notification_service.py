import pytest
from fastapi import HTTPException

from src.services.notification_service import (
    create_notification_service,
    compute_notification_status,
    get_notification_by_id,
)


def test_rate_limit_exceeded(mocker):
    db = mocker.Mock()

    mocker.patch(
        "src.services.notification_service.check_and_increment_rate_limit",
        return_value=(False, 100),
    )

    mocker.patch(
        "src.services.notification_service.get_notification_by_idempotency",
        return_value=None,
    )

    data = mocker.Mock()
    data.user_id = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"

    with pytest.raises(HTTPException) as exc:
        create_notification_service(db, data)

    assert exc.value.status_code == 429


def test_invalid_channels(mocker):
    db = mocker.Mock()

    mocker.patch(
        "src.services.notification_service.check_and_increment_rate_limit",
        return_value=(True, 1),
    )

    mocker.patch(
        "src.services.notification_service.get_notification_by_idempotency",
        return_value=None,
    )

    email = mocker.Mock()
    email.name = "email"

    sms = mocker.Mock()
    sms.name = "sms"

    push = mocker.Mock()
    push.name = "push"

    mocker.patch(
        "src.services.notification_service.get_channels_by_names",
        return_value=[email, sms, push],
    )

    mocker.patch(
        "src.services.notification_service.get_channels_by_names",
        return_value=[],
    )

    data = mocker.Mock()
    data.user_id = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
    data.channels = ["invalid"]  # invalid channel
    data.message = "hello"
    data.template_id = None

    with pytest.raises(HTTPException):
        create_notification_service(db, data)


def test_skips_disabled_channels(mocker):
    db = mocker.Mock()

    mocker.patch(
        "src.services.notification_service.check_and_increment_rate_limit",
        return_value=(True, 1),
    )

    mock_channel = mocker.Mock()
    mock_channel.id = "channel-id"
    mock_channel.name = "email"

    mocker.patch(
        "src.services.notification_service.get_channels_by_names",
        return_value=[mock_channel],
    )

    pref = mocker.Mock()
    pref.channel_id = "channel-id"
    pref.is_enabled = False

    mocker.patch(
        "src.services.notification_service.get_user_preferences", return_value=[pref]
    )

    mocker.patch(
        "src.services.notification_service.get_notification_by_idempotency",
        return_value=None,
    )

    mocker.patch("src.services.notification_service.create_notification")

    mocker.patch("src.services.notification_service.create_deliveries")

    data = mocker.Mock()
    data.user_id = "user-1"
    data.channels = ["email"]
    data.message = "hello"
    data.template_id = None
    data.idempotency_key = "key"
    data.priority = "high"

    notification, deliveries = create_notification_service(db, data)

    assert deliveries == []  # skipped


def test_all_delivered():
    assert compute_notification_status(["delivered", "delivered"]) == "delivered"


def test_all_failed():
    assert compute_notification_status(["failed", "failed"]) == "failed"


def test_pending():
    assert compute_notification_status(["pending", "delivered"]) == "pending"


def test_partial():
    assert compute_notification_status(["failed", "delivered"]) == "partial"
