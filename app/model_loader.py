import logging
from transformers import pipeline
import json
import redis
import httpx
from app.config import settings

logger = logging.getLogger(__name__)

_model = None  # 全局变量，保证模型只加载一次
_redis_client = None

def get_redis_client():
    global _redis_client
    if _redis_client is None:
        try:
            _redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
            # 测试连接
            _redis_client.ping()
        except Exception as e:
            logger.warning(f"Redis connection failed: {e}, cache will be disabled")
            _redis_client = None
    return _redis_client

def load_model():
    global _model
    if _model is None:
        logger.info("Loading model %s...", settings.MODEL_NAME)
        # 使用 pipeline 加载预训练模型，top_k=None 表示返回所有标签的概率
        _model = pipeline(
            "text-classification",
            model=settings.MODEL_NAME,   #毒性检测模型
            top_k=settings.TOP_K
        )
        logger.info("Model loaded.")
    return _model

def moderate_text(text: str, threshold: float = 0.5):
    #尝试从缓存读取
    cache_key = f"moderation:{text}"
    redis_client = get_redis_client()
    if redis_client:
        cached = redis_client.get(cache_key)
        if cached:
            logger.debug(f"Cache hit for text: {text[:50]}...")
            try:
                data = json.loads(cached)
                return data["is_violation"], data["confidence"], data["details"]
            except Exception as e:
                logger.warning(f"Failed to parse cached result: {e}")
    # HTTP 调用模型服务
    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.post(
                settings.MODEL_SERVER_URL,
                json={"text": text}
            )
            response.raise_for_status()
            predictions = response.json()["predictions"]
    except Exception as e:
        logger.error(f"Model server request failed: {e}")
        raise

    details = {p['label']: p['score'] for p in predictions}
    # 只要任一类别超过阈值就视为违规
    is_violation = any(score > threshold for score in details.values())
    confidence = max(details.values()) if details else 0.0
    #存入缓存
    if redis_client:
        cache_data = {
            "is_violation": is_violation,
            "confidence": confidence,
            "details": details
        }
        try:
            # 缓存 24 小时（86400 秒）
            redis_client.setex(cache_key, 86400, json.dumps(cache_data))
        except Exception as e:
            logger.warning(f"Failed to set cache: {e}")

    return is_violation, confidence, details