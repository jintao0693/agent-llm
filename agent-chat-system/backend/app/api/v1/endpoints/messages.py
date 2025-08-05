"""
消息管理相关API端点
"""

from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, or_

from app.core.database import get_db
from app.core.deps import get_current_user, get_pagination_params
from app.models.user import User
from app.models.conversation import Conversation
from app.models.message import Message
from app.schemas.message import (
    Message as MessageSchema,
    MessageCreate,
    MessageUpdate,
    MessageWithConversation,
    MessageListResponse,
    MessageSearchRequest,
    MessageStats
)
from app.schemas.auth import AuthResponse

router = APIRouter()


@router.get("/", response_model=MessageListResponse, summary="获取消息列表")
async def get_messages(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    pagination: dict = Depends(get_pagination_params),
    conversation_id: str = Query(None, description="对话ID筛选"),
    role: str = Query(None, description="角色筛选"),
    content_type: str = Query(None, description="内容类型筛选")
) -> Any:
    """
    获取当前用户的消息列表
    
    - **conversation_id**: 对话ID筛选
    - **role**: 角色筛选 (user, assistant, system)
    - **content_type**: 内容类型筛选 (text, image, file, code)
    - **page**: 页码
    - **size**: 每页数量
    """
    # 基础查询：只查询当前用户的消息
    query = db.query(Message).join(Conversation).filter(
        Conversation.user_id == current_user.id
    )
    
    # 对话ID过滤
    if conversation_id:
        # 验证对话是否属于当前用户
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id
        ).first()
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="对话不存在"
            )
        query = query.filter(Message.conversation_id == conversation_id)
    
    # 角色过滤
    if role:
        if role not in ['user', 'assistant', 'system']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的角色类型"
            )
        query = query.filter(Message.role == role)
    
    # 内容类型过滤
    if content_type:
        if content_type not in ['text', 'image', 'file', 'code']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的内容类型"
            )
        query = query.filter(Message.content_type == content_type)
    
    # 总数统计
    total = query.count()
    
    # 分页查询，按创建时间倒序
    messages = query.order_by(desc(Message.created_at)).offset(
        pagination["offset"]
    ).limit(pagination["limit"]).all()
    
    # 计算总页数
    pages = (total + pagination["size"] - 1) // pagination["size"]
    
    return MessageListResponse(
        messages=[MessageSchema.from_orm(msg) for msg in messages],
        total=total,
        page=pagination["page"],
        size=pagination["size"],
        pages=pages
    )


@router.post("/", response_model=MessageSchema, summary="创建消息")
async def create_message(
    message_data: MessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    创建新消息
    
    - **conversation_id**: 对话ID
    - **role**: 角色 (user, assistant, system)
    - **content**: 消息内容
    - **content_type**: 内容类型 (text, image, file, code)
    - **metadata**: 元数据（可选）
    - **token_count**: 令牌数量（可选）
    """
    # 验证对话是否属于当前用户
    conversation = db.query(Conversation).filter(
        Conversation.id == message_data.conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="对话不存在"
        )
    
    # 创建新消息
    new_message = Message(
        conversation_id=message_data.conversation_id,
        role=message_data.role,
        content=message_data.content,
        content_type=message_data.content_type,
        metadata=message_data.metadata or {},
        token_count=message_data.token_count
    )
    
    db.add(new_message)
    db.commit()
    db.refresh(new_message)
    
    return MessageSchema.from_orm(new_message)


@router.get("/{message_id}", response_model=MessageSchema, summary="获取消息详情")
async def get_message(
    message_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    获取指定消息的详细信息
    
    - **message_id**: 消息ID
    """
    message = db.query(Message).join(Conversation).filter(
        Message.id == message_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="消息不存在"
        )
    
    return MessageSchema.from_orm(message)


@router.put("/{message_id}", response_model=MessageSchema, summary="更新消息")
async def update_message(
    message_id: str,
    message_update: MessageUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    更新指定消息的信息
    
    - **message_id**: 消息ID
    - **content**: 消息内容（可选）
    - **content_type**: 内容类型（可选）
    - **metadata**: 元数据（可选）
    - **token_count**: 令牌数量（可选）
    """
    message = db.query(Message).join(Conversation).filter(
        Message.id == message_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="消息不存在"
        )
    
    # 只允许更新用户自己的消息
    if message.role != 'user':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只能编辑自己发送的消息"
        )
    
    # 更新消息信息
    update_data = message_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(message, field, value)
    
    db.commit()
    db.refresh(message)
    
    return MessageSchema.from_orm(message)


@router.delete("/{message_id}", response_model=AuthResponse, summary="删除消息")
async def delete_message(
    message_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    删除指定消息
    
    - **message_id**: 消息ID
    """
    message = db.query(Message).join(Conversation).filter(
        Message.id == message_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="消息不存在"
        )
    
    # 只允许删除用户自己的消息
    if message.role != 'user':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只能删除自己发送的消息"
        )
    
    db.delete(message)
    db.commit()
    
    return AuthResponse(
        success=True,
        message="消息删除成功"
    )


@router.get("/conversation/{conversation_id}", response_model=MessageListResponse, summary="获取对话消息")
async def get_conversation_messages(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    pagination: dict = Depends(get_pagination_params)
) -> Any:
    """
    获取指定对话的所有消息
    
    - **conversation_id**: 对话ID
    - **page**: 页码
    - **size**: 每页数量
    """
    # 验证对话是否属于当前用户
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="对话不存在"
        )
    
    # 查询对话消息
    query = db.query(Message).filter(Message.conversation_id == conversation_id)
    
    # 总数统计
    total = query.count()
    
    # 分页查询，按创建时间正序（对话消息按时间顺序显示）
    messages = query.order_by(Message.created_at).offset(
        pagination["offset"]
    ).limit(pagination["limit"]).all()
    
    # 计算总页数
    pages = (total + pagination["size"] - 1) // pagination["size"]
    
    return MessageListResponse(
        messages=[MessageSchema.from_orm(msg) for msg in messages],
        total=total,
        page=pagination["page"],
        size=pagination["size"],
        pages=pages
    )


@router.get("/stats/overview", response_model=MessageStats, summary="获取消息统计")
async def get_message_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    获取当前用户的消息统计信息
    """
    from datetime import datetime, timedelta
    
    now = datetime.utcnow()
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_ago = now - timedelta(days=7)
    month_ago = now - timedelta(days=30)
    
    # 基础查询
    base_query = db.query(Message).join(Conversation).filter(
        Conversation.user_id == current_user.id
    )
    
    # 总消息数
    total_messages = base_query.count()
    
    # 按角色统计
    user_messages = base_query.filter(Message.role == 'user').count()
    assistant_messages = base_query.filter(Message.role == 'assistant').count()
    system_messages = base_query.filter(Message.role == 'system').count()
    
    # 总令牌数
    total_tokens = base_query.with_entities(func.sum(Message.token_count)).scalar() or 0
    
    # 时间段统计
    messages_today = base_query.filter(Message.created_at >= today).count()
    messages_this_week = base_query.filter(Message.created_at >= week_ago).count()
    messages_this_month = base_query.filter(Message.created_at >= month_ago).count()
    
    # 平均消息长度
    avg_length_result = base_query.with_entities(func.avg(func.length(Message.content))).scalar()
    avg_message_length = float(avg_length_result) if avg_length_result else 0.0
    
    return MessageStats(
        total_messages=total_messages,
        user_messages=user_messages,
        assistant_messages=assistant_messages,
        system_messages=system_messages,
        total_tokens=int(total_tokens),
        messages_today=messages_today,
        messages_this_week=messages_this_week,
        messages_this_month=messages_this_month,
        avg_message_length=round(avg_message_length, 2)
    )


@router.post("/search", response_model=MessageListResponse, summary="搜索消息")
async def search_messages(
    search_request: MessageSearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    高级搜索消息
    
    - **query**: 搜索关键词
    - **conversation_id**: 对话ID筛选
    - **role**: 角色筛选
    - **content_type**: 内容类型筛选
    - **start_date**: 开始日期
    - **end_date**: 结束日期
    - **page**: 页码
    - **size**: 每页数量
    """
    # 基础查询：只查询当前用户的消息
    query = db.query(Message).join(Conversation).filter(
        Conversation.user_id == current_user.id
    )
    
    # 关键词搜索
    if search_request.query:
        query = query.filter(Message.content.ilike(f"%{search_request.query}%"))
    
    # 对话ID过滤
    if search_request.conversation_id:
        # 验证对话是否属于当前用户
        conversation = db.query(Conversation).filter(
            Conversation.id == search_request.conversation_id,
            Conversation.user_id == current_user.id
        ).first()
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="对话不存在"
            )
        query = query.filter(Message.conversation_id == search_request.conversation_id)
    
    # 角色过滤
    if search_request.role:
        query = query.filter(Message.role == search_request.role)
    
    # 内容类型过滤
    if search_request.content_type:
        query = query.filter(Message.content_type == search_request.content_type)
    
    # 日期范围过滤
    if search_request.start_date:
        query = query.filter(Message.created_at >= search_request.start_date)
    
    if search_request.end_date:
        query = query.filter(Message.created_at <= search_request.end_date)
    
    # 总数统计
    total = query.count()
    
    # 分页查询
    offset = (search_request.page - 1) * search_request.size
    messages = query.order_by(desc(Message.created_at)).offset(
        offset
    ).limit(search_request.size).all()
    
    # 计算总页数
    pages = (total + search_request.size - 1) // search_request.size
    
    return MessageListResponse(
        messages=[MessageSchema.from_orm(msg) for msg in messages],
        total=total,
        page=search_request.page,
        size=search_request.size,
        pages=pages
    )


@router.delete("/conversation/{conversation_id}", response_model=AuthResponse, summary="删除对话所有消息")
async def delete_conversation_messages(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    删除指定对话的所有消息
    
    - **conversation_id**: 对话ID
    """
    # 验证对话是否属于当前用户
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="对话不存在"
        )
    
    # 删除对话的所有消息
    deleted_count = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).delete()
    
    db.commit()
    
    return AuthResponse(
        success=True,
        message=f"已删除 {deleted_count} 条消息"
    )