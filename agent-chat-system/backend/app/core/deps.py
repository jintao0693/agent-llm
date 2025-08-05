"""
FastAPI依赖项
"""

from typing import Generator, Optional
from fastapi import Depends, HTTPException, status, Header
from sqlalchemy.orm import Session
from jose import JWTError

from app.core.database import get_db, get_redis
from app.core.security import verify_token, extract_token_from_header
from app.models.user import User
from app.models.user_session import UserSession
import redis


def get_current_user(
    db: Session = Depends(get_db),
    authorization: Optional[str] = Header(None)
) -> User:
    """获取当前用户"""
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="缺少授权头",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    try:
        token = extract_token_from_header(authorization)
        payload = verify_token(token)
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="无效的令牌载荷",
                headers={"WWW-Authenticate": "Bearer"},
            )
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的令牌",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户不存在",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户账户已被禁用"
        )
    
    return user


def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """获取当前活跃用户"""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户账户已被禁用"
        )
    return current_user


def get_current_superuser(
    current_user: User = Depends(get_current_user),
) -> User:
    """获取当前超级用户"""
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    return current_user


def get_optional_current_user(
    db: Session = Depends(get_db),
    authorization: Optional[str] = Header(None)
) -> Optional[User]:
    """获取可选的当前用户（用于可选认证的端点）"""
    if not authorization:
        return None
    
    try:
        token = extract_token_from_header(authorization)
        payload = verify_token(token)
        user_id: str = payload.get("sub")
        if user_id is None:
            return None
        
        user = db.query(User).filter(User.id == user_id).first()
        if user and user.is_active:
            return user
    except (JWTError, HTTPException):
        pass
    
    return None


def validate_user_session(
    db: Session = Depends(get_db),
    authorization: Optional[str] = Header(None)
) -> UserSession:
    """验证用户会话"""
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="缺少授权头",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = extract_token_from_header(authorization)
    payload = verify_token(token)
    user_id: str = payload.get("sub")
    
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的令牌载荷",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # 查找有效的用户会话
    session = db.query(UserSession).filter(
        UserSession.user_id == user_id,
        UserSession.is_revoked == False
    ).first()
    
    if not session or not session.is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="会话已过期或无效",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return session


def get_redis_client() -> redis.Redis:
    """获取Redis客户端"""
    return get_redis()


def check_rate_limit(
    key: str,
    limit: int = 100,
    window: int = 3600,
    redis_client: redis.Redis = Depends(get_redis_client)
) -> bool:
    """检查速率限制"""
    try:
        current = redis_client.get(key)
        if current is None:
            redis_client.setex(key, window, 1)
            return True
        
        if int(current) >= limit:
            return False
        
        redis_client.incr(key)
        return True
    except Exception:
        # Redis连接失败时允许请求通过
        return True


def require_rate_limit(
    key: str,
    limit: int = 100,
    window: int = 3600,
    redis_client: redis.Redis = Depends(get_redis_client)
):
    """强制速率限制依赖项"""
    if not check_rate_limit(key, limit, window, redis_client):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="请求过于频繁，请稍后再试"
        )


def get_pagination_params(
    page: int = 1,
    size: int = 20,
    max_size: int = 100
) -> dict:
    """获取分页参数"""
    if page < 1:
        page = 1
    if size < 1:
        size = 20
    if size > max_size:
        size = max_size
    
    offset = (page - 1) * size
    return {
        "page": page,
        "size": size,
        "offset": offset,
        "limit": size
    }