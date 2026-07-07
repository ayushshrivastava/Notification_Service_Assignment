import uuid


def test_set_user_preferences(client):
    user_id = str(uuid.uuid4())

    response = client.post(
        f"/users/{user_id}/preferences",
        json={
            "preferences": [
                {"channel": "email", "is_enabled": True},
                {"channel": "sms", "is_enabled": False},
            ]
        },
    )

    assert response.status_code == 200


def test_get_user_preferences(client):
    user_id = str(uuid.uuid4())

    # set first
    client.post(
        f"/users/{user_id}/preferences",
        json={
            "preferences": [
                {"channel": "email", "is_enabled": True},
                {"channel": "sms", "is_enabled": False},
            ]
        },
    )

    response = client.get(f"/users/{user_id}/preferences")

    assert response.status_code == 200

    data = response.json()

    assert len(data["preferences"]) == 2

    pref_map = {p["channel"]: p["is_enabled"] for p in data["preferences"]}

    assert pref_map["email"] is True
    assert pref_map["sms"] is False


def test_set_preferences_invalid_channel(client):
    user_id = str(uuid.uuid4())

    response = client.post(
        f"/users/{user_id}/preferences",
        json={"preferences": [{"channel": "invalid_channel", "is_enabled": True}]},
    )

    assert response.status_code == 400


def test_preferences_filter_notifications(client):
    user_id = str(uuid.uuid4())

    # disable sms
    client.post(
        f"/users/{user_id}/preferences",
        json={
            "preferences": [
                {"channel": "email", "is_enabled": True},
                {"channel": "sms", "is_enabled": False},
            ]
        },
    )

    # send notification with both channels
    create = client.post(
        "/notifications",
        json={
            "user_id": user_id,
            "channels": ["email", "sms"],
            "message": "Hello",
            "priority": "high",
            "idempotency_key": str(uuid.uuid4()),
        },
    )

    assert create.status_code == 200

    notification_id = create.json()["notification_id"]

    # fetch notification
    response = client.get(f"/notifications/{notification_id}")

    data = response.json()

    channels = [d["channel"] for d in data["deliveries"]]

    # sms should be filtered out
    assert "email" in channels
    assert "sms" not in channels
