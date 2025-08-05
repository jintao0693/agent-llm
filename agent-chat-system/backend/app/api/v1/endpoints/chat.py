"""
聊天相关API端点
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import json
import asyncio

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.services.chat_service import get_chat_service
from app.services.langgraph_service import get_langgraph_service
from app.schemas.auth import AuthResponse

router = APIRouter()


@router.post("/start/{conversation_id}", response_model=AuthResponse, summary="开始对话会话")
async def start_chat_session(
    conversation_id: str,
    config_id: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    开始对话会话
    
    - **conversation_id**: 对话ID
    - **config_id**: MCP配置ID（可选，不指定则使用默认配置）
    """
    try:
        chat_service = await get_chat_service()
        
        result = await chat_service.start_conversation(
            user=current_user,
            conversation_id=conversation_id,
            db=db,
            config_id=config_id
        )
        
        return AuthResponse(
            success=True,
            message="对话会话已开始",
            data=result
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"开始对话会话失败: {str(e)}"
        )


@router.post("/send/{conversation_id}", summary="发送消息（流式响应）")
async def send_message_stream(
    conversation_id: str,
    message_data: Dict[str, Any],
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    发送消息并流式返回AI响应
    
    - **conversation_id**: 对话ID
    - **message_data**: 消息数据
      - **content**: 消息内容
      - **message_type**: 消息类型（默认text）
      - **metadata**: 元数据（可选）
    
    返回Server-Sent Events流
    """
    try:
        content = message_data.get("content")
        if not content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="消息内容不能为空"
            )
        
        message_type = message_data.get("message_type", "text")
        metadata = message_data.get("metadata", {})
        
        chat_service = await get_chat_service()
        
        async def generate_response():
            """生成流式响应"""
            try:
                async for chunk in chat_service.send_message(
                    user=current_user,
                    conversation_id=conversation_id,
                    content=content,
                    message_type=message_type,
                    metadata=metadata,
                    db=db
                ):
                    # 格式化为Server-Sent Events
                    chunk_json = json.dumps(chunk, ensure_ascii=False)
                    yield f"data: {chunk_json}\n\n"
                
                # 发送结束标记
                yield "data: [DONE]\n\n"
                
            except Exception as e:
                error_chunk = {
                    "type": "error",
                    "content": f"流式响应错误: {str(e)}",
                    "timestamp": "2024-01-01T00:00:00"
                }
                error_json = json.dumps(error_chunk, ensure_ascii=False)
                yield f"data: {error_json}\n\n"
        
        return StreamingResponse(
            generate_response(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "*"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"发送消息失败: {str(e)}"
        )


@router.post("/end/{conversation_id}", response_model=AuthResponse, summary="结束对话会话")
async def end_chat_session(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    结束对话会话
    
    - **conversation_id**: 对话ID
    """
    try:
        chat_service = await get_chat_service()
        
        result = await chat_service.end_conversation(
            user=current_user,
            conversation_id=conversation_id,
            db=db
        )
        
        return AuthResponse(
            success=True,
            message="对话会话已结束",
            data=result
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"结束对话会话失败: {str(e)}"
        )


@router.get("/history/{conversation_id}", summary="获取对话历史")
async def get_chat_history(
    conversation_id: str,
    limit: int = 50,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    获取对话历史
    
    - **conversation_id**: 对话ID
    - **limit**: 限制数量（默认50）
    - **offset**: 偏移量（默认0）
    """
    try:
        chat_service = await get_chat_service()
        
        result = await chat_service.get_conversation_history(
            user=current_user,
            conversation_id=conversation_id,
            limit=limit,
            offset=offset,
            db=db
        )
        
        return result
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取对话历史失败: {str(e)}"
        )


@router.post("/regenerate/{conversation_id}/{message_id}", summary="重新生成响应")
async def regenerate_response(
    conversation_id: str,
    message_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    重新生成AI响应
    
    - **conversation_id**: 对话ID
    - **message_id**: 用户消息ID
    
    返回Server-Sent Events流
    """
    try:
        chat_service = await get_chat_service()
        
        async def generate_response():
            """生成流式响应"""
            try:
                async for chunk in chat_service.regenerate_response(
                    user=current_user,
                    conversation_id=conversation_id,
                    message_id=message_id,
                    db=db
                ):
                    # 格式化为Server-Sent Events
                    chunk_json = json.dumps(chunk, ensure_ascii=False)
                    yield f"data: {chunk_json}\n\n"
                
                # 发送结束标记
                yield "data: [DONE]\n\n"
                
            except Exception as e:
                error_chunk = {
                    "type": "error",
                    "content": f"重新生成响应错误: {str(e)}",
                    "timestamp": "2024-01-01T00:00:00"
                }
                error_json = json.dumps(error_chunk, ensure_ascii=False)
                yield f"data: {error_json}\n\n"
        
        return StreamingResponse(
            generate_response(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "*"
            }
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"重新生成响应失败: {str(e)}"
        )


@router.get("/active", summary="获取活跃对话")
async def get_active_conversations(
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    获取当前用户的活跃对话统计
    """
    try:
        chat_service = await get_chat_service()
        result = chat_service.get_active_conversations()
        
        # 过滤出当前用户的对话
        user_conversations = []
        for conv_id in result["conversations"]:
            status = chat_service.get_conversation_status(conv_id)
            if status and status["user_id"] == str(current_user.id):
                user_conversations.append({
                    "conversation_id": conv_id,
                    **status
                })
        
        return {
            "user_active_conversations": len(user_conversations),
            "conversations": user_conversations,
            "timestamp": result["timestamp"]
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取活跃对话失败: {str(e)}"
        )


@router.get("/status/{conversation_id}", summary="获取对话状态")
async def get_conversation_status(
    conversation_id: str,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    获取特定对话的状态
    
    - **conversation_id**: 对话ID
    """
    try:
        chat_service = await get_chat_service()
        status = chat_service.get_conversation_status(conversation_id)
        
        if not status:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="对话会话不存在或未激活"
            )
        
        # 验证对话是否属于当前用户
        if status["user_id"] != str(current_user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权限访问此对话"
            )
        
        return status
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取对话状态失败: {str(e)}"
        )


@router.get("/models", summary="获取可用模型")
async def get_available_models(
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    获取可用的AI模型列表
    """
    try:
        langgraph_service = await get_langgraph_service()
        models = await langgraph_service.get_available_models()
        
        return {
            "models": models,
            "total": len(models),
            "timestamp": "2024-01-01T00:00:00"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取可用模型失败: {str(e)}"
        )


@router.get("/tools", summary="获取可用工具")
async def get_available_tools(
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    获取可用的工具列表
    """
    try:
        langgraph_service = await get_langgraph_service()
        tools = await langgraph_service.get_available_tools()
        
        return {
            "tools": tools,
            "total": len(tools),
            "timestamp": "2024-01-01T00:00:00"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取可用工具失败: {str(e)}"
        )


@router.post("/reload-config", response_model=AuthResponse, summary="重新加载配置")
async def reload_langgraph_config(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    重新加载LangGraph配置（仅超级用户可用）
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    
    try:
        langgraph_service = await get_langgraph_service()
        await langgraph_service.reload_config(db)
        
        return AuthResponse(
            success=True,
            message="LangGraph配置重新加载成功"
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"重新加载配置失败: {str(e)}"
        )


@router.get("/service-status", summary="获取服务状态")
async def get_service_status(
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    获取LangGraph服务状态
    """
    try:
        langgraph_service = await get_langgraph_service()
        chat_service = await get_chat_service()
        
        langgraph_status = langgraph_service.get_service_status()
        chat_status = chat_service.get_active_conversations()
        
        return {
            "langgraph_service": langgraph_status,
            "chat_service": {
                "active_conversations": chat_status["total_active"],
                "timestamp": chat_status["timestamp"]
            },
            "overall_status": "healthy" if langgraph_status["initialized"] else "initializing"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取服务状态失败: {str(e)}"
        )


@router.post("/cleanup", response_model=AuthResponse, summary="清理不活跃对话")
async def cleanup_inactive_conversations(
    max_idle_minutes: int = 30,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    清理不活跃的对话会话（仅超级用户可用）
    
    - **max_idle_minutes**: 最大空闲时间（分钟，默认30）
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    
    try:
        chat_service = await get_chat_service()
        cleaned_count = await chat_service.cleanup_inactive_conversations(max_idle_minutes)
        
        return AuthResponse(
            success=True,
            message=f"已清理 {cleaned_count} 个不活跃对话会话"
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"清理不活跃对话失败: {str(e)}"
        )