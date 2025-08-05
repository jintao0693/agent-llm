"""
聊天服务
"""

import asyncio
import json
import logging
from typing import Any, Dict, List, Optional, AsyncGenerator
from datetime import datetime
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.mcp_config import MCPConfig
from app.services.langgraph_service import get_langgraph_service
from app.schemas.message import MessageCreate

logger = logging.getLogger(__name__)


class ChatService:
    """聊天服务类"""
    
    def __init__(self):
        self.active_conversations: Dict[str, Dict[str, Any]] = {}
    
    async def start_conversation(
        self,
        user: User,
        conversation_id: str,
        db: Session,
        config_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """开始对话会话"""
        try:
            # 验证对话是否存在且属于用户
            conversation = db.query(Conversation).filter(
                Conversation.id == conversation_id,
                Conversation.user_id == user.id
            ).first()
            
            if not conversation:
                raise ValueError("对话不存在或无权限访问")
            
            # 获取MCP配置
            mcp_config = None
            if config_id:
                mcp_config = db.query(MCPConfig).filter(
                    MCPConfig.id == config_id,
                    MCPConfig.is_active == True
                ).first()
            
            if not mcp_config:
                # 使用默认配置
                mcp_config = db.query(MCPConfig).filter(
                    MCPConfig.is_default == True,
                    MCPConfig.is_active == True
                ).first()
            
            # 记录活跃对话
            self.active_conversations[conversation_id] = {
                "user_id": str(user.id),
                "conversation_id": conversation_id,
                "config_id": str(mcp_config.id) if mcp_config else None,
                "started_at": datetime.utcnow(),
                "message_count": 0
            }
            
            logger.info(f"用户 {user.id} 开始对话 {conversation_id}")
            
            return {
                "success": True,
                "conversation_id": conversation_id,
                "config_id": str(mcp_config.id) if mcp_config else None,
                "config_name": mcp_config.name if mcp_config else "默认配置"
            }
            
        except Exception as e:
            logger.error(f"开始对话失败: {e}")
            raise
    
    async def send_message(
        self,
        user: User,
        conversation_id: str,
        content: str,
        message_type: str = "text",
        metadata: Optional[Dict[str, Any]] = None,
        db: Session = None
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """发送消息并流式返回AI响应"""
        
        try:
            # 验证对话是否存在且属于用户
            conversation = db.query(Conversation).filter(
                Conversation.id == conversation_id,
                Conversation.user_id == user.id
            ).first()
            
            if not conversation:
                yield {
                    "type": "error",
                    "content": "对话不存在或无权限访问",
                    "timestamp": datetime.utcnow().isoformat()
                }
                return
            
            # 创建用户消息记录
            user_message = Message(
                conversation_id=conversation_id,
                role="user",
                content=content,
                content_type=message_type,
                metadata=metadata or {},
                token_count=len(content.split())
            )
            
            db.add(user_message)
            db.commit()
            db.refresh(user_message)
            
            # 发送用户消息确认
            yield {
                "type": "user_message",
                "message_id": str(user_message.id),
                "content": content,
                "timestamp": user_message.created_at.isoformat()
            }
            
            # 更新活跃对话统计
            if conversation_id in self.active_conversations:
                self.active_conversations[conversation_id]["message_count"] += 1
            
            # 获取LangGraph服务
            langgraph_service = await get_langgraph_service()
            
            # 获取配置ID
            config_id = None
            if conversation_id in self.active_conversations:
                config_id = self.active_conversations[conversation_id].get("config_id")
            
            # 流式处理AI响应
            ai_response_content = ""
            ai_message_id = None
            
            async for chunk in langgraph_service.process_message(
                user_message=content,
                conversation_id=conversation_id,
                user_id=str(user.id),
                config_id=config_id
            ):
                chunk_type = chunk.get("type")
                
                if chunk_type == "start":
                    yield {
                        "type": "ai_start",
                        "content": "AI正在思考...",
                        "timestamp": datetime.utcnow().isoformat()
                    }
                
                elif chunk_type == "progress":
                    yield {
                        "type": "ai_progress",
                        "node": chunk.get("node"),
                        "step": chunk.get("step"),
                        "timestamp": chunk.get("timestamp")
                    }
                
                elif chunk_type == "message":
                    ai_response_content = chunk.get("content", "")
                    
                    # 创建AI消息记录
                    ai_message = Message(
                        conversation_id=conversation_id,
                        role="assistant",
                        content=ai_response_content,
                        content_type="text",
                        metadata=chunk.get("metadata", {}),
                        token_count=len(ai_response_content.split())
                    )
                    
                    db.add(ai_message)
                    db.commit()
                    db.refresh(ai_message)
                    
                    ai_message_id = str(ai_message.id)
                    
                    yield {
                        "type": "ai_message",
                        "message_id": ai_message_id,
                        "content": ai_response_content,
                        "metadata": chunk.get("metadata", {}),
                        "timestamp": ai_message.created_at.isoformat()
                    }
                
                elif chunk_type == "complete":
                    # 更新对话的最后活动时间
                    conversation.updated_at = datetime.utcnow()
                    db.commit()
                    
                    yield {
                        "type": "complete",
                        "user_message_id": str(user_message.id),
                        "ai_message_id": ai_message_id,
                        "timestamp": datetime.utcnow().isoformat()
                    }
                
                elif chunk_type == "error":
                    # 创建错误消息记录
                    error_message = Message(
                        conversation_id=conversation_id,
                        role="assistant",
                        content="抱歉，我遇到了一些问题，请稍后再试。",
                        content_type="text",
                        metadata={"error": chunk.get("content", "未知错误")},
                        token_count=0
                    )
                    
                    db.add(error_message)
                    db.commit()
                    db.refresh(error_message)
                    
                    yield {
                        "type": "ai_error",
                        "message_id": str(error_message.id),
                        "content": error_message.content,
                        "error": chunk.get("content"),
                        "timestamp": error_message.created_at.isoformat()
                    }
                
                else:
                    # 转发其他类型的消息
                    yield chunk
            
        except Exception as e:
            logger.error(f"发送消息失败: {e}")
            yield {
                "type": "error",
                "content": f"发送消息时出错: {str(e)}",
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def end_conversation(
        self,
        user: User,
        conversation_id: str,
        db: Session
    ) -> Dict[str, Any]:
        """结束对话会话"""
        try:
            # 验证对话是否存在且属于用户
            conversation = db.query(Conversation).filter(
                Conversation.id == conversation_id,
                Conversation.user_id == user.id
            ).first()
            
            if not conversation:
                raise ValueError("对话不存在或无权限访问")
            
            # 获取会话统计
            session_info = self.active_conversations.get(conversation_id, {})
            
            # 移除活跃对话记录
            if conversation_id in self.active_conversations:
                del self.active_conversations[conversation_id]
            
            # 更新对话的最后活动时间
            conversation.updated_at = datetime.utcnow()
            db.commit()
            
            logger.info(f"用户 {user.id} 结束对话 {conversation_id}")
            
            return {
                "success": True,
                "conversation_id": conversation_id,
                "session_duration": (
                    datetime.utcnow() - session_info.get("started_at", datetime.utcnow())
                ).total_seconds() if session_info else 0,
                "message_count": session_info.get("message_count", 0)
            }
            
        except Exception as e:
            logger.error(f"结束对话失败: {e}")
            raise
    
    async def get_conversation_history(
        self,
        user: User,
        conversation_id: str,
        limit: int = 50,
        offset: int = 0,
        db: Session = None
    ) -> Dict[str, Any]:
        """获取对话历史"""
        try:
            # 验证对话是否存在且属于用户
            conversation = db.query(Conversation).filter(
                Conversation.id == conversation_id,
                Conversation.user_id == user.id
            ).first()
            
            if not conversation:
                raise ValueError("对话不存在或无权限访问")
            
            # 获取消息历史
            messages = db.query(Message).filter(
                Message.conversation_id == conversation_id
            ).order_by(Message.created_at.asc()).offset(offset).limit(limit).all()
            
            # 转换为字典格式
            message_list = []
            for msg in messages:
                message_list.append({
                    "id": str(msg.id),
                    "role": msg.role,
                    "content": msg.content,
                    "content_type": msg.content_type,
                    "metadata": msg.metadata,
                    "token_count": msg.token_count,
                    "created_at": msg.created_at.isoformat()
                })
            
            # 获取总消息数
            total_messages = db.query(Message).filter(
                Message.conversation_id == conversation_id
            ).count()
            
            return {
                "conversation_id": conversation_id,
                "conversation_title": conversation.title,
                "messages": message_list,
                "total_messages": total_messages,
                "offset": offset,
                "limit": limit,
                "has_more": (offset + len(messages)) < total_messages
            }
            
        except Exception as e:
            logger.error(f"获取对话历史失败: {e}")
            raise
    
    async def regenerate_response(
        self,
        user: User,
        conversation_id: str,
        message_id: str,
        db: Session
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """重新生成AI响应"""
        try:
            # 验证消息是否存在且属于用户的对话
            message = db.query(Message).join(Conversation).filter(
                Message.id == message_id,
                Conversation.user_id == user.id,
                Message.role == "user"
            ).first()
            
            if not message:
                yield {
                    "type": "error",
                    "content": "消息不存在或无权限访问",
                    "timestamp": datetime.utcnow().isoformat()
                }
                return
            
            # 删除该消息之后的所有AI响应
            db.query(Message).filter(
                Message.conversation_id == conversation_id,
                Message.created_at > message.created_at,
                Message.role == "assistant"
            ).delete()
            db.commit()
            
            # 重新生成响应
            async for chunk in self.send_message(
                user=user,
                conversation_id=conversation_id,
                content=message.content,
                message_type=message.content_type,
                metadata=message.metadata,
                db=db
            ):
                # 过滤掉用户消息确认，因为消息已存在
                if chunk.get("type") != "user_message":
                    yield chunk
            
        except Exception as e:
            logger.error(f"重新生成响应失败: {e}")
            yield {
                "type": "error",
                "content": f"重新生成响应时出错: {str(e)}",
                "timestamp": datetime.utcnow().isoformat()
            }
    
    def get_active_conversations(self) -> Dict[str, Any]:
        """获取活跃对话统计"""
        return {
            "total_active": len(self.active_conversations),
            "conversations": list(self.active_conversations.keys()),
            "timestamp": datetime.utcnow().isoformat()
        }
    
    def get_conversation_status(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """获取特定对话的状态"""
        if conversation_id in self.active_conversations:
            session_info = self.active_conversations[conversation_id].copy()
            session_info["started_at"] = session_info["started_at"].isoformat()
            session_info["duration"] = (
                datetime.utcnow() - self.active_conversations[conversation_id]["started_at"]
            ).total_seconds()
            return session_info
        return None
    
    async def cleanup_inactive_conversations(self, max_idle_minutes: int = 30):
        """清理不活跃的对话会话"""
        try:
            current_time = datetime.utcnow()
            inactive_conversations = []
            
            for conv_id, session_info in self.active_conversations.items():
                idle_time = (current_time - session_info["started_at"]).total_seconds() / 60
                if idle_time > max_idle_minutes:
                    inactive_conversations.append(conv_id)
            
            for conv_id in inactive_conversations:
                del self.active_conversations[conv_id]
                logger.info(f"清理不活跃对话: {conv_id}")
            
            return len(inactive_conversations)
            
        except Exception as e:
            logger.error(f"清理不活跃对话失败: {e}")
            return 0


# 全局聊天服务实例
chat_service = ChatService()


async def get_chat_service() -> ChatService:
    """获取聊天服务实例"""
    return chat_service