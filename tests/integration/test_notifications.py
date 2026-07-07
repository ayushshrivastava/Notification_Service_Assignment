import uuid


def test_create_notification(client):
    response = client.post(
        "/notifications",
        json={
            "user_id": str(uuid.uuid4()),
            "channels": ["email"],
            "message": "Hello",
            "priority": "high",
            "idempotency_key": str(uuid.uuid4()),
        },
    )

    assert response.status_code == 200

    data = response.json()
    assert "notification_id" in data
    assert data["status"] == "pending"


def test_get_notification(client):
    user_id = str(uuid.uuid4())

    create = client.post(
        "/notifications",
        json={
            "user_id": user_id,
            "channels": ["email"],
            "message": "Hello",
            "priority": "high",
            "idempotency_key": str(uuid.uuid4()),
        },
    )

    notification_id = create.json()["notification_id"]

    response = client.get(f"/notifications/{notification_id}")

    assert response.status_code == 200
    assert response.json()["notification_id"] == notification_id


def test_user_notifications(client):
    user_id = str(uuid.uuid4())

    for _ in range(2):
        client.post(
            "/notifications",
            json={
                "user_id": user_id,
                "channels": ["email"],
                "message": "Hello",
                "priority": "high",
                "idempotency_key": str(uuid.uuid4()),
            },
        )

    response = client.get(f"/users/{user_id}/notifications")

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_rate_limit(client):
    user_id = str(uuid.uuid4())

    for _ in range(100):
        client.post(
            "/notifications",
            json={
                "user_id": user_id,
                "channels": ["email"],
                "message": "Hello",
                "priority": "high",
                "idempotency_key": str(uuid.uuid4()),
            },
        )

    response = client.post(
        "/notifications",
        json={
            "user_id": user_id,
            "channels": ["email"],
            "message": "Hello",
            "priority": "high",
            "idempotency_key": str(uuid.uuid4()),
        },
    )

    assert response.status_code == 429
