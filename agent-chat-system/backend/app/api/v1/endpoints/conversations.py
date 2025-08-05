"""
对话管理相关API端点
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
from app.schemas.conversation import (
    Conversation as ConversationSchema,
    ConversationCreate,
    ConversationUpdate,
    ConversationWithMessages,
    ConversationSummary,
    ConversationListResponse,
    ConversationStats,
    ConversationSearchRequest
)
from app.schemas.auth import AuthResponse

router = APIRouter()


@router.get("/", response_model=ConversationListResponse, summary="获取对话列表")
async def get_conversations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    pagination: dict = Depends(get_pagination_params),
    search: str = Query(None, description="搜索对话标题或描述"),
    is_archived: bool = Query(None, description="筛选归档状态")
) -> Any:
    """
    获取当前用户的对话列表
    
    - **search**: 搜索对话标题或描述
    - **is_archived**: 筛选归档状态
    - **page**: 页码
    - **size**: 每页数量
    """
    query = db.query(Conversation).filter(Conversation.user_id == current_user.id)
    
    # 搜索过滤
    if search:
        query = query.filter(
            or_(
                Conversation.title.ilike(f"%{search}%"),
                Conversation.description.ilike(f"%{search}%")
            )
        )
    
    # 归档状态过滤
    if is_archived is not None:
        query = query.filter(Conversation.is_archived == is_archived)
    
    # 总数统计
    total = query.count()
    
    # 分页查询，按更新时间倒序
    conversations = query.order_by(desc(Conversation.updated_at)).offset(
        pagination["offset"]
    ).limit(pagination["limit"]).all()
    
    # 转换为摘要格式
    conversation_summaries = []
    for conv in conversations:
        message_count = db.query(func.count(Message.id)).filter(
            Message.conversation_id == conv.id
        ).scalar() or 0
        
        last_message = db.query(Message).filter(
            Message.conversation_id == conv.id
        ).order_by(desc(Message.created_at)).first()
        
        summary = ConversationSummary(
            id=conv.id,
            title=conv.title,
            description=conv.description,
            message_count=message_count,
            last_message_at=last_message.created_at if last_message else conv.created_at,
            created_at=conv.created_at,
            is_archived=conv.is_archived
        )
        conversation_summaries.append(summary)
    
    # 计算总页数
    pages = (total + pagination["size"] - 1) // pagination["size"]
    
    return ConversationListResponse(
        conversations=conversation_summaries,
        total=total,
        page=pagination["page"],
        size=pagination["size"],
        pages=pages
    )


@router.post("/", response_model=ConversationSchema, summary="创建对话")
async def create_conversation(
    conversation_data: ConversationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    创建新对话
    
    - **title**: 对话标题
    - **description**: 对话描述（可选）
    - **metadata**: 元数据（可选）
    """
    new_conversation = Conversation(
        user_id=current_user.id,
        title=conversation_data.title,
        description=conversation_data.description,
        metadata=conversation_data.metadata or {},
        is_archived=conversation_data.is_archived
    )
    
    db.add(new_conversation)
    db.commit()
    db.refresh(new_conversation)
    
    return ConversationSchema.from_orm(new_conversation)


@router.get("/{conversation_id}", response_model=ConversationWithMessages, summary="获取对话详情")
async def get_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    获取指定对话的详细信息，包括所有消息
    
    - **conversation_id**: 对话ID
    """
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="对话不存在"
        )
    
    return ConversationWithMessages.from_orm(conversation)


@router.put("/{conversation_id}", response_model=ConversationSchema, summary="更新对话")
async def update_conversation(
    conversation_id: str,
    conversation_update: ConversationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    更新指定对话的信息
    
    - **conversation_id**: 对话ID
    - **title**: 对话标题（可选）
    - **description**: 对话描述（可选）
    - **is_archived**: 是否归档（可选）
    - **metadata**: 元数据（可选）
    """
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="对话不存在"
        )
    
    # 更新对话信息
    update_data = conversation_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(conversation, field, value)
    
    db.commit()
    db.refresh(conversation)
    
    return ConversationSchema.from_orm(conversation)


@router.delete("/{conversation_id}", response_model=AuthResponse, summary="删除对话")
async def delete_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    删除指定对话及其所有消息
    
    - **conversation_id**: 对话ID
    """
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="对话不存在"
        )
    
    db.delete(conversation)
    db.commit()
    
    return AuthResponse(
        success=True,
        message="对话删除成功"
    )


@router.post("/{conversation_id}/archive", response_model=AuthResponse, summary="归档对话")
async def archive_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    归档指定对话
    
    - **conversation_id**: 对话ID
    """
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="对话不存在"
        )
    
    conversation.is_archived = True
    db.commit()
    
    return AuthResponse(
        success=True,
        message="对话已归档"
    )


@router.post("/{conversation_id}/unarchive", response_model=AuthResponse, summary="取消归档对话")
async def unarchive_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    取消归档指定对话
    
    - **conversation_id**: 对话ID
    """
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="对话不存在"
        )
    
    conversation.is_archived = False
    db.commit()
    
    return AuthResponse(
        success=True,
        message="对话已取消归档"
    )


@router.get("/stats/overview", response_model=ConversationStats, summary="获取对话统计")
async def get_conversation_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    获取当前用户的对话统计信息
    """
    from datetime import datetime, timedelta
    
    now = datetime.utcnow()
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_ago = now - timedelta(days=7)
    month_ago = now - timedelta(days=30)
    
    # 对话统计
    total_conversations = db.query(func.count(Conversation.id)).filter(
        Conversation.user_id == current_user.id
    ).scalar() or 0
    
    active_conversations = db.query(func.count(Conversation.id)).filter(
        Conversation.user_id == current_user.id,
        Conversation.is_archived == False
    ).scalar() or 0
    
    archived_conversations = db.query(func.count(Conversation.id)).filter(
        Conversation.user_id == current_user.id,
        Conversation.is_archived == True
    ).scalar() or 0
    
    conversations_today = db.query(func.count(Conversation.id)).filter(
        Conversation.user_id == current_user.id,
        Conversation.created_at >= today
    ).scalar() or 0
    
    conversations_this_week = db.query(func.count(Conversation.id)).filter(
        Conversation.user_id == current_user.id,
        Conversation.created_at >= week_ago
    ).scalar() or 0
    
    conversations_this_month = db.query(func.count(Conversation.id)).filter(
        Conversation.user_id == current_user.id,
        Conversation.created_at >= month_ago
    ).scalar() or 0
    
    # 消息统计
    total_messages = db.query(func.count(Message.id)).join(Conversation).filter(
        Conversation.user_id == current_user.id
    ).scalar() or 0
    
    return ConversationStats(
        total_conversations=total_conversations,
        active_conversations=active_conversations,
        archived_conversations=archived_conversations,
        total_messages=total_messages,
        conversations_today=conversations_today,
        conversations_this_week=conversations_this_week,
        conversations_this_month=conversations_this_month
    )


@router.post("/search", response_model=ConversationListResponse, summary="搜索对话")
async def search_conversations(
    search_request: ConversationSearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    高级搜索对话
    
    - **query**: 搜索关键词
    - **is_archived**: 归档状态筛选
    - **start_date**: 开始日期
    - **end_date**: 结束日期
    - **page**: 页码
    - **size**: 每页数量
    """
    query = db.query(Conversation).filter(Conversation.user_id == current_user.id)
    
    # 关键词搜索
    if search_request.query:
        query = query.filter(
            or_(
                Conversation.title.ilike(f"%{search_request.query}%"),
                Conversation.description.ilike(f"%{search_request.query}%")
            )
        )
    
    # 归档状态过滤
    if search_request.is_archived is not None:
        query = query.filter(Conversation.is_archived == search_request.is_archived)
    
    # 日期范围过滤
    if search_request.start_date:
        query = query.filter(Conversation.created_at >= search_request.start_date)
    
    if search_request.end_date:
        query = query.filter(Conversation.created_at <= search_request.end_date)
    
    # 总数统计
    total = query.count()
    
    # 分页查询
    offset = (search_request.page - 1) * search_request.size
    conversations = query.order_by(desc(Conversation.updated_at)).offset(
        offset
    ).limit(search_request.size).all()
    
    # 转换为摘要格式
    conversation_summaries = []
    for conv in conversations:
        message_count = db.query(func.count(Message.id)).filter(
            Message.conversation_id == conv.id
        ).scalar() or 0
        
        last_message = db.query(Message).filter(
            Message.conversation_id == conv.id
        ).order_by(desc(Message.created_at)).first()
        
        summary = ConversationSummary(
            id=conv.id,
            title=conv.title,
            description=conv.description,
            message_count=message_count,
            last_message_at=last_message.created_at if last_message else conv.created_at,
            created_at=conv.created_at,
            is_archived=conv.is_archived
        )
        conversation_summaries.append(summary)
    
    # 计算总页数
    pages = (total + search_request.size - 1) // search_request.size
    
    return ConversationListResponse(
        conversations=conversation_summaries,
        total=total,
        page=search_request.page,
        size=search_request.size,
        pages=pages
    )