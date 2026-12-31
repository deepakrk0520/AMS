from redis import Redis

from ams.config import settings

redis = Redis.from_url(settings.redis_url, decode_responses=True)
