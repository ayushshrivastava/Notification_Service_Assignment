from src.workers.delivery_worker import handle_retry


def test_retry_increments(mocker):
    db = mocker.Mock()

    delivery = mocker.Mock()
    delivery.retry_count = 0
    delivery.max_retries = 3

    mocker.patch(
        "src.workers.delivery_worker.get_queue"
    )

    handle_retry(db, delivery, "email", error="fail")

    assert delivery.retry_count == 1
    assert delivery.status != "failed"