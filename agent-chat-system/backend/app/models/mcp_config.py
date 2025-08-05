"""
MCP配置模型
"""

from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base


class MCPConfig(Base):
    """MCP配置模型"""
    
    __tablename__ = "mcp_configs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    name = Column(String(100), nullable=False, comment="配置名称")
    description = Column(Text, comment="配置描述")
    config_type = Column(String(50), nullable=False, default="openai", comment="配置类型")
    config_data = Column(JSONB, nullable=False, default={}, comment="配置数据")
    is_active = Column(Boolean, default=False, index=True, comment="是否激活")
    is_default = Column(Boolean, default=False, comment="是否默认配置")
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), comment="创建者ID")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment="更新时间")
    
    # 关系
    created_by_user = relationship("User", back_populates="mcp_configs")
    tools = relationship("MCPTool", back_populates="config", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<MCPConfig(id={self.id}, name='{self.name}', type='{self.config_type}')>"
    
    def to_dict(self, include_tools=False):
        """转换为字典"""
        result = {
            "id": str(self.id),
            "name": self.name,
            "description": self.description,
            "config_type": self.config_type,
            "config_data": self.config_data,
            "is_active": self.is_active,
            "is_default": self.is_default,
            "created_by": str(self.created_by) if self.created_by else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        
        if include_tools:
            result["tools"] = [tool.to_dict() for tool in self.tools]
            result["tool_count"] = len(self.tools)
        
        return result
    
    @property
    def tool_count(self):
        """获取工具数量"""
        return len(self.tools)
    
    def get_config_value(self, key, default=None):
        """获取配置值"""
        return self.config_data.get(key, default)
    
    def set_config_value(self, key, value):
        """设置配置值"""
        if self.config_data is None:
            self.config_data = {}
        self.config_data[key] = value
    
    @classmethod
    def get_default_config(cls, db_session):
        """获取默认配置"""
        return db_session.query(cls).filter(cls.is_default == True).first()
    
    @classmethod
    def get_active_configs(cls, db_session):
        """获取激活的配置"""
        return db_session.query(cls).filter(cls.is_active == True).all()