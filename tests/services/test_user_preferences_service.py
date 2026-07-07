import pytest
from fastapi import HTTPException
from src.services.user_preferences_service import set_user_preferences


def test_invalid_channel(mocker):
    db = mocker.Mock()
    # only valid channels
    email = mocker.Mock()
    email.name = "email"

    sms = mocker.Mock()
    sms.name = "sms"

    push = mocker.Mock()
    push.name = "push"

    mocker.patch(
        "src.services.user_preferences_service.get_channels_by_names",
        return_value=[email, sms, push],
    )

    preferences = [mocker.Mock(channel="invalid", is_enabled=True)]

    with pytest.raises(HTTPException):
        set_user_preferences(db, "user-1", preferences)
