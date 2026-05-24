import json
import logging
import httpx
import redis.asyncio as aioredis
import redis as sync_redis
from app.config import settings

logger = logging.getLogger(__name__)

#异步审核
async def moderate_text_async(
    text: str,
    threshold: float = 0.5,
    http_client: httpx.AsyncClient = None,
    redis_client = None
):
    #异步审核文本，支持缓存与远程模型调用
    cache_key = f"moderation:{text}"

    #尝试从缓存读取
    if redis_client:
        try:
            cached = await redis_client.get(cache_key)
            if cached:
                data = json.loads(cached)
                return data["is_violation"], data["confidence"], data["details"]
        except Exception as e:
            logger.warning(f"Redis get failed: {e}")

    # 调用模型服务
    if http_client is None:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(settings.MODEL_SERVER_URL, json={"text": text})
    else:
        response = await http_client.post(settings.MODEL_SERVER_URL, json={"text": text})
    response.raise_for_status()
    predictions = response.json()["predictions"]

    details = {p['label']: p['score'] for p in predictions}
    is_violation = any(score > threshold for score in details.values())
    confidence = max(details.values()) if details else 0.0

    #写入缓存
    if redis_client:
        cache_data = {
            "is_violation": is_violation,
            "confidence": confidence,
            "details": details
        }
        try:
            await redis_client.setex(cache_key, 86400, json.dumps(cache_data))
        except Exception as e:
            logger.warning(f"Redis set failed: {e}")

    return is_violation, confidence, details

_sync_redis = None
def get_sync_redis():
    global _sync_redis
    if _sync_redis is None:
        try:
            _sync_redis = sync_redis.from_url(settings.REDIS_URL, decode_responses=True)
            # 测试连接
            _sync_redis.ping()
        except Exception as e:
            logger.warning(f"Redis connection failed: {e}, cache will be disabled")
            _sync_redis = None
    return _sync_redis

#同步审核函数，用于 Celery worker
def moderate_text(text: str, threshold: float = 0.5):
    cache_key = f"moderation:{text}"
    redis_client = get_sync_redis()
    if redis_client:
        cached = redis_client.get(cache_key)
        if cached:
            data = json.loads(cached)
            return data["is_violation"], data["confidence"], data["details"]

    with httpx.Client(timeout=30.0) as client:
        response = client.post(settings.MODEL_SERVER_URL, json={"text": text})
        response.raise_for_status()
        predictions = response.json()["predictions"]

    details = {p['label']: p['score'] for p in predictions}
    is_violation = any(score > threshold for score in details.values())
    confidence = max(details.values()) if details else 0.0

    if redis_client:
        cache_data = {"is_violation": is_violation, "confidence": confidence, "details": details}
        redis_client.setex(cache_key, 86400, json.dumps(cache_data))

    return is_violation, confidence, details