"""
用户管理相关API端点
"""

from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from app.core.database import get_db
from app.core.deps import (
    get_current_user, 
    get_current_superuser,
    get_pagination_params
)
from app.models.user import User
from app.models.conversation import Conversation
from app.models.message import Message
from app.schemas.user import (
    User as UserSchema,
    UserCreate,
    UserUpdate,
    UserProfile,
    UserStats,
    UserListResponse,
    ChangePasswordRequest
)
from app.schemas.auth import AuthResponse
from app.core.security import get_password_hash, verify_password

router = APIRouter()


@router.get("/me", response_model=UserProfile, summary="获取当前用户资料")
async def get_current_user_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    获取当前登录用户的详细资料
    """
    # 获取用户对话统计
    conversation_count = db.query(func.count(Conversation.id)).filter(
        Conversation.user_id == current_user.id
    ).scalar() or 0
    
    user_profile = UserProfile(
        id=current_user.id,
        username=current_user.username,
        email=current_user.email,
        full_name=current_user.full_name,
        avatar_url=current_user.avatar_url,
        is_active=current_user.is_active,
        created_at=current_user.created_at,
        conversation_count=conversation_count
    )
    
    return user_profile


@router.put("/me", response_model=UserProfile, summary="更新当前用户资料")
async def update_current_user_profile(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    更新当前登录用户的资料
    
    - **username**: 用户名（可选）
    - **email**: 邮箱（可选）
    - **full_name**: 全名（可选）
    - **avatar_url**: 头像URL（可选）
    """
    # 检查用户名是否已被其他用户使用
    if user_update.username and user_update.username != current_user.username:
        existing_user = db.query(User).filter(
            User.username == user_update.username,
            User.id != current_user.id
        ).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="用户名已被使用"
            )
    
    # 检查邮箱是否已被其他用户使用
    if user_update.email and user_update.email != current_user.email:
        existing_email = db.query(User).filter(
            User.email == user_update.email,
            User.id != current_user.id
        ).first()
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="邮箱已被使用"
            )
    
    # 更新用户信息
    update_data = user_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(current_user, field, value)
    
    db.commit()
    db.refresh(current_user)
    
    # 获取更新后的用户资料
    conversation_count = db.query(func.count(Conversation.id)).filter(
        Conversation.user_id == current_user.id
    ).scalar() or 0
    
    return UserProfile(
        id=current_user.id,
        username=current_user.username,
        email=current_user.email,
        full_name=current_user.full_name,
        avatar_url=current_user.avatar_url,
        is_active=current_user.is_active,
        created_at=current_user.created_at,
        conversation_count=conversation_count
    )


@router.get("/me/stats", response_model=UserStats, summary="获取当前用户统计")
async def get_current_user_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    获取当前用户的统计信息
    """
    from datetime import datetime, timedelta
    
    now = datetime.utcnow()
    week_ago = now - timedelta(days=7)
    month_ago = now - timedelta(days=30)
    
    # 对话统计
    total_conversations = db.query(func.count(Conversation.id)).filter(
        Conversation.user_id == current_user.id
    ).scalar() or 0
    
    conversations_last_7_days = db.query(func.count(Conversation.id)).filter(
        Conversation.user_id == current_user.id,
        Conversation.created_at >= week_ago
    ).scalar() or 0
    
    conversations_last_30_days = db.query(func.count(Conversation.id)).filter(
        Conversation.user_id == current_user.id,
        Conversation.created_at >= month_ago
    ).scalar() or 0
    
    # 消息统计
    total_messages = db.query(func.count(Message.id)).join(Conversation).filter(
        Conversation.user_id == current_user.id
    ).scalar() or 0
    
    # 最后一次对话时间
    last_conversation = db.query(Conversation).filter(
        Conversation.user_id == current_user.id
    ).order_by(desc(Conversation.updated_at)).first()
    
    last_conversation_at = last_conversation.updated_at if last_conversation else None
    
    return UserStats(
        total_conversations=total_conversations,
        total_messages=total_messages,
        conversations_last_7_days=conversations_last_7_days,
        conversations_last_30_days=conversations_last_30_days,
        last_conversation_at=last_conversation_at
    )


@router.get("/", response_model=UserListResponse, summary="获取用户列表")
async def get_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
    pagination: dict = Depends(get_pagination_params),
    search: str = Query(None, description="搜索用户名或邮箱"),
    is_active: bool = Query(None, description="筛选活跃状态")
) -> Any:
    """
    获取用户列表（仅超级用户可用）
    
    - **search**: 搜索用户名或邮箱
    - **is_active**: 筛选活跃状态
    - **page**: 页码
    - **size**: 每页数量
    """
    query = db.query(User)
    
    # 搜索过滤
    if search:
        query = query.filter(
            (User.username.ilike(f"%{search}%")) |
            (User.email.ilike(f"%{search}%")) |
            (User.full_name.ilike(f"%{search}%"))
        )
    
    # 活跃状态过滤
    if is_active is not None:
        query = query.filter(User.is_active == is_active)
    
    # 总数统计
    total = query.count()
    
    # 分页查询
    users = query.order_by(desc(User.created_at)).offset(
        pagination["offset"]
    ).limit(pagination["limit"]).all()
    
    # 计算总页数
    pages = (total + pagination["size"] - 1) // pagination["size"]
    
    return UserListResponse(
        users=[UserSchema.from_orm(user) for user in users],
        total=total,
        page=pagination["page"],
        size=pagination["size"],
        pages=pages
    )


@router.get("/{user_id}", response_model=UserProfile, summary="获取指定用户信息")
async def get_user_by_id(
    user_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
) -> Any:
    """
    获取指定用户的信息（仅超级用户可用）
    
    - **user_id**: 用户ID
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    # 获取用户对话统计
    conversation_count = db.query(func.count(Conversation.id)).filter(
        Conversation.user_id == user.id
    ).scalar() or 0
    
    return UserProfile(
        id=user.id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        avatar_url=user.avatar_url,
        is_active=user.is_active,
        created_at=user.created_at,
        conversation_count=conversation_count
    )


@router.post("/", response_model=UserSchema, summary="创建用户")
async def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
) -> Any:
    """
    创建新用户（仅超级用户可用）
    
    - **username**: 用户名
    - **email**: 邮箱
    - **password**: 密码
    - **full_name**: 全名（可选）
    - **avatar_url**: 头像URL（可选）
    - **is_active**: 是否激活（默认true）
    """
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
        avatar_url=user_data.avatar_url,
        is_active=user_data.is_active
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    return UserSchema.from_orm(new_user)


@router.put("/{user_id}", response_model=UserSchema, summary="更新用户信息")
async def update_user(
    user_id: str,
    user_update: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
) -> Any:
    """
    更新指定用户的信息（仅超级用户可用）
    
    - **user_id**: 用户ID
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    # 检查用户名是否已被其他用户使用
    if user_update.username and user_update.username != user.username:
        existing_user = db.query(User).filter(
            User.username == user_update.username,
            User.id != user.id
        ).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="用户名已被使用"
            )
    
    # 检查邮箱是否已被其他用户使用
    if user_update.email and user_update.email != user.email:
        existing_email = db.query(User).filter(
            User.email == user_update.email,
            User.id != user.id
        ).first()
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="邮箱已被使用"
            )
    
    # 更新用户信息
    update_data = user_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(user, field, value)
    
    db.commit()
    db.refresh(user)
    
    return UserSchema.from_orm(user)


@router.delete("/{user_id}", response_model=AuthResponse, summary="删除用户")
async def delete_user(
    user_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
) -> Any:
    """
    删除指定用户（仅超级用户可用）
    
    - **user_id**: 用户ID
    """
    if str(current_user.id) == user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不能删除自己的账户"
        )
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    db.delete(user)
    db.commit()
    
    return AuthResponse(
        success=True,
        message="用户删除成功"
    )


@router.post("/{user_id}/toggle-active", response_model=AuthResponse, summary="切换用户激活状态")
async def toggle_user_active(
    user_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
) -> Any:
    """
    切换指定用户的激活状态（仅超级用户可用）
    
    - **user_id**: 用户ID
    """
    if str(current_user.id) == user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不能修改自己的激活状态"
        )
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    user.is_active = not user.is_active
    db.commit()
    
    status_text = "激活" if user.is_active else "禁用"
    return AuthResponse(
        success=True,
        message=f"用户已{status_text}"
    )