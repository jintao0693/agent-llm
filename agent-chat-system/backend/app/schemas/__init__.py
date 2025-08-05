"""
Pydantic模式模块
"""

from app.schemas.user import User, UserCreate, UserUpdate, UserInDB
from app.schemas.conversation import Conversation, ConversationCreate, ConversationUpdate
from app.schemas.message import Message, MessageCreate, MessageUpdate
from app.schemas.mcp_config import MCPConfig, MCPConfigCreate, MCPConfigUpdate
from app.schemas.auth import Token, TokenData, LoginRequest, RegisterRequest

__all__ = [
    "User",
    "UserCreate", 
    "UserUpdate",
    "UserInDB",
    "Conversation",
    "ConversationCreate",
    "ConversationUpdate",
    "Message",
    "MessageCreate",
    "MessageUpdate",
    "MCPConfig",
    "MCPConfigCreate",
    "MCPConfigUpdate",
    "Token",
    "TokenData",
    "LoginRequest",
    "RegisterRequest",
]