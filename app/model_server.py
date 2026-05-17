import logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from transformers import pipeline
from app.config import settings

logger = logging.getLogger(__name__)

# 全局变量，服务启动时加载一次
classifier = None

#启动时加载模型
def load_model():
    global classifier
    logger.info("Loading model: %s", settings.MODEL_NAME)
    classifier = pipeline(
        "text-classification",
        model=settings.MODEL_NAME,
        top_k=settings.TOP_K
    )
    logger.info("Model loaded successfully.")


# FastAPI 应用
app = FastAPI(title="Model Inference Service")


@app.on_event("startup")
async def startup_event():
    load_model()


class InferenceRequest(BaseModel):
    text: str


class InferenceResponse(BaseModel):
    predictions: list[dict]

@app.post("/predict", response_model=InferenceResponse)
async def predict(request: InferenceRequest):
#模型推理接口
    if classifier is None:
        raise HTTPException(status_code=503, detail="Model not loaded yet")

    # 模型推理
    predictions = classifier(request.text)

    # 返回原始预测结果
    result = predictions[0] if isinstance(predictions, list) else predictions

    return InferenceResponse(predictions=result)


@app.get("/health")
async def health():
    #健康检查
    if classifier is None:
        return {"status": "loading"}
    return {"status": "ok", "model": settings.MODEL_NAME}