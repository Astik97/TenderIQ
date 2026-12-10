import json
import os
import redis

_redis_pool = redis.ConnectionPool(
    host=os.getenv("REDIS_HOST", "localhost"),
    port=int(os.getenv("REDIS_PORT", 6379)),
    db=int(os.getenv("REDIS_DB", 0)),
    password=os.getenv("REDIS_PASSWORD") or None,
    decode_responses=True
)


def get_redis_client() -> redis.Redis:
    """Return a Redis client backed by the shared connection pool."""
    return redis.Redis(connection_pool=_redis_pool)


def set_cache(key: str, data, ttl: int = 600) -> bool:
    """Serialize data to JSON and store it in Redis with a TTL (seconds)."""
    try:
        r = get_redis_client()
        r.setex(key, ttl, json.dumps(data, default=str))
        return True
    except redis.RedisError as e:
        print(f"[Redis Cache] Set failed for '{key}': {e}")
        return False


def get_cache(key: str):
    """Retrieve and deserialize JSON data from Redis, or return None on miss/error."""
    try:
        r = get_redis_client()
        raw = r.get(key)
        return json.loads(raw) if raw else None
    except redis.RedisError as e:
        print(f"[Redis Cache] Get failed for '{key}': {e}")
        return None


def delete_cache(*keys: str) -> None:
    """Delete one or more keys from Redis."""
    if not keys:
        return
    try:
        r = get_redis_client()
        r.delete(*keys)
    except redis.RedisError as e:
        print(f"[Redis Cache] Delete failed for {keys}: {e}")


# =========================================================
# Domain-Specific Cache Helpers
# =========================================================

def cache_user_profile(user_id: int, username: str, email: str, two_factor_enabled: int) -> None:
    """Cache non-sensitive user profile attributes for 30 minutes."""
    payload = {
        "user_id": user_id,
        "username": username,
        "email": email,
        "two_factor_enabled": bool(two_factor_enabled),
    }
    set_cache(f"user:profile:{user_id}", payload, ttl=1800)


def get_cached_user_profile(user_id: int):
    """Fetch cached user profile dictionary if available."""
    return get_cache(f"user:profile:{user_id}")


def invalidate_user_profile(user_id: int) -> None:
    """Invalidate cached user profile after settings updates or logout."""
    delete_cache(f"user:profile:{user_id}")


def invalidate_dashboard_cache(user_id: int) -> None:
    """Invalidate cached dashboard statistics when tenders or comparisons change."""
    delete_cache(f"dashboard:summary:{user_id}")
    