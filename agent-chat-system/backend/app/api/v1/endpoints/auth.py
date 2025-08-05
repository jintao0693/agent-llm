"""
认证相关API端点
"""

from datetime import timedelta
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    verify_password, 
    get_password_hash, 
    create_token_response,
    verify_token,
    generate_token_hash
)
from app.core.deps import get_current_user, require_rate_limit
from app.models.user import User
from app.models.user_session import UserSession
from app.schemas.auth import (
    LoginRequest, 
    RegisterRequest, 
    Token, 
    RefreshTokenRequest,
    LogoutRequest,
    UserLoginResponse,
    AuthResponse,
    VerifyTokenRequest,
    VerifyTokenResponse,
    ChangePasswordRequest
)
from app.schemas.user import User as UserSchema

router = APIRouter()
security = HTTPBearer()


@router.post("/register", response_model=AuthResponse, summary="用户注册")
async def register(
    request: Request,
    user_data: RegisterRequest,
    db: Session = Depends(get_db)
) -> Any:
    """
    用户注册
    
    - **username**: 用户名（3-50个字符，只能包含字母、数字、下划线和连字符）
    - **email**: 邮箱地址
    - **password**: 密码（至少8个字符，包含大小写字母和数字）
    - **full_name**: 全名（可选）
    """
    # 速率限制：每小时最多10次注册请求
    client_ip = request.client.host
    require_rate_limit(f"register:{client_ip}", limit=10, window=3600)
    
    # 检查用户名是否已存在
    existing_user = db.query(User).filter(User.username == user_data.username).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户名已存在"
        )
    
    # 检查邮箱是否已存在
    existing_email = db.query(User).filter(User.email == user_data.email).first()
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="邮箱已被注册"
        )
    
    # 创建新用户
    hashed_password = get_password_hash(user_data.password)
    new_user = User(
        username=user_data.username,
        email=user_data.email,
        password_hash=hashed_password,
        full_name=user_data.full_name,
        is_active=True
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    return AuthResponse(
        success=True,
        message="注册成功",
        data={"user_id": str(new_user.id)}
    )


@router.post("/login", response_model=UserLoginResponse, summary="用户登录")
async def login(
    request: Request,
    login_data: LoginRequest,
    db: Session = Depends(get_db)
) -> Any:
    """
    用户登录
    
    - **username**: 用户名或邮箱
    - **password**: 密码
    
    返回访问令牌和刷新令牌
    """
    # 速率限制：每小时最多20次登录请求
    client_ip = request.client.host
    require_rate_limit(f"login:{client_ip}", limit=20, window=3600)
    
    # 查找用户（支持用户名或邮箱登录）
    user = db.query(User).filter(
        (User.username == login_data.username) | (User.email == login_data.username)
    ).first()
    
    if not user or not verify_password(login_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户账户已被禁用"
        )
    
    # 创建令牌
    token_data = create_token_response(str(user.id), user.username)
    
    # 创建用户会话记录
    token_hash = generate_token_hash(token_data["access_token"])
    user_session = UserSession.create_session(
        user_id=user.id,
        token_hash=token_hash,
        expires_minutes=settings.JWT_EXPIRE_MINUTES,
        user_agent=request.headers.get("user-agent"),
        ip_address=client_ip
    )
    
    db.add(user_session)
    db.commit()
    
    return UserLoginResponse(
        user=user.to_dict(),
        token=Token(**token_data)
    )


@router.post("/refresh", response_model=Token, summary="刷新令牌")
async def refresh_token(
    refresh_data: RefreshTokenRequest,
    db: Session = Depends(get_db)
) -> Any:
    """
    使用刷新令牌获取新的访问令牌
    
    - **refresh_token**: 刷新令牌
    """
    try:
        payload = verify_token(refresh_data.refresh_token)
        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="无效的刷新令牌"
            )
        
        user_id = payload.get("sub")
        username = payload.get("username")
        
        if not user_id or not username:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="无效的令牌载荷"
            )
        
        # 验证用户是否存在且活跃
        user = db.query(User).filter(User.id == user_id).first()
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户不存在或已被禁用"
            )
        
        # 创建新的令牌
        token_data = create_token_response(user_id, username)
        return Token(**token_data)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="刷新令牌失败"
        )


@router.post("/logout", response_model=AuthResponse, summary="用户登出")
async def logout(
    logout_data: LogoutRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    用户登出，撤销当前会话
    
    - **refresh_token**: 刷新令牌（可选）
    """
    # 撤销用户的所有会话
    revoked_count = UserSession.revoke_user_sessions(db, current_user.id)
    
    return AuthResponse(
        success=True,
        message=f"登出成功，已撤销 {revoked_count} 个会话"
    )


@router.post("/verify-token", response_model=VerifyTokenResponse, summary="验证令牌")
async def verify_token_endpoint(
    token_data: VerifyTokenRequest,
    db: Session = Depends(get_db)
) -> Any:
    """
    验证访问令牌的有效性
    
    - **token**: 访问令牌
    """
    try:
        payload = verify_token(token_data.token)
        user_id = payload.get("sub")
        username = payload.get("username")
        expires_at = payload.get("exp")
        
        # 验证用户是否存在
        user = db.query(User).filter(User.id == user_id).first()
        if not user or not user.is_active:
            return VerifyTokenResponse(valid=False)
        
        return VerifyTokenResponse(
            valid=True,
            user_id=user_id,
            username=username,
            expires_at=str(expires_at) if expires_at else None
        )
        
    except Exception:
        return VerifyTokenResponse(valid=False)


@router.post("/change-password", response_model=AuthResponse, summary="修改密码")
async def change_password(
    password_data: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    修改用户密码
    
    - **current_password**: 当前密码
    - **new_password**: 新密码
    """
    # 验证当前密码
    if not verify_password(password_data.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="当前密码错误"
        )
    
    # 检查新密码是否与当前密码相同
    if verify_password(password_data.new_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="新密码不能与当前密码相同"
        )
    
    # 更新密码
    current_user.password_hash = get_password_hash(password_data.new_password)
    db.commit()
    
    # 撤销所有现有会话，强制重新登录
    UserSession.revoke_user_sessions(db, current_user.id)
    
    return AuthResponse(
        success=True,
        message="密码修改成功，请重新登录"
    )


@router.get("/me", response_model=UserSchema, summary="获取当前用户信息")
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    获取当前登录用户的信息
    """
    return current_user


@router.delete("/sessions", response_model=AuthResponse, summary="撤销所有会话")
async def revoke_all_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    撤销当前用户的所有会话
    """
    revoked_count = UserSession.revoke_user_sessions(db, current_user.id)
    
    return AuthResponse(
        success=True,
        message=f"已撤销 {revoked_count} 个会话"
    )


@router.post("/cleanup-sessions", response_model=AuthResponse, summary="清理过期会话")
async def cleanup_expired_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    清理过期的用户会话（仅超级用户可用）
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    
    cleaned_count = UserSession.cleanup_expired_sessions(db)
    
    return AuthResponse(
        success=True,
        message=f"已清理 {cleaned_count} 个过期会话"
    )