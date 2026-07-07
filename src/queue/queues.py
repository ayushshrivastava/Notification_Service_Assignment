from rq import Queue
from src.queue.redis_client import redis_conn

critical_queue = Queue("critical", connection=redis_conn)
high_queue = Queue("high", connection=redis_conn)
normal_queue = Queue("normal", connection=redis_conn)
low_queue = Queue("low", connection=redis_conn)


def get_queue(priority: str):
    if priority == "critical":
        return critical_queue
    if priority == "high":
        return high_queue
    if priority == "normal":
        return normal_queue
    else:
        return low_queue
