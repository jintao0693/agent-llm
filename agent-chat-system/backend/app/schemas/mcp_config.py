"""
MCP配置相关的Pydantic模式
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, validator
from datetime import datetime
import uuid


class MCPConfigBase(BaseModel):
    """MCP配置基础模式"""
    name: str
    description: Optional[str] = None
    config_type: str = "openai"
    config_data: Dict[str, Any] = {}
    is_active: bool = False
    is_default: bool = False

    @validator('name')
    def validate_name(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('配置名称不能为空')
        if len(v) > 100:
            raise ValueError('配置名称长度不能超过100个字符')
        return v.strip()

    @validator('config_type')
    def validate_config_type(cls, v):
        allowed_types = ['openai', 'anthropic', 'google', 'azure', 'custom']
        if v not in allowed_types:
            raise ValueError(f'配置类型必须是以下之一: {", ".join(allowed_types)}')
        return v

    @validator('config_data')
    def validate_config_data(cls, v):
        if not isinstance(v, dict):
            raise ValueError('配置数据必须是字典格式')
        return v


class MCPConfigCreate(MCPConfigBase):
    """创建MCP配置模式"""
    pass


class MCPConfigUpdate(BaseModel):
    """更新MCP配置模式"""
    name: Optional[str] = None
    description: Optional[str] = None
    config_type: Optional[str] = None
    config_data: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None
    is_default: Optional[bool] = None

    @validator('name')
    def validate_name(cls, v):
        if v is not None:
            if not v or len(v.strip()) == 0:
                raise ValueError('配置名称不能为空')
            if len(v) > 100:
                raise ValueError('配置名称长度不能超过100个字符')
            return v.strip()
        return v

    @validator('config_type')
    def validate_config_type(cls, v):
        if v is not None:
            allowed_types = ['openai', 'anthropic', 'google', 'azure', 'custom']
            if v not in allowed_types:
                raise ValueError(f'配置类型必须是以下之一: {", ".join(allowed_types)}')
        return v

    @validator('config_data')
    def validate_config_data(cls, v):
        if v is not None and not isinstance(v, dict):
            raise ValueError('配置数据必须是字典格式')
        return v


class MCPToolBase(BaseModel):
    """MCP工具基础模式"""
    tool_name: str
    tool_type: str
    description: Optional[str] = None
    parameters: Dict[str, Any] = {}
    is_enabled: bool = True

    @validator('tool_name')
    def validate_tool_name(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('工具名称不能为空')
        if len(v) > 100:
            raise ValueError('工具名称长度不能超过100个字符')
        return v.strip()

    @validator('tool_type')
    def validate_tool_type(cls, v):
        allowed_types = ['function', 'api', 'database', 'file', 'web', 'custom']
        if v not in allowed_types:
            raise ValueError(f'工具类型必须是以下之一: {", ".join(allowed_types)}')
        return v

    @validator('parameters')
    def validate_parameters(cls, v):
        if not isinstance(v, dict):
            raise ValueError('工具参数必须是字典格式')
        return v


class MCPToolCreate(MCPToolBase):
    """创建MCP工具模式"""
    config_id: uuid.UUID


class MCPToolUpdate(BaseModel):
    """更新MCP工具模式"""
    tool_name: Optional[str] = None
    tool_type: Optional[str] = None
    description: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None
    is_enabled: Optional[bool] = None

    @validator('tool_name')
    def validate_tool_name(cls, v):
        if v is not None:
            if not v or len(v.strip()) == 0:
                raise ValueError('工具名称不能为空')
            if len(v) > 100:
                raise ValueError('工具名称长度不能超过100个字符')
            return v.strip()
        return v

    @validator('tool_type')
    def validate_tool_type(cls, v):
        if v is not None:
            allowed_types = ['function', 'api', 'database', 'file', 'web', 'custom']
            if v not in allowed_types:
                raise ValueError(f'工具类型必须是以下之一: {", ".join(allowed_types)}')
        return v

    @validator('parameters')
    def validate_parameters(cls, v):
        if v is not None and not isinstance(v, dict):
            raise ValueError('工具参数必须是字典格式')
        return v


class MCPToolInDBBase(MCPToolBase):
    """数据库中的MCP工具基础模式"""
    id: uuid.UUID
    config_id: uuid.UUID
    created_at: datetime

    class Config:
        orm_mode = True


class MCPTool(MCPToolInDBBase):
    """MCP工具响应模式"""
    pass


class MCPConfigInDBBase(MCPConfigBase):
    """数据库中的MCP配置基础模式"""
    id: uuid.UUID
    created_by: Optional[uuid.UUID] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True


class MCPConfig(MCPConfigInDBBase):
    """MCP配置响应模式"""
    tool_count: Optional[int] = 0


class MCPConfigWithTools(MCPConfig):
    """包含工具的MCP配置模式"""
    tools: List[MCPTool] = []

    class Config:
        orm_mode = True


class MCPConfigListResponse(BaseModel):
    """MCP配置列表响应模式"""
    configs: List[MCPConfig]
    total: int
    page: int
    size: int
    pages: int


class MCPToolListResponse(BaseModel):
    """MCP工具列表响应模式"""
    tools: List[MCPTool]
    total: int
    page: int
    size: int
    pages: int


class MCPConfigStats(BaseModel):
    """MCP配置统计模式"""
    total_configs: int = 0
    active_configs: int = 0
    default_configs: int = 0
    total_tools: int = 0
    enabled_tools: int = 0
    configs_by_type: Dict[str, int] = {}


class MCPConfigTestRequest(BaseModel):
    """MCP配置测试请求模式"""
    config_id: uuid.UUID
    test_message: str = "Hello, this is a test message."

    @validator('test_message')
    def validate_test_message(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('测试消息不能为空')
        if len(v) > 1000:
            raise ValueError('测试消息长度不能超过1000个字符')
        return v.strip()


class MCPConfigTestResponse(BaseModel):
    """MCP配置测试响应模式"""
    success: bool
    response: Optional[str] = None
    error: Optional[str] = None
    response_time: float = 0.0
    token_count: int = 0


class MCPConfigExportRequest(BaseModel):
    """MCP配置导出请求模式"""
    config_ids: List[uuid.UUID]
    include_tools: bool = True
    format: str = "json"  # json, yaml

    @validator('config_ids')
    def validate_config_ids(cls, v):
        if not v:
            raise ValueError('必须选择至少一个配置')
        if len(v) > 50:
            raise ValueError('一次最多只能导出50个配置')
        return v

    @validator('format')
    def validate_format(cls, v):
        if v not in ['json', 'yaml']:
            raise ValueError('导出格式必须是 json 或 yaml')
        return v


class MCPConfigImportRequest(BaseModel):
    """MCP配置导入请求模式"""
    config_data: Dict[str, Any]
    overwrite_existing: bool = False

    @validator('config_data')
    def validate_config_data(cls, v):
        if not isinstance(v, dict):
            raise ValueError('配置数据必须是字典格式')
        if not v:
            raise ValueError('配置数据不能为空')
        return v


class MCPConfigImportResponse(BaseModel):
    """MCP配置导入响应模式"""
    success: bool
    imported_configs: int = 0
    imported_tools: int = 0
    errors: List[str] = []
    warnings: List[str] = []