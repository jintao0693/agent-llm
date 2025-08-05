"""
WebSocket聊天端点（集成聊天服务）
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
from app.services.chat_service import get_chat_service

router = APIRouter()
logger = logging.getLogger(__name__)

# WebSocket连接管理器
class ChatConnectionManager:
    def __init__(self):
        # 存储活跃连接: {user_id: {connection_id: websocket}}
        self.active_connections: Dict[str, Dict[str, WebSocket]] = {}
        # 存储用户信息: {connection_id: user_info}
        self.user_info: Dict[str, Dict[str, Any]] = {}
        # 存储对话房间: {conversation_id: [user_ids]}
        self.conversation_rooms: Dict[str, List[str]] = {}
    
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
        
        # 从对话房间中移除用户
        for conv_id, user_list in self.conversation_rooms.items():
            if user_id in user_list:
                user_list.remove(user_id)
        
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
    
    async def join_conversation(self, user_id: str, conversation_id: str):
        """加入对话房间"""
        if conversation_id not in self.conversation_rooms:
            self.conversation_rooms[conversation_id] = []
        
        if user_id not in self.conversation_rooms[conversation_id]:
            self.conversation_rooms[conversation_id].append(user_id)
    
    async def leave_conversation(self, user_id: str, conversation_id: str):
        """离开对话房间"""
        if conversation_id in self.conversation_rooms:
            if user_id in self.conversation_rooms[conversation_id]:
                self.conversation_rooms[conversation_id].remove(user_id)
    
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
chat_manager = ChatConnectionManager()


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
    WebSocket聊天端点（集成聊天服务）
    
    - **token**: JWT访问令牌
    
    消息格式:
    ```json
    {
        "type": "start_chat|send_message|end_chat|join_conversation|leave_conversation|ping",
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
        await chat_manager.connect(websocket, user_id, connection_id, {
            "user_id": user_id,
            "username": user.username,
            "connected_at": datetime.utcnow().isoformat()
        })
        
        # 获取聊天服务
        chat_service = await get_chat_service()
        
        while True:
            try:
                # 接收消息
                data = await websocket.receive_text()
                message_data = json.loads(data)
                
                message_type = message_data.get("type")
                message_payload = message_data.get("data", {})
                
                if message_type == "ping":
                    # 心跳检测
                    await chat_manager.send_personal_message({
                        "type": "pong",
                        "timestamp": datetime.utcnow().isoformat()
                    }, user_id, connection_id)
                
                elif message_type == "start_chat":
                    # 开始聊天会话
                    await handle_start_chat(message_payload, user, chat_service, db, connection_id)
                
                elif message_type == "send_message":
                    # 发送消息
                    await handle_send_message(message_payload, user, chat_service, db, connection_id)
                
                elif message_type == "end_chat":
                    # 结束聊天会话
                    await handle_end_chat(message_payload, user, chat_service, db, connection_id)
                
                elif message_type == "join_conversation":
                    # 加入对话房间
                    conversation_id = message_payload.get("conversation_id")
                    if conversation_id:
                        await chat_manager.join_conversation(user_id, conversation_id)
                        await chat_manager.send_personal_message({
                            "type": "conversation_joined",
                            "conversation_id": conversation_id,
                            "timestamp": datetime.utcnow().isoformat()
                        }, user_id, connection_id)
                
                elif message_type == "leave_conversation":
                    # 离开对话房间
                    conversation_id = message_payload.get("conversation_id")
                    if conversation_id:
                        await chat_manager.leave_conversation(user_id, conversation_id)
                        await chat_manager.send_personal_message({
                            "type": "conversation_left",
                            "conversation_id": conversation_id,
                            "timestamp": datetime.utcnow().isoformat()
                        }, user_id, connection_id)
                
                elif message_type == "typing":
                    # 输入状态
                    await handle_typing_status(message_payload, user, db, connection_id)
                
                else:
                    # 未知消息类型
                    await chat_manager.send_personal_message({
                        "type": "error",
                        "error": f"未知的消息类型: {message_type}",
                        "timestamp": datetime.utcnow().isoformat()
                    }, user_id, connection_id)
                    
            except json.JSONDecodeError:
                await chat_manager.send_personal_message({
                    "type": "error",
                    "error": "无效的JSON格式",
                    "timestamp": datetime.utcnow().isoformat()
                }, user_id, connection_id)
            
            except Exception as e:
                logger.error(f"处理WebSocket消息时出错: {e}")
                await chat_manager.send_personal_message({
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
            chat_manager.disconnect(user_id, connection_id)


async def handle_start_chat(message_data: Dict[str, Any], user: User, chat_service, db: Session, connection_id: str):
    """处理开始聊天"""
    try:
        conversation_id = message_data.get("conversation_id")
        config_id = message_data.get("config_id")
        
        if not conversation_id:
            await chat_manager.send_personal_message({
                "type": "error",
                "error": "缺少对话ID",
                "timestamp": datetime.utcnow().isoformat()
            }, str(user.id), connection_id)
            return
        
        # 开始聊天会话
        result = await chat_service.start_conversation(
            user=user,
            conversation_id=conversation_id,
            db=db,
            config_id=config_id
        )
        
        # 加入对话房间
        await chat_manager.join_conversation(str(user.id), conversation_id)
        
        # 发送成功响应
        await chat_manager.send_personal_message({
            "type": "chat_started",
            "data": result,
            "timestamp": datetime.utcnow().isoformat()
        }, str(user.id), connection_id)
        
    except Exception as e:
        logger.error(f"开始聊天失败: {e}")
        await chat_manager.send_personal_message({
            "type": "error",
            "error": f"开始聊天失败: {str(e)}",
            "timestamp": datetime.utcnow().isoformat()
        }, str(user.id), connection_id)


async def handle_send_message(message_data: Dict[str, Any], user: User, chat_service, db: Session, connection_id: str):
    """处理发送消息"""
    try:
        conversation_id = message_data.get("conversation_id")
        content = message_data.get("content")
        message_type = message_data.get("message_type", "text")
        metadata = message_data.get("metadata", {})
        
        if not conversation_id or not content:
            await chat_manager.send_personal_message({
                "type": "error",
                "error": "缺少必要的消息参数",
                "timestamp": datetime.utcnow().isoformat()
            }, str(user.id), connection_id)
            return
        
        # 流式发送消息
        async for chunk in chat_service.send_message(
            user=user,
            conversation_id=conversation_id,
            content=content,
            message_type=message_type,
            metadata=metadata,
            db=db
        ):
            # 通过WebSocket发送流式响应
            await chat_manager.send_personal_message(chunk, str(user.id), connection_id)
        
    except Exception as e:
        logger.error(f"发送消息失败: {e}")
        await chat_manager.send_personal_message({
            "type": "error",
            "error": f"发送消息失败: {str(e)}",
            "timestamp": datetime.utcnow().isoformat()
        }, str(user.id), connection_id)


async def handle_end_chat(message_data: Dict[str, Any], user: User, chat_service, db: Session, connection_id: str):
    """处理结束聊天"""
    try:
        conversation_id = message_data.get("conversation_id")
        
        if not conversation_id:
            await chat_manager.send_personal_message({
                "type": "error",
                "error": "缺少对话ID",
                "timestamp": datetime.utcnow().isoformat()
            }, str(user.id), connection_id)
            return
        
        # 结束聊天会话
        result = await chat_service.end_conversation(
            user=user,
            conversation_id=conversation_id,
            db=db
        )
        
        # 离开对话房间
        await chat_manager.leave_conversation(str(user.id), conversation_id)
        
        # 发送成功响应
        await chat_manager.send_personal_message({
            "type": "chat_ended",
            "data": result,
            "timestamp": datetime.utcnow().isoformat()
        }, str(user.id), connection_id)
        
    except Exception as e:
        logger.error(f"结束聊天失败: {e}")
        await chat_manager.send_personal_message({
            "type": "error",
            "error": f"结束聊天失败: {str(e)}",
            "timestamp": datetime.utcnow().isoformat()
        }, str(user.id), connection_id)


async def handle_typing_status(message_data: Dict[str, Any], user: User, db: Session, connection_id: str):
    """处理输入状态"""
    try:
        conversation_id = message_data.get("conversation_id")
        is_typing = message_data.get("is_typing", False)
        
        if not conversation_id:
            return
        
        # 发送输入状态给对话房间的其他用户
        if conversation_id in chat_manager.conversation_rooms:
            for other_user_id in chat_manager.conversation_rooms[conversation_id]:
                if other_user_id != str(user.id):
                    await chat_manager.send_personal_message({
                        "type": "typing_status",
                        "conversation_id": conversation_id,
                        "user_id": str(user.id),
                        "username": user.username,
                        "is_typing": is_typing,
                        "timestamp": datetime.utcnow().isoformat()
                    }, other_user_id)
        
    except Exception as e:
        logger.error(f"处理输入状态时出错: {e}")


@router.get("/stats", summary="获取WebSocket统计信息")
async def get_websocket_stats():
    """
    获取WebSocket连接统计信息
    """
    return {
        "total_connections": chat_manager.get_total_connections(),
        "online_users": len(chat_manager.get_online_users()),
        "online_user_ids": chat_manager.get_online_users(),
        "active_conversations": len(chat_manager.conversation_rooms),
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
    for user_id in chat_manager.get_online_users():
        if await chat_manager.send_personal_message(broadcast_data, user_id):
            success_count += 1
    
    return {
        "success": True,
        "message": f"消息已发送给 {success_count} 个在线用户",
        "total_users": len(chat_manager.get_online_users())
    }