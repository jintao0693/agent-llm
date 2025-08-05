"""
对话消息模型
"""

from sqlalchemy import Column, String, Text, Integer, DateTime, ForeignKey, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base


class Message(Base):
    """对话消息模型"""
    
    __tablename__ = "messages"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True, comment="对话ID")
    role = Column(String(20), nullable=False, comment="角色")
    content = Column(Text, nullable=False, comment="消息内容")
    content_type = Column(String(20), default="text", comment="内容类型")
    metadata = Column(JSONB, default={}, comment="元数据")
    token_count = Column(Integer, default=0, comment="令牌数量")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True, comment="创建时间")
    
    # 添加约束
    __table_args__ = (
        CheckConstraint("role IN ('user', 'assistant', 'system')", name="check_role"),
        CheckConstraint("content_type IN ('text', 'image', 'file', 'code')", name="check_content_type"),
    )
    
    # 关系
    conversation = relationship("Conversation", back_populates="messages")
    
    def __repr__(self):
        return f"<Message(id={self.id}, role='{self.role}', conversation_id={self.conversation_id})>"
    
    def to_dict(self):
        """转换为字典"""
        return {
            "id": str(self.id),
            "conversation_id": str(self.conversation_id),
            "role": self.role,
            "content": self.content,
            "content_type": self.content_type,
            "metadata": self.metadata,
            "token_count": self.token_count,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
    
    @property
    def is_user_message(self):
        """是否为用户消息"""
        return self.role == "user"
    
    @property
    def is_assistant_message(self):
        """是否为助手消息"""
        return self.role == "assistant"
    
    @property
    def is_system_message(self):
        """是否为系统消息"""
        return self.role == "system"
    
    def get_content_preview(self, max_length=100):
        """获取内容预览"""
        if len(self.content) <= max_length:
            return self.content
        return self.content[:max_length] + "..."