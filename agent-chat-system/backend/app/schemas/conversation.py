"""
对话相关的Pydantic模式
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, validator
from datetime import datetime
import uuid


class ConversationBase(BaseModel):
    """对话基础模式"""
    title: str
    description: Optional[str] = None
    is_archived: bool = False
    metadata: Optional[Dict[str, Any]] = {}

    @validator('title')
    def validate_title(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('对话标题不能为空')
        if len(v) > 200:
            raise ValueError('对话标题长度不能超过200个字符')
        return v.strip()


class ConversationCreate(ConversationBase):
    """创建对话模式"""
    pass


class ConversationUpdate(BaseModel):
    """更新对话模式"""
    title: Optional[str] = None
    description: Optional[str] = None
    is_archived: Optional[bool] = None
    metadata: Optional[Dict[str, Any]] = None

    @validator('title')
    def validate_title(cls, v):
        if v is not None:
            if not v or len(v.strip()) == 0:
                raise ValueError('对话标题不能为空')
            if len(v) > 200:
                raise ValueError('对话标题长度不能超过200个字符')
            return v.strip()
        return v


class ConversationInDBBase(ConversationBase):
    """数据库中的对话基础模式"""
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True


class Conversation(ConversationInDBBase):
    """对话响应模式"""
    message_count: Optional[int] = 0
    last_message_at: Optional[datetime] = None


class ConversationWithMessages(Conversation):
    """包含消息的对话模式"""
    messages: List['Message'] = []

    class Config:
        orm_mode = True


class ConversationSummary(BaseModel):
    """对话摘要模式"""
    id: uuid.UUID
    title: str
    description: Optional[str] = None
    message_count: int
    last_message_at: Optional[datetime] = None
    created_at: datetime
    is_archived: bool = False

    class Config:
        orm_mode = True


class ConversationListResponse(BaseModel):
    """对话列表响应模式"""
    conversations: List[ConversationSummary]
    total: int
    page: int
    size: int
    pages: int


class ConversationStats(BaseModel):
    """对话统计模式"""
    total_conversations: int = 0
    active_conversations: int = 0
    archived_conversations: int = 0
    total_messages: int = 0
    conversations_today: int = 0
    conversations_this_week: int = 0
    conversations_this_month: int = 0


class ConversationSearchRequest(BaseModel):
    """对话搜索请求模式"""
    query: Optional[str] = None
    is_archived: Optional[bool] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    page: int = 1
    size: int = 20

    @validator('page')
    def validate_page(cls, v):
        if v < 1:
            return 1
        return v

    @validator('size')
    def validate_size(cls, v):
        if v < 1:
            return 20
        if v > 100:
            return 100
        return v


class ConversationExportRequest(BaseModel):
    """对话导出请求模式"""
    conversation_ids: List[uuid.UUID]
    format: str = "json"  # json, csv, txt
    include_metadata: bool = True

    @validator('format')
    def validate_format(cls, v):
        if v not in ['json', 'csv', 'txt']:
            raise ValueError('导出格式必须是 json、csv 或 txt')
        return v

    @validator('conversation_ids')
    def validate_conversation_ids(cls, v):
        if not v:
            raise ValueError('必须选择至少一个对话')
        if len(v) > 100:
            raise ValueError('一次最多只能导出100个对话')
        return v


# 避免循环导入，在文件末尾导入Message
from app.schemas.message import Message
ConversationWithMessages.update_forward_refs()