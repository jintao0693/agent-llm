"""
对话会话模型
"""

from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base


class Conversation(Base):
    """对话会话模型"""
    
    __tablename__ = "conversations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True, comment="用户ID")
    title = Column(String(200), nullable=False, default="新对话", comment="对话标题")
    description = Column(Text, comment="对话描述")
    is_archived = Column(Boolean, default=False, comment="是否归档")
    metadata = Column(JSONB, default={}, comment="元数据")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True, comment="创建时间")
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment="更新时间")
    
    # 关系
    user = relationship("User", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan", order_by="Message.created_at")
    
    def __repr__(self):
        return f"<Conversation(id={self.id}, title='{self.title}', user_id={self.user_id})>"
    
    def to_dict(self, include_messages=False):
        """转换为字典"""
        result = {
            "id": str(self.id),
            "user_id": str(self.user_id),
            "title": self.title,
            "description": self.description,
            "is_archived": self.is_archived,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        
        if include_messages:
            result["messages"] = [msg.to_dict() for msg in self.messages]
            result["message_count"] = len(self.messages)
        
        return result
    
    @property
    def message_count(self):
        """获取消息数量"""
        return len(self.messages)
    
    @property
    def last_message_at(self):
        """获取最后一条消息时间"""
        if self.messages:
            return self.messages[-1].created_at
        return self.created_at