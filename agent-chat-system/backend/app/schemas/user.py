"""
用户相关的Pydantic模式
"""

from typing import Optional
from pydantic import BaseModel, EmailStr, validator
from datetime import datetime
import uuid


class UserBase(BaseModel):
    """用户基础模式"""
    username: str
    email: EmailStr
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None
    is_active: bool = True

    @validator('username')
    def validate_username(cls, v):
        if len(v) < 3 or len(v) > 50:
            raise ValueError('用户名长度必须在3-50个字符之间')
        if not v.replace('_', '').replace('-', '').isalnum():
            raise ValueError('用户名只能包含字母、数字、下划线和连字符')
        return v


class UserCreate(UserBase):
    """创建用户模式"""
    password: str

    @validator('password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('密码长度至少8个字符')
        if not any(c.isupper() for c in v):
            raise ValueError('密码必须包含至少一个大写字母')
        if not any(c.islower() for c in v):
            raise ValueError('密码必须包含至少一个小写字母')
        if not any(c.isdigit() for c in v):
            raise ValueError('密码必须包含至少一个数字')
        return v


class UserUpdate(BaseModel):
    """更新用户模式"""
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None
    is_active: Optional[bool] = None

    @validator('username')
    def validate_username(cls, v):
        if v is not None:
            if len(v) < 3 or len(v) > 50:
                raise ValueError('用户名长度必须在3-50个字符之间')
            if not v.replace('_', '').replace('-', '').isalnum():
                raise ValueError('用户名只能包含字母、数字、下划线和连字符')
        return v


class UserInDBBase(UserBase):
    """数据库中的用户基础模式"""
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True


class User(UserInDBBase):
    """用户响应模式"""
    pass


class UserInDB(UserInDBBase):
    """数据库中的用户模式（包含敏感信息）"""
    password_hash: str


class UserProfile(BaseModel):
    """用户资料模式"""
    id: uuid.UUID
    username: str
    email: EmailStr
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None
    is_active: bool
    created_at: datetime
    conversation_count: Optional[int] = 0
    last_login_at: Optional[datetime] = None

    class Config:
        orm_mode = True


class UserStats(BaseModel):
    """用户统计模式"""
    total_conversations: int = 0
    total_messages: int = 0
    conversations_last_7_days: int = 0
    conversations_last_30_days: int = 0
    last_conversation_at: Optional[datetime] = None


class ChangePasswordRequest(BaseModel):
    """修改密码请求模式"""
    current_password: str
    new_password: str

    @validator('new_password')
    def validate_new_password(cls, v):
        if len(v) < 8:
            raise ValueError('新密码长度至少8个字符')
        if not any(c.isupper() for c in v):
            raise ValueError('新密码必须包含至少一个大写字母')
        if not any(c.islower() for c in v):
            raise ValueError('新密码必须包含至少一个小写字母')
        if not any(c.isdigit() for c in v):
            raise ValueError('新密码必须包含至少一个数字')
        return v


class UserListResponse(BaseModel):
    """用户列表响应模式"""
    users: list[User]
    total: int
    page: int
    size: int
    pages: int