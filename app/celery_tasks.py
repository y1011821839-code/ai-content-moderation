import logging
import json
from sqlalchemy.orm import Session
from app.celery_worker import celery_app
from app.model_loader import moderate_text
from app.database import SessionLocal
from app.models import Task
from app.config import settings

logger = logging.getLogger(__name__)

@celery_app.task(bind=True)
def moderate_task(self, task_id: str, text: str):
    db = SessionLocal()
    try:
        # 更新状态
        task = db.query(Task).filter(Task.task_id == task_id).first()
        if task:
            task.status = "PROCESSING"
            db.commit()

        # 调用模型
        is_violation, confidence, details = moderate_text(text, settings.TOXIC_THRESHOLD)
        result = {
            "is_violation": is_violation,
            "confidence": confidence,
            "details": details
        }

        # 更新数据库
        if task:
            task.status = "SUCCESS"
            task.result = json.dumps(result)
            db.commit()
        else:
            raise Exception("Task not found")

        return result

    except Exception as e:
        logger.exception(f"Task {task_id} failed")
        if task:
            task.status = "FAILURE"
            task.error = str(e)
            db.commit()
        raise e
    finally:
        db.close()