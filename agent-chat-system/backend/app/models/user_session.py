"""
用户会话模型
"""

from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, INET
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime, timedelta

from app.core.database import Base


class UserSession(Base):
    """用户会话模型"""
    
    __tablename__ = "user_sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True, comment="用户ID")
    token_hash = Column(String(255), nullable=False, comment="令牌哈希")
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True, comment="过期时间")
    is_revoked = Column(Boolean, default=False, comment="是否撤销")
    user_agent = Column(Text, comment="用户代理")
    ip_address = Column(INET, comment="IP地址")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    
    # 关系
    user = relationship("User", back_populates="user_sessions")
    
    def __repr__(self):
        return f"<UserSession(id={self.id}, user_id={self.user_id}, expires_at={self.expires_at})>"
    
    def to_dict(self):
        """转换为字典"""
        return {
            "id": str(self.id),
            "user_id": str(self.user_id),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "is_revoked": self.is_revoked,
            "user_agent": self.user_agent,
            "ip_address": str(self.ip_address) if self.ip_address else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
    
    @property
    def is_expired(self):
        """是否已过期"""
        return datetime.utcnow() > self.expires_at
    
    @property
    def is_valid(self):
        """是否有效"""
        return not self.is_revoked and not self.is_expired
    
    def revoke(self):
        """撤销会话"""
        self.is_revoked = True
    
    @classmethod
    def create_session(cls, user_id, token_hash, expires_minutes=30, user_agent=None, ip_address=None):
        """创建新会话"""
        expires_at = datetime.utcnow() + timedelta(minutes=expires_minutes)
        return cls(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
            user_agent=user_agent,
            ip_address=ip_address
        )
    
    @classmethod
    def cleanup_expired_sessions(cls, db_session):
        """清理过期会话"""
        expired_count = db_session.query(cls).filter(
            cls.expires_at < datetime.utcnow()
        ).delete()
        db_session.commit()
        return expired_count
    
    @classmethod
    def revoke_user_sessions(cls, db_session, user_id):
        """撤销用户所有会话"""
        revoked_count = db_session.query(cls).filter(
            cls.user_id == user_id,
            cls.is_revoked == False
        ).update({"is_revoked": True})
        db_session.commit()
        return revoked_count