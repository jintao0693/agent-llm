"""
WebSocket相关API端点
"""

from typing import Any, Dict, List
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException, status
from fastapi.websockets import WebSocketState
from sqlalchemy.orm import Session
import json
import asyncio
import logging
from datetime import datetime

from app.core.database import get_db
from app.core.security import verify_token
from app.models.user import User
from app.models.conversation import Conversation
from app.models.message import Message

router = APIRouter()
logger = logging.getLogger(__name__)

# WebSocket连接管理器
class ConnectionManager:
    def __init__(self):
        # 存储活跃连接: {user_id: {connection_id: websocket}}
        self.active_connections: Dict[str, Dict[str, WebSocket]] = {}
        # 存储用户信息: {connection_id: user_info}
        self.user_info: Dict[str, Dict[str, Any]] = {}
    
    async def connect(self, websocket: WebSocket, user_id: str, connection_id: str, user_info: Dict[str, Any]):
        """建立WebSocket连接"""
        await websocket.accept()
        
        if user_id not in self.active_connections:
            self.active_connections[user_id] = {}
        
        self.active_connections[user_id][connection_id] = websocket
        self.user_info[connection_id] = user_info
        
        logger.info(f"用户 {user_id} 建立WebSocket连接: {connection_id}")
        
        # 发送连接成功消息
        await self.send_personal_message({
            "type": "connection",
            "status": "connected",
            "message": "WebSocket连接已建立",
            "timestamp": datetime.utcnow().isoformat()
        }, user_id, connection_id)
    
    def disconnect(self, user_id: str, connection_id: str):
        """断开WebSocket连接"""
        if user_id in self.active_connections:
            if connection_id in self.active_connections[user_id]:
                del self.active_connections[user_id][connection_id]
                
                # 如果用户没有其他连接，删除用户记录
                if not self.active_connections[user_id]:
                    del self.active_connections[user_id]
        
        if connection_id in self.user_info:
            del self.user_info[connection_id]
        
        logger.info(f"用户 {user_id} 断开WebSocket连接: {connection_id}")
    
    async def send_personal_message(self, message: Dict[str, Any], user_id: str, connection_id: str = None):
        """发送个人消息"""
        if user_id not in self.active_connections:
            return False
        
        message_str = json.dumps(message, ensure_ascii=False)
        
        if connection_id:
            # 发送给特定连接
            if connection_id in self.active_connections[user_id]:
                websocket = self.active_connections[user_id][connection_id]
                try:
                    if websocket.client_state == WebSocketState.CONNECTED:
                        await websocket.send_text(message_str)
                        return True
                except Exception as e:
                    logger.error(f"发送消息失败: {e}")
                    # 清理无效连接
                    self.disconnect(user_id, connection_id)
        else:
            # 发送给用户的所有连接
            success_count = 0
            invalid_connections = []
            
            for conn_id, websocket in self.active_connections[user_id].items():
                try:
                    if websocket.client_state == WebSocketState.CONNECTED:
                        await websocket.send_text(message_str)
                        success_count += 1
                    else:
                        invalid_connections.append(conn_id)
                except Exception as e:
                    logger.error(f"发送消息失败: {e}")
                    invalid_connections.append(conn_id)
            
            # 清理无效连接
            for conn_id in invalid_connections:
                self.disconnect(user_id, conn_id)
            
            return success_count > 0
        
        return False
    
    async def send_to_conversation(self, message: Dict[str, Any], conversation_id: str, db: Session):
        """发送消息给对话的所有参与者"""
        # 查找对话的所有者
        conversation = db.query(Conversation).filter(Conversation.id == conversation_id).first()
        if conversation:
            await self.send_personal_message(message, str(conversation.user_id))
    
    def get_user_connections(self, user_id: str) -> int:
        """获取用户连接数"""
        return len(self.active_connections.get(user_id, {}))
    
    def get_total_connections(self) -> int:
        """获取总连接数"""
        total = 0
        for connections in self.active_connections.values():
            total += len(connections)
        return total
    
    def get_online_users(self) -> List[str]:
        """获取在线用户列表"""
        return list(self.active_connections.keys())


# 全局连接管理器实例
manager = ConnectionManager()


async def get_current_user_from_token(token: str, db: Session) -> User:
    """从WebSocket令牌中获取当前用户"""
    try:
        payload = verify_token(token)
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无效的令牌")
        
        user = db.query(User).filter(User.id == user_id).first()
        if not user or not user.is_active:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户不存在或已禁用")
        
        return user
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="认证失败")


@router.websocket("/chat/{token}")
async def websocket_chat_endpoint(
    websocket: WebSocket,
    token: str,
    db: Session = Depends(get_db)
):
    """
    WebSocket聊天端点
    
    - **token**: JWT访问令牌
    
    消息格式:
    ```json
    {
        "type": "message|ping|join_conversation|leave_conversation",
        "data": {...}
    }
    ```
    """
    connection_id = f"{datetime.utcnow().timestamp()}"
    user = None
    user_id = None
    
    try:
        # 验证用户身份
        user = await get_current_user_from_token(token, db)
        user_id = str(user.id)
        
        # 建立连接
        await manager.connect(websocket, user_id, connection_id, {
            "user_id": user_id,
            "username": user.username,
            "connected_at": datetime.utcnow().isoformat()
        })
        
        # 发送在线状态更新
        await manager.send_personal_message({
            "type": "status",
            "status": "online",
            "user_id": user_id,
            "username": user.username,
            "timestamp": datetime.utcnow().isoformat()
        }, user_id, connection_id)
        
        while True:
            try:
                # 接收消息
                data = await websocket.receive_text()
                message_data = json.loads(data)
                
                message_type = message_data.get("type")
                message_payload = message_data.get("data", {})
                
                if message_type == "ping":
                    # 心跳检测
                    await manager.send_personal_message({
                        "type": "pong",
                        "timestamp": datetime.utcnow().isoformat()
                    }, user_id, connection_id)
                
                elif message_type == "message":
                    # 处理聊天消息
                    await handle_chat_message(message_payload, user, db, connection_id)
                
                elif message_type == "join_conversation":
                    # 加入对话
                    conversation_id = message_payload.get("conversation_id")
                    if conversation_id:
                        await handle_join_conversation(conversation_id, user, db, connection_id)
                
                elif message_type == "leave_conversation":
                    # 离开对话
                    conversation_id = message_payload.get("conversation_id")
                    if conversation_id:
                        await handle_leave_conversation(conversation_id, user, db, connection_id)
                
                elif message_type == "typing":
                    # 输入状态
                    await handle_typing_status(message_payload, user, db, connection_id)
                
                else:
                    # 未知消息类型
                    await manager.send_personal_message({
                        "type": "error",
                        "error": f"未知的消息类型: {message_type}",
                        "timestamp": datetime.utcnow().isoformat()
                    }, user_id, connection_id)
                    
            except json.JSONDecodeError:
                await manager.send_personal_message({
                    "type": "error",
                    "error": "无效的JSON格式",
                    "timestamp": datetime.utcnow().isoformat()
                }, user_id, connection_id)
            
            except Exception as e:
                logger.error(f"处理WebSocket消息时出错: {e}")
                await manager.send_personal_message({
                    "type": "error",
                    "error": "消息处理失败",
                    "timestamp": datetime.utcnow().isoformat()
                }, user_id, connection_id)
    
    except WebSocketDisconnect:
        logger.info(f"WebSocket连接断开: {connection_id}")
    except Exception as e:
        logger.error(f"WebSocket连接错误: {e}")
        try:
            await websocket.close(code=1000, reason="服务器错误")
        except:
            pass
    finally:
        if user_id:
            manager.disconnect(user_id, connection_id)


async def handle_chat_message(message_data: Dict[str, Any], user: User, db: Session, connection_id: str):
    """处理聊天消息"""
    try:
        conversation_id = message_data.get("conversation_id")
        content = message_data.get("content")
        message_type = message_data.get("message_type", "text")
        
        if not conversation_id or not content:
            await manager.send_personal_message({
                "type": "error",
                "error": "缺少必要的消息参数",
                "timestamp": datetime.utcnow().isoformat()
            }, str(user.id), connection_id)
            return
        
        # 验证对话是否属于当前用户
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.user_id == user.id
        ).first()
        
        if not conversation:
            await manager.send_personal_message({
                "type": "error",
                "error": "对话不存在或无权限访问",
                "timestamp": datetime.utcnow().isoformat()
            }, str(user.id), connection_id)
            return
        
        # 创建用户消息
        user_message = Message(
            conversation_id=conversation_id,
            role="user",
            content=content,
            content_type=message_type,
            metadata=message_data.get("metadata", {})
        )
        
        db.add(user_message)
        db.commit()
        db.refresh(user_message)
        
        # 发送消息确认
        await manager.send_personal_message({
            "type": "message_sent",
            "message": {
                "id": str(user_message.id),
                "conversation_id": str(conversation_id),
                "role": "user",
                "content": content,
                "content_type": message_type,
                "created_at": user_message.created_at.isoformat()
            },
            "timestamp": datetime.utcnow().isoformat()
        }, str(user.id), connection_id)
        
        # 这里应该调用AI模型生成回复
        # 目前返回模拟回复
        await simulate_ai_response(conversation_id, content, user, db, connection_id)
        
    except Exception as e:
        logger.error(f"处理聊天消息时出错: {e}")
        await manager.send_personal_message({
            "type": "error",
            "error": "消息处理失败",
            "timestamp": datetime.utcnow().isoformat()
        }, str(user.id), connection_id)


async def simulate_ai_response(conversation_id: str, user_content: str, user: User, db: Session, connection_id: str):
    """模拟AI回复（实际应该调用LangGraph）"""
    try:
        # 模拟处理延迟
        await asyncio.sleep(1)
        
        # 生成模拟回复
        ai_content = f"我收到了您的消息：「{user_content}」。这是一个模拟回复，实际系统中会调用LangGraph生成智能回复。"
        
        # 创建AI消息
        ai_message = Message(
            conversation_id=conversation_id,
            role="assistant",
            content=ai_content,
            content_type="text",
            metadata={"model": "simulated", "tokens": len(ai_content)}
        )
        
        db.add(ai_message)
        db.commit()
        db.refresh(ai_message)
        
        # 发送AI回复
        await manager.send_personal_message({
            "type": "message_received",
            "message": {
                "id": str(ai_message.id),
                "conversation_id": str(conversation_id),
                "role": "assistant",
                "content": ai_content,
                "content_type": "text",
                "created_at": ai_message.created_at.isoformat()
            },
            "timestamp": datetime.utcnow().isoformat()
        }, str(user.id), connection_id)
        
    except Exception as e:
        logger.error(f"生成AI回复时出错: {e}")


async def handle_join_conversation(conversation_id: str, user: User, db: Session, connection_id: str):
    """处理加入对话"""
    try:
        # 验证对话是否存在且有权限
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.user_id == user.id
        ).first()
        
        if not conversation:
            await manager.send_personal_message({
                "type": "error",
                "error": "对话不存在或无权限访问",
                "timestamp": datetime.utcnow().isoformat()
            }, str(user.id), connection_id)
            return
        
        # 发送加入成功消息
        await manager.send_personal_message({
            "type": "conversation_joined",
            "conversation_id": conversation_id,
            "conversation_title": conversation.title,
            "timestamp": datetime.utcnow().isoformat()
        }, str(user.id), connection_id)
        
    except Exception as e:
        logger.error(f"加入对话时出错: {e}")


async def handle_leave_conversation(conversation_id: str, user: User, db: Session, connection_id: str):
    """处理离开对话"""
    try:
        # 发送离开消息
        await manager.send_personal_message({
            "type": "conversation_left",
            "conversation_id": conversation_id,
            "timestamp": datetime.utcnow().isoformat()
        }, str(user.id), connection_id)
        
    except Exception as e:
        logger.error(f"离开对话时出错: {e}")


async def handle_typing_status(message_data: Dict[str, Any], user: User, db: Session, connection_id: str):
    """处理输入状态"""
    try:
        conversation_id = message_data.get("conversation_id")
        is_typing = message_data.get("is_typing", False)
        
        if not conversation_id:
            return
        
        # 发送输入状态给对话的其他参与者
        await manager.send_to_conversation({
            "type": "typing_status",
            "conversation_id": conversation_id,
            "user_id": str(user.id),
            "username": user.username,
            "is_typing": is_typing,
            "timestamp": datetime.utcnow().isoformat()
        }, conversation_id, db)
        
    except Exception as e:
        logger.error(f"处理输入状态时出错: {e}")


@router.get("/stats", summary="获取WebSocket统计信息")
async def get_websocket_stats():
    """
    获取WebSocket连接统计信息
    """
    return {
        "total_connections": manager.get_total_connections(),
        "online_users": len(manager.get_online_users()),
        "online_user_ids": manager.get_online_users(),
        "timestamp": datetime.utcnow().isoformat()
    }


@router.post("/broadcast", summary="广播消息")
async def broadcast_message(
    message: Dict[str, Any],
    current_user: User = Depends(get_current_user)
):
    """
    向所有在线用户广播消息（仅超级用户可用）
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    
    broadcast_data = {
        "type": "broadcast",
        "message": message,
        "from": "system",
        "timestamp": datetime.utcnow().isoformat()
    }
    
    success_count = 0
    for user_id in manager.get_online_users():
        if await manager.send_personal_message(broadcast_data, user_id):
            success_count += 1
    
    return {
        "success": True,
        "message": f"消息已发送给 {success_count} 个在线用户",
        "total_users": len(manager.get_online_users())
    }