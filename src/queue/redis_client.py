import redis
from src.config import settings

redis_conn = redis.Redis(
    host=settings.redis_host, port=settings.redis_port, decode_responses=True
)
