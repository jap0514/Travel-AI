# app/config/settings.py
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


class Settings:   # 将配置封装成一个类，便于统一管理和引用。
    # RocketMQ
    NAMESRV_ADDR: str = os.getenv("ROCKETMQ_NAMESRV", "localhost:9876")
    SUBMIT_TOPIC: str = os.getenv("ROCKETMQ_SUBMIT_TOPIC", "travel-task-submit")
    # RESULT_TOPIC: str = os.getenv("ROCKETMQ_RESULT_TOPIC", "travel-task-result")
    CONSUMER_GROUP: str = os.getenv("ROCKETMQ_CONSUMER_GROUP", "travel-task-python-consumer-group")
    PRODUCER_GROUP: str = os.getenv("ROCKETMQ_PRODUCER_GROUP", "travel-task-python-producer-group")

    # 新的和Rocketmq连接的Topic和tag
    CONTENT_TOPIC: str=os.getenv("CONTENT_TOPIC", "travel-content-exchange")
    TASK_TOPIC:str=os.getenv("TASK_TOPIC", "travel-task-exchange")
    RESULT_TOPIC:str=os.getenv("RESULT_TOPIC", "travel-result-exchange")


    # MQ Tag

    # 对标Java那边生产者的tag
    SUBMIT_TAG: str = "content-submit"
    # RESULT_TAG: str = "task-result"

    CONTENT_TAG: str="content-exchange"
    TASK_TAG:str="task-exchange"
    RESULT_TAG:str="result-exchange"

    # 签名密钥
    SIGN_SECRET: str = os.getenv("MQ_SIGN_SECRET", "")
    SIGN_KEY_JAVA: str = os.getenv("SIGN_KEY_JAVA", "")
    SIGN_KEY_PYTHON: str = os.getenv("SIGN_KEY_PYTHON", "")

    # AI模型
    AI_API_URL: str = os.getenv("AI_MODEL_API_URL", "")
    AI_API_KEY: str = os.getenv("AI_MODEL_API_KEY", "")
    AI_MODEL_NAME: str = os.getenv("AI_MODEL_NAME", "deepseek-r1:1.5b")
    AI_MAX_OUTPUT_TOKENS: int = int(os.getenv("AI_MAX_OUTPUT_TOKENS", "4096"))
    PLANNING_MAX_ITERATIONS: int = int(os.getenv("PLANNING_MAX_ITERATIONS", "2"))
    PLANNER_RESEARCH_MAX_CHARS: int = int(os.getenv("PLANNER_RESEARCH_MAX_CHARS", "14000"))
    CRITIC_ACCEPT_SCORE: float = float(os.getenv("CRITIC_ACCEPT_SCORE", "78"))

    # 日志级别
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # Redis 配置
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    REDIS_SESSION_TTL: int = int(os.getenv("REDIS_SESSION_TTL", 86400))  # 24小时
    FLOW_STATE_TTL: int = int(os.getenv("FLOW_STATE_TTL", 3600))  # flow state 过期时间：1小时

    # Java 酒店服务 API 地址
    JAVA_API_BASE_URL: str = os.getenv("JAVA_API_BASE_URL", "http://localhost:9999")

    # Qdrant
    QDRANT_HOST: str = os.getenv("QDRANT_HOST", "localhost")
    QDRANT_PORT: int = int(os.getenv("QDRANT_PORT", "6333"))
    QDRANT_CLIENT_TARGET_VERSION: str = os.getenv(
        "QDRANT_CLIENT_TARGET_VERSION",
        "1.13.2",
    )

    # RAG reranking
    RAG_EMBEDDING_MODEL: str = os.getenv(
        "RAG_EMBEDDING_MODEL",
        "paraphrase-multilingual-MiniLM-L12-v2",
    )
    RAG_RERANK_MODEL: str = os.getenv(
        "RAG_RERANK_MODEL",
        "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1",
    )
    RAG_RERANK_ENABLED: bool = os.getenv("RAG_RERANK_ENABLED", "false").lower() in {
        "1",
        "true",
        "yes",
        "on",
    }

    # Mem0 配置 - 适配通义千问 Dashscope（已修复字段问题）
    MEM0_CONFIG: dict = {
        "vector_store": {
            "provider": "qdrant",
            "config": {
                "path": os.getenv("MEM0_QDRANT_PATH", str(BASE_DIR / "mem0_qdrant_db")),
                "collection_name": "travel_memories",
                "on_disk": True,
                "embedding_model_dims": 768
            }
        },
        "embedder": {
            "provider": "ollama",
            "config": {
                "model": "nomic-embed-text",
                "api_key": os.getenv("LOCAL_AI_MODEL_API_KEY"),
                "ollama_base_url": os.getenv("LOCAL_AI_MODEL_API_URL", "").rstrip("/v1").rstrip("/")
            }
        },
        "llm": {
            "provider": "openai",
            "config": {
                "model": AI_MODEL_NAME,
                "api_key": os.getenv("AI_MODEL_API_KEY"),
                "openai_base_url": os.getenv("AI_MODEL_API_URL"),
                "temperature": 0.7
            }
        }
    }

    # 心知天气配置
    XINZHI_WEATHER_API_KEY: str = os.getenv("XINZHI_WEATHER_API_KEY", "")
    XINZHI_WEATHER_BASE_URL: str = "https://api.seniverse.com/v3/weather"

    # 高德地图
    GAODE_MAP_API_KEY: str = os.getenv("GAODE_MAP_API_KEY", "")

    # MCP 工具服务器（可选）
    MCP_SESSION_CONCURRENCY: int = int(os.getenv("MCP_SESSION_CONCURRENCY", "4"))
    MCP_SERVERS: dict = {
        "travel_tools": {
            "transport": "sse",
            "url": os.getenv("TRAVEL_MCP_URL", "http://localhost:9997/sse")
        },
        "qdrant_rag": {  # 新增
            "transport": "sse",
            "url": os.getenv("QDRANT_RAG_MCP_URL", "http://localhost:9996/sse")
        }
    }


settings = Settings()
# 实例化 Settings 类，得到一个全局可用的 settings 对象。
#
# 其他模块可以直接 from config.settings import settings 来获取配置。
