"""
认证相关的Pydantic模式
"""

from typing import Optional
from pydantic import BaseModel, EmailStr, validator
import uuid


class Token(BaseModel):
    """令牌响应模式"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenData(BaseModel):
    """令牌数据模式"""
    user_id: Optional[uuid.UUID] = None
    username: Optional[str] = None


class LoginRequest(BaseModel):
    """登录请求模式"""
    username: str
    password: str

    @validator('username')
    def validate_username(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('用户名不能为空')
        return v.strip()

    @validator('password')
    def validate_password(cls, v):
        if not v or len(v) == 0:
            raise ValueError('密码不能为空')
        return v


class RegisterRequest(BaseModel):
    """注册请求模式"""
    username: str
    email: EmailStr
    password: str
    full_name: Optional[str] = None

    @validator('username')
    def validate_username(cls, v):
        if len(v) < 3 or len(v) > 50:
            raise ValueError('用户名长度必须在3-50个字符之间')
        if not v.replace('_', '').replace('-', '').isalnum():
            raise ValueError('用户名只能包含字母、数字、下划线和连字符')
        return v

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


class RefreshTokenRequest(BaseModel):
    """刷新令牌请求模式"""
    refresh_token: str


class LogoutRequest(BaseModel):
    """登出请求模式"""
    refresh_token: Optional[str] = None


class ForgotPasswordRequest(BaseModel):
    """忘记密码请求模式"""
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    """重置密码请求模式"""
    token: str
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


class AuthResponse(BaseModel):
    """认证响应模式"""
    success: bool
    message: str
    data: Optional[dict] = None


class UserLoginResponse(BaseModel):
    """用户登录响应模式"""
    user: dict
    token: Token


class VerifyTokenRequest(BaseModel):
    """验证令牌请求模式"""
    token: str


class VerifyTokenResponse(BaseModel):
    """验证令牌响应模式"""
    valid: bool
    user_id: Optional[uuid.UUID] = None
    username: Optional[str] = None
    expires_at: Optional[str] = None