import uuid
import json
import logging
import asyncio
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from app import schemas, models, database
from app.database import engine, get_db
from app.model_loader import moderate_text
from app.celery_tasks import moderate_task
from app.config import settings
from app.utils import setup_logging

# 配置日志
setup_logging(settings.LOG_LEVEL)
logger = logging.getLogger(__name__)

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Content Moderation API", version="1.0.1")


@app.post("/check", response_model=schemas.CheckResponse)
async def check_text(request: schemas.CheckRequest):
    """实时审核单条文本"""
    logger.info(f"Received text: {request.text[:50]}...")
    # 在线程池中运行同步的 moderate_text，避免阻塞事件循环
    is_violation, confidence, details = await asyncio.to_thread(
        moderate_text, request.text, settings.TOXIC_THRESHOLD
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
async def create_task(request: schemas.CheckRequest, db: Session = Depends(get_db)):
    """提交异步审核任务"""
    task_id = str(uuid.uuid4())
    db_task = models.Task(
        task_id=task_id,
        text=request.text,
        status="PENDING"
    )
    db.add(db_task)
    db.commit()
    # 发送 Celery 任务
    moderate_task.delay(task_id, request.text)
    return schemas.TaskCreateResponse(task_id=task_id)

@app.get("/tasks/{task_id}", response_model=schemas.TaskStatusResponse)
async def get_task_status(task_id: str, db: Session = Depends(get_db)):
    """查询任务状态"""
    db_task = db.query(models.Task).filter(models.Task.task_id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")

    result = None
    if db_task.result:
        try:
            result_data = json.loads(db_task.result)
            result = schemas.ModerationResult(
                is_violation=result_data["is_violation"],
                confidence=result_data["confidence"],
                details=result_data["details"]
            )
        except:
            pass

    return schemas.TaskStatusResponse(
        task_id=db_task.task_id,
        status=db_task.status,
        result=result,
        error=db_task.error,
        created_at=db_task.created_at,
        updated_at=db_task.updated_at
    )