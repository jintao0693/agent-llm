"""
MCP工具模型
"""

from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base


class MCPTool(Base):
    """MCP工具模型"""
    
    __tablename__ = "mcp_tools"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    config_id = Column(UUID(as_uuid=True), ForeignKey("mcp_configs.id", ondelete="CASCADE"), nullable=False, index=True, comment="配置ID")
    tool_name = Column(String(100), nullable=False, comment="工具名称")
    tool_type = Column(String(50), nullable=False, comment="工具类型")
    description = Column(Text, comment="工具描述")
    parameters = Column(JSONB, default={}, comment="工具参数")
    is_enabled = Column(Boolean, default=True, comment="是否启用")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    
    # 关系
    config = relationship("MCPConfig", back_populates="tools")
    
    def __repr__(self):
        return f"<MCPTool(id={self.id}, name='{self.tool_name}', type='{self.tool_type}')>"
    
    def to_dict(self):
        """转换为字典"""
        return {
            "id": str(self.id),
            "config_id": str(self.config_id),
            "tool_name": self.tool_name,
            "tool_type": self.tool_type,
            "description": self.description,
            "parameters": self.parameters,
            "is_enabled": self.is_enabled,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
    
    def get_parameter(self, key, default=None):
        """获取参数值"""
        return self.parameters.get(key, default) if self.parameters else default
    
    def set_parameter(self, key, value):
        """设置参数值"""
        if self.parameters is None:
            self.parameters = {}
        self.parameters[key] = value
    
    @classmethod
    def get_enabled_tools(cls, db_session, config_id=None):
        """获取启用的工具"""
        query = db_session.query(cls).filter(cls.is_enabled == True)
        if config_id:
            query = query.filter(cls.config_id == config_id)
        return query.all()
    
    @classmethod
    def get_tools_by_type(cls, db_session, tool_type):
        """根据类型获取工具"""
        return db_session.query(cls).filter(cls.tool_type == tool_type).all()