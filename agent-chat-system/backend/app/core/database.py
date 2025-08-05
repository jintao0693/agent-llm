"""
数据库连接配置
"""

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
import redis
from typing import Generator

from app.core.config import settings

# 创建数据库引擎
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=300,
    pool_size=10,
    max_overflow=20,
    echo=settings.DEBUG,
)

# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 创建基础模型类
Base = declarative_base()

# Redis连接
redis_client = redis.from_url(
    settings.REDIS_URL,
    encoding="utf-8",
    decode_responses=True,
    socket_connect_timeout=5,
    socket_timeout=5,
    retry_on_timeout=True,
)


def get_db() -> Generator:
    """获取数据库会话"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_redis() -> redis.Redis:
    """获取Redis连接"""
    return redis_client


# 数据库初始化函数
def init_db() -> None:
    """初始化数据库"""
    # 导入所有模型以确保它们被注册到Base.metadata
    from app.models import user, conversation, message, mcp_config, mcp_tool, user_session
    
    # 创建所有表
    Base.metadata.create_all(bind=engine)


# 检查数据库连接
def check_db_connection() -> bool:
    """检查数据库连接是否正常"""
    try:
        with engine.connect() as connection:
            connection.execute("SELECT 1")
        return True
    except Exception as e:
        print(f"数据库连接失败: {e}")
        return False


# 检查Redis连接
def check_redis_connection() -> bool:
    """检查Redis连接是否正常"""
    try:
        redis_client.ping()
        return True
    except Exception as e:
        print(f"Redis连接失败: {e}")
        return False