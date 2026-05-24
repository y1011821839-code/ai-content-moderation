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

数据定义：同一接口返回不同状态的不同信息，靠 Optional 字段实现多态响应

尽管 httpx.Client 是同步阻塞的，但通过 asyncio.to_thread 将其调度到线程池中执行，可以让事件循环线程不被阻塞。主线程继续处理其他协程，线程池中的工作线程负责等待网络 I/O，从而实现异步服务器中的高并发 HTTP 调用，同时保留了 httpx 连接池复用、HTTP/2 等现代化特性
# 技术栈
Web 框架：FastAPI
异步任务：Celery
消息代理/结果后端/缓存：Redis
数据库：PostgreSQL + SQLAlchemy
模型：Hugging Face Transformers + PyTorch
容器化：Docker, Docker Compose

功能演示：https://www.bilibili.com/video/BV1Kz9KBbEct/