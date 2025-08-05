import React, { createContext, useContext, useState, useEffect, useRef, ReactNode } from 'react'
import { useAuth } from './AuthContext'
import { useToast } from '@/hooks/use-toast'

// 类型定义
interface WebSocketMessage {
  type: string
  data?: any
  message?: string
  timestamp?: string
  [key: string]: any
}

interface WebSocketContextType {
  isConnected: boolean
  isConnecting: boolean
  connectionError: string | null
  sendMessage: (message: WebSocketMessage) => void
  startChat: (conversationId: string, configId?: string) => void
  sendChatMessage: (conversationId: string, content: string, messageType?: string, metadata?: any) => void
  endChat: (conversationId: string) => void
  joinConversation: (conversationId: string) => void
  leaveConversation: (conversationId: string) => void
  onMessage: (callback: (message: WebSocketMessage) => void) => () => void
  reconnect: () => void
}

// 创建上下文
const WebSocketContext = createContext<WebSocketContextType | undefined>(undefined)

// WebSocket基础URL
const WS_BASE_URL = import.meta.env.VITE_WS_BASE_URL || 'ws://localhost:8000/ws'

// WebSocketProvider组件
export function WebSocketProvider({ children }: { children: ReactNode }) {
  const { token, isAuthenticated } = useAuth()
  const { toast } = useToast()
  
  const [isConnected, setIsConnected] = useState(false)
  const [isConnecting, setIsConnecting] = useState(false)
  const [connectionError, setConnectionError] = useState<string | null>(null)
  
  const wsRef = useRef<WebSocket | null>(null)
  const messageCallbacksRef = useRef<Set<(message: WebSocketMessage) => void>>(new Set())
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null)
  const reconnectAttemptsRef = useRef(0)
  const maxReconnectAttempts = 5
  const reconnectDelay = 3000

  // 连接WebSocket
  const connect = () => {
    if (!isAuthenticated || !token || isConnecting) {
      return
    }

    setIsConnecting(true)
    setConnectionError(null)

    try {
      const wsUrl = `${WS_BASE_URL}/chat/${token}`
      const ws = new WebSocket(wsUrl)
      
      ws.onopen = () => {
        console.log('WebSocket连接已建立')
        setIsConnected(true)
        setIsConnecting(false)
        setConnectionError(null)
        reconnectAttemptsRef.current = 0
        
        // 发送心跳
        startHeartbeat()
        
        toast({
          title: "连接成功",
          description: "实时通信已建立",
        })
      }

      ws.onmessage = (event) => {
        try {
          const message: WebSocketMessage = JSON.parse(event.data)
          console.log('收到WebSocket消息:', message)
          
          // 通知所有监听器
          messageCallbacksRef.current.forEach(callback => {
            try {
              callback(message)
            } catch (error) {
              console.error('消息回调执行失败:', error)
            }
          })
          
          // 处理特定类型的消息
          handleSpecialMessages(message)
        } catch (error) {
          console.error('解析WebSocket消息失败:', error)
        }
      }

      ws.onclose = (event) => {
        console.log('WebSocket连接已关闭:', event.code, event.reason)
        setIsConnected(false)
        setIsConnecting(false)
        wsRef.current = null
        
        // 停止心跳
        stopHeartbeat()
        
        // 如果不是主动关闭，尝试重连
        if (event.code !== 1000 && reconnectAttemptsRef.current < maxReconnectAttempts) {
          scheduleReconnect()
        } else if (reconnectAttemptsRef.current >= maxReconnectAttempts) {
          setConnectionError('连接失败，已达到最大重试次数')
          toast({
            title: "连接失败",
            description: "无法建立实时通信连接",
            variant: "destructive",
          })
        }
      }

      ws.onerror = (error) => {
        console.error('WebSocket错误:', error)
        setConnectionError('WebSocket连接错误')
        setIsConnecting(false)
      }

      wsRef.current = ws
    } catch (error) {
      console.error('创建WebSocket连接失败:', error)
      setConnectionError('创建连接失败')
      setIsConnecting(false)
    }
  }

  // 断开连接
  const disconnect = () => {
    if (wsRef.current) {
      wsRef.current.close(1000, '主动断开连接')
      wsRef.current = null
    }
    
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current)
      reconnectTimeoutRef.current = null
    }
    
    stopHeartbeat()
    setIsConnected(false)
    setIsConnecting(false)
    setConnectionError(null)
  }

  // 安排重连
  const scheduleReconnect = () => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current)
    }
    
    reconnectAttemptsRef.current++
    console.log(`安排重连，第${reconnectAttemptsRef.current}次尝试`)
    
    reconnectTimeoutRef.current = setTimeout(() => {
      if (isAuthenticated && token) {
        connect()
      }
    }, reconnectDelay)
  }

  // 心跳相关
  const heartbeatIntervalRef = useRef<NodeJS.Timeout | null>(null)
  
  const startHeartbeat = () => {
    heartbeatIntervalRef.current = setInterval(() => {
      if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
        sendMessage({ type: 'ping' })
      }
    }, 30000) // 30秒心跳
  }
  
  const stopHeartbeat = () => {
    if (heartbeatIntervalRef.current) {
      clearInterval(heartbeatIntervalRef.current)
      heartbeatIntervalRef.current = null
    }
  }

  // 处理特殊消息
  const handleSpecialMessages = (message: WebSocketMessage) => {
    switch (message.type) {
      case 'connection':
        if (message.status === 'connected') {
          console.log('WebSocket连接确认')
        }
        break
      
      case 'error':
        toast({
          title: "通信错误",
          description: message.error || message.content || '未知错误',
          variant: "destructive",
        })
        break
      
      case 'chat_started':
        toast({
          title: "对话已开始",
          description: "实时对话会话已建立",
        })
        break
      
      case 'chat_ended':
        toast({
          title: "对话已结束",
          description: "对话会话已关闭",
        })
        break
      
      default:
        // 其他消息类型由具体组件处理
        break
    }
  }

  // 发送消息
  const sendMessage = (message: WebSocketMessage) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      try {
        wsRef.current.send(JSON.stringify(message))
        console.log('发送WebSocket消息:', message)
      } catch (error) {
        console.error('发送WebSocket消息失败:', error)
        toast({
          title: "发送失败",
          description: "消息发送失败，请检查连接",
          variant: "destructive",
        })
      }
    } else {
      console.warn('WebSocket未连接，无法发送消息')
      toast({
        title: "连接断开",
        description: "请等待连接恢复后重试",
        variant: "destructive",
      })
    }
  }

  // 开始聊天
  const startChat = (conversationId: string, configId?: string) => {
    sendMessage({
      type: 'start_chat',
      data: {
        conversation_id: conversationId,
        config_id: configId
      }
    })
  }

  // 发送聊天消息
  const sendChatMessage = (
    conversationId: string, 
    content: string, 
    messageType: string = 'text', 
    metadata: any = {}
  ) => {
    sendMessage({
      type: 'send_message',
      data: {
        conversation_id: conversationId,
        content,
        message_type: messageType,
        metadata
      }
    })
  }

  // 结束聊天
  const endChat = (conversationId: string) => {
    sendMessage({
      type: 'end_chat',
      data: {
        conversation_id: conversationId
      }
    })
  }

  // 加入对话房间
  const joinConversation = (conversationId: string) => {
    sendMessage({
      type: 'join_conversation',
      data: {
        conversation_id: conversationId
      }
    })
  }

  // 离开对话房间
  const leaveConversation = (conversationId: string) => {
    sendMessage({
      type: 'leave_conversation',
      data: {
        conversation_id: conversationId
      }
    })
  }

  // 注册消息监听器
  const onMessage = (callback: (message: WebSocketMessage) => void) => {
    messageCallbacksRef.current.add(callback)
    
    // 返回取消监听的函数
    return () => {
      messageCallbacksRef.current.delete(callback)
    }
  }

  // 手动重连
  const reconnect = () => {
    disconnect()
    reconnectAttemptsRef.current = 0
    setTimeout(() => {
      if (isAuthenticated && token) {
        connect()
      }
    }, 1000)
  }

  // 监听认证状态变化
  useEffect(() => {
    if (isAuthenticated && token) {
      connect()
    } else {
      disconnect()
    }
    
    return () => {
      disconnect()
    }
  }, [isAuthenticated, token])

  // 组件卸载时清理
  useEffect(() => {
    return () => {
      disconnect()
    }
  }, [])

  // 提供上下文值
  const contextValue: WebSocketContextType = {
    isConnected,
    isConnecting,
    connectionError,
    sendMessage,
    startChat,
    sendChatMessage,
    endChat,
    joinConversation,
    leaveConversation,
    onMessage,
    reconnect,
  }

  return (
    <WebSocketContext.Provider value={contextValue}>
      {children}
    </WebSocketContext.Provider>
  )
}

// 自定义hook
export function useWebSocket() {
  const context = useContext(WebSocketContext)
  if (context === undefined) {
    throw new Error('useWebSocket必须在WebSocketProvider内部使用')
  }
  return context
}

// 导出类型
export type { WebSocketMessage, WebSocketContextType }