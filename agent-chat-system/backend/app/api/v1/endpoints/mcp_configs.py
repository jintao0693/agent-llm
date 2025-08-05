"""
MCP配置管理相关API端点
"""

from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from app.core.database import get_db
from app.core.deps import get_current_user, get_pagination_params
from app.models.user import User
from app.models.mcp_config import MCPConfig
from app.models.mcp_tool import MCPTool
from app.schemas.mcp_config import (
    MCPConfig as MCPConfigSchema,
    MCPConfigCreate,
    MCPConfigUpdate,
    MCPConfigWithTools,
    MCPConfigListResponse,
    MCPConfigStats,
    MCPConfigTestRequest,
    MCPConfigTestResponse,
    MCPTool as MCPToolSchema,
    MCPToolCreate,
    MCPToolUpdate,
    MCPToolListResponse
)
from app.schemas.auth import AuthResponse

router = APIRouter()


@router.get("/configs", response_model=MCPConfigListResponse, summary="获取MCP配置列表")
async def get_mcp_configs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    pagination: dict = Depends(get_pagination_params),
    config_type: str = Query(None, description="配置类型筛选"),
    is_active: bool = Query(None, description="激活状态筛选")
) -> Any:
    """
    获取MCP配置列表
    
    - **config_type**: 配置类型筛选 (openai, anthropic, google, azure, custom)
    - **is_active**: 激活状态筛选
    - **page**: 页码
    - **size**: 每页数量
    """
    query = db.query(MCPConfig)
    
    # 非超级用户只能查看自己创建的配置和公共配置
    if not current_user.is_superuser:
        query = query.filter(
            (MCPConfig.created_by == current_user.id) | 
            (MCPConfig.created_by.is_(None))
        )
    
    # 配置类型过滤
    if config_type:
        allowed_types = ['openai', 'anthropic', 'google', 'azure', 'custom']
        if config_type not in allowed_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的配置类型"
            )
        query = query.filter(MCPConfig.config_type == config_type)
    
    # 激活状态过滤
    if is_active is not None:
        query = query.filter(MCPConfig.is_active == is_active)
    
    # 总数统计
    total = query.count()
    
    # 分页查询，按更新时间倒序
    configs = query.order_by(desc(MCPConfig.updated_at)).offset(
        pagination["offset"]
    ).limit(pagination["limit"]).all()
    
    # 添加工具数量统计
    config_list = []
    for config in configs:
        tool_count = db.query(func.count(MCPTool.id)).filter(
            MCPTool.config_id == config.id
        ).scalar() or 0
        
        config_dict = config.to_dict()
        config_dict["tool_count"] = tool_count
        config_list.append(MCPConfigSchema(**config_dict))
    
    # 计算总页数
    pages = (total + pagination["size"] - 1) // pagination["size"]
    
    return MCPConfigListResponse(
        configs=config_list,
        total=total,
        page=pagination["page"],
        size=pagination["size"],
        pages=pages
    )


@router.post("/configs", response_model=MCPConfigSchema, summary="创建MCP配置")
async def create_mcp_config(
    config_data: MCPConfigCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    创建新的MCP配置
    
    - **name**: 配置名称
    - **description**: 配置描述（可选）
    - **config_type**: 配置类型 (openai, anthropic, google, azure, custom)
    - **config_data**: 配置数据
    - **is_active**: 是否激活（默认false）
    - **is_default**: 是否默认配置（默认false）
    """
    # 检查配置名称是否已存在
    existing_config = db.query(MCPConfig).filter(
        MCPConfig.name == config_data.name
    ).first()
    if existing_config:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="配置名称已存在"
        )
    
    # 如果设置为默认配置，需要取消其他默认配置
    if config_data.is_default:
        db.query(MCPConfig).filter(MCPConfig.is_default == True).update(
            {"is_default": False}
        )
    
    # 创建新配置
    new_config = MCPConfig(
        name=config_data.name,
        description=config_data.description,
        config_type=config_data.config_type,
        config_data=config_data.config_data,
        is_active=config_data.is_active,
        is_default=config_data.is_default,
        created_by=current_user.id
    )
    
    db.add(new_config)
    db.commit()
    db.refresh(new_config)
    
    return MCPConfigSchema.from_orm(new_config)


@router.get("/configs/{config_id}", response_model=MCPConfigWithTools, summary="获取MCP配置详情")
async def get_mcp_config(
    config_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    获取指定MCP配置的详细信息，包括所有工具
    
    - **config_id**: 配置ID
    """
    config = db.query(MCPConfig).filter(MCPConfig.id == config_id).first()
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="配置不存在"
        )
    
    # 非超级用户只能查看自己创建的配置和公共配置
    if not current_user.is_superuser and config.created_by != current_user.id and config.created_by is not None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    
    return MCPConfigWithTools.from_orm(config)


@router.put("/configs/{config_id}", response_model=MCPConfigSchema, summary="更新MCP配置")
async def update_mcp_config(
    config_id: str,
    config_update: MCPConfigUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    更新指定MCP配置的信息
    
    - **config_id**: 配置ID
    """
    config = db.query(MCPConfig).filter(MCPConfig.id == config_id).first()
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="配置不存在"
        )
    
    # 只有创建者或超级用户可以修改
    if not current_user.is_superuser and config.created_by != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    
    # 检查配置名称是否已被其他配置使用
    if config_update.name and config_update.name != config.name:
        existing_config = db.query(MCPConfig).filter(
            MCPConfig.name == config_update.name,
            MCPConfig.id != config.id
        ).first()
        if existing_config:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="配置名称已被使用"
            )
    
    # 如果设置为默认配置，需要取消其他默认配置
    if config_update.is_default:
        db.query(MCPConfig).filter(
            MCPConfig.is_default == True,
            MCPConfig.id != config.id
        ).update({"is_default": False})
    
    # 更新配置信息
    update_data = config_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(config, field, value)
    
    db.commit()
    db.refresh(config)
    
    return MCPConfigSchema.from_orm(config)


@router.delete("/configs/{config_id}", response_model=AuthResponse, summary="删除MCP配置")
async def delete_mcp_config(
    config_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    删除指定MCP配置及其所有工具
    
    - **config_id**: 配置ID
    """
    config = db.query(MCPConfig).filter(MCPConfig.id == config_id).first()
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="配置不存在"
        )
    
    # 只有创建者或超级用户可以删除
    if not current_user.is_superuser and config.created_by != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    
    # 不能删除默认配置
    if config.is_default:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不能删除默认配置"
        )
    
    db.delete(config)
    db.commit()
    
    return AuthResponse(
        success=True,
        message="配置删除成功"
    )


@router.post("/configs/{config_id}/activate", response_model=AuthResponse, summary="激活MCP配置")
async def activate_mcp_config(
    config_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    激活指定MCP配置
    
    - **config_id**: 配置ID
    """
    config = db.query(MCPConfig).filter(MCPConfig.id == config_id).first()
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="配置不存在"
        )
    
    # 非超级用户只能激活自己创建的配置
    if not current_user.is_superuser and config.created_by != current_user.id and config.created_by is not None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    
    config.is_active = True
    db.commit()
    
    return AuthResponse(
        success=True,
        message="配置已激活"
    )


@router.post("/configs/{config_id}/deactivate", response_model=AuthResponse, summary="停用MCP配置")
async def deactivate_mcp_config(
    config_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    停用指定MCP配置
    
    - **config_id**: 配置ID
    """
    config = db.query(MCPConfig).filter(MCPConfig.id == config_id).first()
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="配置不存在"
        )
    
    # 只有创建者或超级用户可以停用
    if not current_user.is_superuser and config.created_by != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    
    # 不能停用默认配置
    if config.is_default:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不能停用默认配置"
        )
    
    config.is_active = False
    db.commit()
    
    return AuthResponse(
        success=True,
        message="配置已停用"
    )


@router.post("/configs/{config_id}/test", response_model=MCPConfigTestResponse, summary="测试MCP配置")
async def test_mcp_config(
    config_id: str,
    test_request: MCPConfigTestRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    测试指定MCP配置的连接和功能
    
    - **config_id**: 配置ID
    - **test_message**: 测试消息
    """
    config = db.query(MCPConfig).filter(MCPConfig.id == config_id).first()
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="配置不存在"
        )
    
    # 非超级用户只能测试自己创建的配置和公共配置
    if not current_user.is_superuser and config.created_by != current_user.id and config.created_by is not None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    
    try:
        import time
        start_time = time.time()
        
        # 这里应该实现实际的MCP配置测试逻辑
        # 目前返回模拟结果
        response_time = time.time() - start_time
        
        return MCPConfigTestResponse(
            success=True,
            response="测试消息已成功处理",
            response_time=response_time,
            token_count=len(test_request.test_message.split())
        )
        
    except Exception as e:
        return MCPConfigTestResponse(
            success=False,
            error=str(e),
            response_time=0.0,
            token_count=0
        )


@router.get("/configs/stats/overview", response_model=MCPConfigStats, summary="获取MCP配置统计")
async def get_mcp_config_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    获取MCP配置的统计信息
    """
    # 基础查询
    if current_user.is_superuser:
        config_query = db.query(MCPConfig)
        tool_query = db.query(MCPTool)
    else:
        config_query = db.query(MCPConfig).filter(
            (MCPConfig.created_by == current_user.id) | 
            (MCPConfig.created_by.is_(None))
        )
        tool_query = db.query(MCPTool).join(MCPConfig).filter(
            (MCPConfig.created_by == current_user.id) | 
            (MCPConfig.created_by.is_(None))
        )
    
    # 配置统计
    total_configs = config_query.count()
    active_configs = config_query.filter(MCPConfig.is_active == True).count()
    default_configs = config_query.filter(MCPConfig.is_default == True).count()
    
    # 工具统计
    total_tools = tool_query.count()
    enabled_tools = tool_query.filter(MCPTool.is_enabled == True).count()
    
    # 按类型统计配置
    configs_by_type = {}
    type_stats = config_query.with_entities(
        MCPConfig.config_type, 
        func.count(MCPConfig.id)
    ).group_by(MCPConfig.config_type).all()
    
    for config_type, count in type_stats:
        configs_by_type[config_type] = count
    
    return MCPConfigStats(
        total_configs=total_configs,
        active_configs=active_configs,
        default_configs=default_configs,
        total_tools=total_tools,
        enabled_tools=enabled_tools,
        configs_by_type=configs_by_type
    )


# MCP工具相关端点
@router.get("/configs/{config_id}/tools", response_model=MCPToolListResponse, summary="获取配置工具列表")
async def get_config_tools(
    config_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    pagination: dict = Depends(get_pagination_params),
    tool_type: str = Query(None, description="工具类型筛选"),
    is_enabled: bool = Query(None, description="启用状态筛选")
) -> Any:
    """
    获取指定配置的工具列表
    
    - **config_id**: 配置ID
    - **tool_type**: 工具类型筛选
    - **is_enabled**: 启用状态筛选
    - **page**: 页码
    - **size**: 每页数量
    """
    # 验证配置是否存在且有权限访问
    config = db.query(MCPConfig).filter(MCPConfig.id == config_id).first()
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="配置不存在"
        )
    
    if not current_user.is_superuser and config.created_by != current_user.id and config.created_by is not None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    
    query = db.query(MCPTool).filter(MCPTool.config_id == config_id)
    
    # 工具类型过滤
    if tool_type:
        allowed_types = ['function', 'api', 'database', 'file', 'web', 'custom']
        if tool_type not in allowed_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的工具类型"
            )
        query = query.filter(MCPTool.tool_type == tool_type)
    
    # 启用状态过滤
    if is_enabled is not None:
        query = query.filter(MCPTool.is_enabled == is_enabled)
    
    # 总数统计
    total = query.count()
    
    # 分页查询
    tools = query.order_by(MCPTool.created_at).offset(
        pagination["offset"]
    ).limit(pagination["limit"]).all()
    
    # 计算总页数
    pages = (total + pagination["size"] - 1) // pagination["size"]
    
    return MCPToolListResponse(
        tools=[MCPToolSchema.from_orm(tool) for tool in tools],
        total=total,
        page=pagination["page"],
        size=pagination["size"],
        pages=pages
    )


@router.post("/configs/{config_id}/tools", response_model=MCPToolSchema, summary="创建MCP工具")
async def create_mcp_tool(
    config_id: str,
    tool_data: MCPToolCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    为指定配置创建新工具
    
    - **config_id**: 配置ID
    - **tool_name**: 工具名称
    - **tool_type**: 工具类型
    - **description**: 工具描述（可选）
    - **parameters**: 工具参数（可选）
    - **is_enabled**: 是否启用（默认true）
    """
    # 验证配置是否存在且有权限
    config = db.query(MCPConfig).filter(MCPConfig.id == config_id).first()
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="配置不存在"
        )
    
    if not current_user.is_superuser and config.created_by != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    
    # 检查工具名称在该配置下是否已存在
    existing_tool = db.query(MCPTool).filter(
        MCPTool.config_id == config_id,
        MCPTool.tool_name == tool_data.tool_name
    ).first()
    if existing_tool:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="工具名称在该配置下已存在"
        )
    
    # 创建新工具
    new_tool = MCPTool(
        config_id=config_id,
        tool_name=tool_data.tool_name,
        tool_type=tool_data.tool_type,
        description=tool_data.description,
        parameters=tool_data.parameters or {},
        is_enabled=tool_data.is_enabled
    )
    
    db.add(new_tool)
    db.commit()
    db.refresh(new_tool)
    
    return MCPToolSchema.from_orm(new_tool)