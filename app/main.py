import uuid
import json
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException,Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import httpx
from app import schemas, models, database
from app.database import async_engine, Base,get_db
from app.model_loader import moderate_text_async
from app.config import settings
from app.utils import setup_logging
from app.celery_tasks import moderate_task

# 配置日志
setup_logging(settings.LOG_LEVEL)
logger = logging.getLogger(__name__)

#生命周期管理
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时：创建数据库表（生产推荐用 Alembic）
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # 创建全局异步 HTTP 客户端
    app.state.http_client = httpx.AsyncClient(timeout=30.0)

    # 创建异步 Redis 客户端（也可在 model_loader 内部按需创建）
    import redis.asyncio as aioredis
    try:
        app.state.redis = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
        await app.state.redis.ping()
        logger.info("Async Redis connected")
    except Exception as e:
        logger.warning(f"Async Redis connection failed: {e}, cache disabled")
        app.state.redis = None

    yield

    # 关闭时释放资源
    await app.state.http_client.aclose()
    if app.state.redis:
        await app.state.redis.aclose()
    await async_engine.dispose()

app = FastAPI(title="AI Content Moderation API", version="2.0.1", lifespan=lifespan)

#依赖注入
#复用 TCP 连接，大幅减少握手开销
async def get_http_client(request: Request) -> httpx.AsyncClient:
    return request.app.state.http_client

async def get_redis_client(request: Request):
    return request.app.state.redis

@app.post("/check", response_model=schemas.CheckResponse)
#实时审核单条文本
#改为使用异步客户端
async def check_text(
        request: schemas.CheckRequest,
        client: httpx.AsyncClient = Depends(get_http_client),
        redis_client=Depends(get_redis_client)
):
    logger.info(f"Received text: {request.text[:50]}...")
    is_violation, confidence, details = await moderate_text_async(
        request.text,
        threshold=settings.TOXIC_THRESHOLD,
        http_client=client,
        redis_client=redis_client
    )
    result = schemas.ModerationResult(
        is_violation=is_violation,
        confidence=confidence,
        details=details
    )
    return schemas.CheckResponse(text=request.text, result=result)

@app.get("/health")
async def health():
    """健康检查接口"""
    return {"status": "ok"}

@app.post("/tasks", response_model=schemas.TaskCreateResponse)
async def create_task(request: schemas.CheckRequest, db: AsyncSession = Depends(get_db)):
    """提交异步审核任务"""
    task_id = str(uuid.uuid4())
    db_task = models.Task(
        task_id=task_id,
        text=request.text,
        status="PENDING"
    )
    db.add(db_task)
    await db.commit()     #同步数据库操作会阻塞事件循环，使用异步驱动
    # 发送 Celery 任务
    moderate_task.delay(task_id, request.text)
    return schemas.TaskCreateResponse(task_id=task_id)

@app.get("/tasks/{task_id}", response_model=schemas.TaskStatusResponse)
async def get_task_status(task_id: str, db: AsyncSession = Depends(get_db)):
    """查询任务状态"""
    #db.query 是同步操作，进行异步修改
    stmt = select(models.Task).where(models.Task.task_id == task_id)
    result = await db.execute(stmt)
    db_task =  result.scalar_one_or_none()
    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")

    # 解析 result JSON 字段
    moderation_result = None
    if db_task.result:
        try:
#如果数据库是PostgreSQL，可直接定义 result = Column(JSON)，查询出来直接是 Python 字典，无需手动 json.loads
            result_data = json.loads(db_task.result)
            moderation_result = schemas.ModerationResult(
                is_violation=result_data["is_violation"],
                confidence=result_data["confidence"],
                details=result_data["details"]
            )
#异常处理过于粗暴,手动构建 ModerationResult 很脆弱,都需要后续修改
        except:
            pass

    return schemas.TaskStatusResponse(
        task_id=db_task.task_id,
        status=db_task.status,
        result=moderation_result,
        error=db_task.error,
        created_at=db_task.created_at,
        updated_at=db_task.updated_at
    )