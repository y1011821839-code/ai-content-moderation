# AI Content Moderation API
一个基于 FastAPI 和 Hugging Face Transformers 的文本内容审核系统， 支持实时审核和异步任务处理。
使用 Celery 进行任务队列管理，PostgreSQL 存储任务记录，Redis 同时作为消息代理、结果后端和结果缓存。

# 功能特性
同步接口：单条文本实时审核，返回违规判定及概率
异步接口：提交批量任务，返回 `task_id`，可轮询查询结果
结果缓存：相同文本的审核结果自动缓存至 Redis（默认 24 小时），大幅降低重复计算开销
分布式任务处理：Celery 工作进程可水平扩展，处理大量审核请求
持久化存储：使用 PostgreSQL 存储任务状态和结果
结构化日志：以 JSON 格式输出日志，便于集成日志系统
容器化部署：提供完整的 Docker Compose 编排，一键启动所有服务

# 技术栈
Web 框架：FastAPI
异步任务：Celery
消息代理/结果后端/缓存：Redis
数据库：PostgreSQL + SQLAlchemy
模型：Hugging Face Transformers + PyTorch
容器化：Docker, Docker Compose

功能演示：https://www.bilibili.com/video/BV1Kz9KBbEct/