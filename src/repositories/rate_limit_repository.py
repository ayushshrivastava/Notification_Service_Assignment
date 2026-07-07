from src.queue.redis_client import redis_conn

RATE_LIMIT = 100
WINDOW_SECONDS = 3600


def check_and_increment_rate_limit(user_id: str):
    key = f"rate_limit:user:{user_id}"

    current = redis_conn.get(key)

    # first request
    if current is None:
        redis_conn.set(key, 1, ex=WINDOW_SECONDS)
        return True, 1

    current = int(current)

    if current >= RATE_LIMIT:
        return False, current

    # increment
    new_count = redis_conn.incr(key)

    return True, new_count
