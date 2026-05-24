import os
from dotenv import load_dotenv

load_dotenv()  # 加载 .env 文件（如果有）

class Settings:
    # 模型名称
    MODEL_NAME: str = os.getenv("MODEL_NAME", "textdetox/xlmr-large-toxicity-classifier")

    # 违规阈值
    TOXIC_THRESHOLD: float = float(os.getenv("TOXIC_THRESHOLD", "0.5"))

    # 返回 top-k 标签（None 表示返回全部）
    _top_k_raw = os.getenv("TOP_K", "None")
    if _top_k_raw.strip().lower() == "none":
        TOP_K: int | None = None  #非法字符会崩溃，需要改进
    else:
        TOP_K: int = int(_top_k_raw)

    # 日志级别
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    POSTGRES_USER: str = os.getenv("POSTGRES_USER", "postgres")
    POSTGRES_PASSWORD: str = os.getenv("POSTGRES_PASSWORD", "postgres")
    POSTGRES_DB: str = os.getenv("POSTGRES_DB", "moderation")
    POSTGRES_HOST: str = os.getenv("POSTGRES_HOST", "db")
    POSTGRES_PORT: str = os.getenv("POSTGRES_PORT", "5432")
    DATABASE_URL: str = f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"

    REDIS_HOST: str = os.getenv("REDIS_HOST", "redis")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_URL: str = f"redis://{REDIS_HOST}:{REDIS_PORT}/0"

    MODEL_SERVER_URL: str = os.getenv("MODEL_SERVER_URL", "http://model_server:8001/predict")

settings = Settings()