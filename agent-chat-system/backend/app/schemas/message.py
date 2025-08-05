"""
消息相关的Pydantic模式
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, validator
from datetime import datetime
import uuid


class MessageBase(BaseModel):
    """消息基础模式"""
    role: str
    content: str
    content_type: str = "text"
    metadata: Optional[Dict[str, Any]] = {}
    token_count: int = 0

    @validator('role')
    def validate_role(cls, v):
        if v not in ['user', 'assistant', 'system']:
            raise ValueError('角色必须是 user、assistant 或 system')
        return v

    @validator('content')
    def validate_content(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('消息内容不能为空')
        if len(v) > 50000:
            raise ValueError('消息内容长度不能超过50000个字符')
        return v.strip()

    @validator('content_type')
    def validate_content_type(cls, v):
        if v not in ['text', 'image', 'file', 'code']:
            raise ValueError('内容类型必须是 text、image、file 或 code')
        return v

    @validator('token_count')
    def validate_token_count(cls, v):
        if v < 0:
            return 0
        return v


class MessageCreate(MessageBase):
    """创建消息模式"""
    conversation_id: uuid.UUID


class MessageUpdate(BaseModel):
    """更新消息模式"""
    content: Optional[str] = None
    content_type: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    token_count: Optional[int] = None

    @validator('content')
    def validate_content(cls, v):
        if v is not None:
            if not v or len(v.strip()) == 0:
                raise ValueError('消息内容不能为空')
            if len(v) > 50000:
                raise ValueError('消息内容长度不能超过50000个字符')
            return v.strip()
        return v

    @validator('content_type')
    def validate_content_type(cls, v):
        if v is not None and v not in ['text', 'image', 'file', 'code']:
            raise ValueError('内容类型必须是 text、image、file 或 code')
        return v

    @validator('token_count')
    def validate_token_count(cls, v):
        if v is not None and v < 0:
            return 0
        return v


class MessageInDBBase(MessageBase):
    """数据库中的消息基础模式"""
    id: uuid.UUID
    conversation_id: uuid.UUID
    created_at: datetime

    class Config:
        orm_mode = True


class Message(MessageInDBBase):
    """消息响应模式"""
    pass


class MessageWithConversation(Message):
    """包含对话信息的消息模式"""
    conversation_title: Optional[str] = None

    class Config:
        orm_mode = True


class MessageListResponse(BaseModel):
    """消息列表响应模式"""
    messages: List[Message]
    total: int
    page: int
    size: int
    pages: int


class MessageSearchRequest(BaseModel):
    """消息搜索请求模式"""
    query: Optional[str] = None
    conversation_id: Optional[uuid.UUID] = None
    role: Optional[str] = None
    content_type: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    page: int = 1
    size: int = 20

    @validator('role')
    def validate_role(cls, v):
        if v is not None and v not in ['user', 'assistant', 'system']:
            raise ValueError('角色必须是 user、assistant 或 system')
        return v

    @validator('content_type')
    def validate_content_type(cls, v):
        if v is not None and v not in ['text', 'image', 'file', 'code']:
            raise ValueError('内容类型必须是 text、image、file 或 code')
        return v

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


class MessageStats(BaseModel):
    """消息统计模式"""
    total_messages: int = 0
    user_messages: int = 0
    assistant_messages: int = 0
    system_messages: int = 0
    total_tokens: int = 0
    messages_today: int = 0
    messages_this_week: int = 0
    messages_this_month: int = 0
    avg_message_length: float = 0.0


class ChatRequest(BaseModel):
    """聊天请求模式"""
    message: str
    conversation_id: Optional[uuid.UUID] = None
    stream: bool = False
    model_config: Optional[Dict[str, Any]] = None

    @validator('message')
    def validate_message(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('消息内容不能为空')
        if len(v) > 10000:
            raise ValueError('消息内容长度不能超过10000个字符')
        return v.strip()


class ChatResponse(BaseModel):
    """聊天响应模式"""
    message: Message
    conversation_id: uuid.UUID
    total_tokens: int = 0
    response_time: float = 0.0


class StreamChatResponse(BaseModel):
    """流式聊天响应模式"""
    type: str  # "start", "content", "end", "error"
    content: Optional[str] = None
    message_id: Optional[uuid.UUID] = None
    conversation_id: Optional[uuid.UUID] = None
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

    @validator('type')
    def validate_type(cls, v):
        if v not in ['start', 'content', 'end', 'error']:
            raise ValueError('类型必须是 start、content、end 或 error')
        return v


class MessageBatchRequest(BaseModel):
    """批量消息请求模式"""
    messages: List[MessageCreate]

    @validator('messages')
    def validate_messages(cls, v):
        if not v:
            raise ValueError('消息列表不能为空')
        if len(v) > 100:
            raise ValueError('一次最多只能创建100条消息')
        return v


class MessageExportRequest(BaseModel):
    """消息导出请求模式"""
    conversation_id: uuid.UUID
    format: str = "json"  # json, csv, txt
    include_metadata: bool = True
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

    @validator('format')
    def validate_format(cls, v):
        if v not in ['json', 'csv', 'txt']:
            raise ValueError('导出格式必须是 json、csv 或 txt')
        return v