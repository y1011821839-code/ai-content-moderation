import os
from dotenv import load_dotenv

load_dotenv()  # 加载 .env 文件（如果有）

class Settings:
    # 模型名称
    MODEL_NAME: str = os.getenv("MODEL_NAME", "unitary/toxic-bert")
    # 违规阈值
    TOXIC_THRESHOLD: float = float(os.getenv("TOXIC_THRESHOLD", "0.5"))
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
settings = Settings()