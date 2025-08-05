import { useState, useEffect, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useAuth } from '@/contexts/AuthContext'
import { useWebSocket } from '@/contexts/WebSocketContext'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { Badge } from '@/components/ui/badge'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Separator } from '@/components/ui/separator'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import {
  Send,
  Paperclip,
  Mic,
  MicOff,
  MoreVertical,
  Copy,
  Download,
  Trash2,
  Bot,
  User,
  Loader2,
  AlertCircle,
  CheckCircle,
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { useToast } from '@/hooks/use-toast'

interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
  status?: 'sending' | 'sent' | 'error'
  metadata?: {
    model?: string
    tokens?: number
    responseTime?: number
  }
}

interface Conversation {
  id: string
  title: string
  messages: Message[]
  createdAt: Date
  updatedAt: Date
}

export default function ChatPage() {
  const { conversationId } = useParams()
  const { user } = useAuth()
  const { isConnected, sendMessage, lastMessage } = useWebSocket()
  const { toast } = useToast()
  const navigate = useNavigate()

  const [conversation, setConversation] = useState<Conversation | null>(null)
  const [inputMessage, setInputMessage] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [isRecording, setIsRecording] = useState(false)
  const [isTyping, setIsTyping] = useState(false)

  const messagesEndRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  // 滚动到底部
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  // 初始化对话
  useEffect(() => {
    if (conversationId) {
      // 加载现有对话
      loadConversation(conversationId)
    } else {
      // 创建新对话
      createNewConversation()
    }
  }, [conversationId])

  // 监听WebSocket消息
  useEffect(() => {
    if (lastMessage) {
      handleWebSocketMessage(lastMessage)
    }
  }, [lastMessage])

  // 自动滚动到底部
  useEffect(() => {
    scrollToBottom()
  }, [conversation?.messages])

  const loadConversation = async (id: string) => {
    try {
      setIsLoading(true)
      // 这里应该调用API加载对话
      // const response = await fetch(`/api/v1/conversations/${id}`)
      // const data = await response.json()
      
      // 模拟数据
      const mockConversation: Conversation = {
        id,
        title: '对话 ' + id,
        messages: [
          {
            id: '1',
            role: 'user',
            content: '你好，我想了解一下React的使用方法。',
            timestamp: new Date(Date.now() - 300000),
            status: 'sent',
          },
          {
            id: '2',
            role: 'assistant',
            content: '你好！我很乐意帮助你了解React。React是一个用于构建用户界面的JavaScript库，特别适合构建单页应用程序。\n\n以下是React的一些核心概念：\n\n1. **组件（Components）**：React应用由组件构成，组件是可重用的UI片段\n2. **JSX**：一种JavaScript的语法扩展，让你可以在JavaScript中写HTML\n3. **Props**：用于在组件之间传递数据\n4. **State**：组件的内部状态管理\n\n你想了解哪个方面的内容呢？',
            timestamp: new Date(Date.now() - 290000),
            status: 'sent',
            metadata: {
              model: 'gpt-4',
              tokens: 156,
              responseTime: 1.2,
            },
          },
        ],
        createdAt: new Date(Date.now() - 300000),
        updatedAt: new Date(Date.now() - 290000),
      }
      
      setConversation(mockConversation)
    } catch (error) {
      console.error('加载对话失败:', error)
      toast({
        title: '加载失败',
        description: '无法加载对话内容，请稍后重试',
        variant: 'destructive',
      })
    } finally {
      setIsLoading(false)
    }
  }

  const createNewConversation = () => {
    const newConversation: Conversation = {
      id: 'new',
      title: '新对话',
      messages: [],
      createdAt: new Date(),
      updatedAt: new Date(),
    }
    setConversation(newConversation)
  }

  const handleWebSocketMessage = (message: any) => {
    try {
      const data = JSON.parse(message.data)
      
      if (data.type === 'message') {
        // 处理新消息
        setConversation(prev => {
          if (!prev) return prev
          
          const updatedMessages = [...prev.messages]
          const messageIndex = updatedMessages.findIndex(m => m.id === data.message.id)
          
          if (messageIndex >= 0) {
            // 更新现有消息
            updatedMessages[messageIndex] = {
              ...updatedMessages[messageIndex],
              ...data.message,
              timestamp: new Date(data.message.timestamp),
            }
          } else {
            // 添加新消息
            updatedMessages.push({
              ...data.message,
              timestamp: new Date(data.message.timestamp),
            })
          }
          
          return {
            ...prev,
            messages: updatedMessages,
            updatedAt: new Date(),
          }
        })
        
        setIsTyping(false)
      } else if (data.type === 'typing') {
        setIsTyping(data.isTyping)
      } else if (data.type === 'error') {
        toast({
          title: '消息发送失败',
          description: data.message || '发送消息时出现错误',
          variant: 'destructive',
        })
        setIsTyping(false)
      }
    } catch (error) {
      console.error('处理WebSocket消息失败:', error)
    }
  }

  const handleSendMessage = async () => {
    if (!inputMessage.trim() || !isConnected) return

    const messageContent = inputMessage.trim()
    setInputMessage('')

    // 创建用户消息
    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: messageContent,
      timestamp: new Date(),
      status: 'sending',
    }

    // 添加到对话中
    setConversation(prev => {
      if (!prev) return prev
      return {
        ...prev,
        messages: [...prev.messages, userMessage],
        updatedAt: new Date(),
      }
    })

    try {
      // 通过WebSocket发送消息
      await sendMessage({
        type: 'chat',
        conversationId: conversation?.id,
        message: messageContent,
        timestamp: new Date().toISOString(),
      })

      // 更新消息状态为已发送
      setConversation(prev => {
        if (!prev) return prev
        const updatedMessages = prev.messages.map(msg =>
          msg.id === userMessage.id ? { ...msg, status: 'sent' as const } : msg
        )
        return { ...prev, messages: updatedMessages }
      })

      setIsTyping(true)
    } catch (error) {
      console.error('发送消息失败:', error)
      
      // 更新消息状态为错误
      setConversation(prev => {
        if (!prev) return prev
        const updatedMessages = prev.messages.map(msg =>
          msg.id === userMessage.id ? { ...msg, status: 'error' as const } : msg
        )
        return { ...prev, messages: updatedMessages }
      })

      toast({
        title: '发送失败',
        description: '消息发送失败，请检查网络连接',
        variant: 'destructive',
      })
    }
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSendMessage()
    }
  }

  const handleCopyMessage = (content: string) => {
    navigator.clipboard.writeText(content)
    toast({
      title: '已复制',
      description: '消息内容已复制到剪贴板',
    })
  }

  const handleDeleteMessage = (messageId: string) => {
    setConversation(prev => {
      if (!prev) return prev
      return {
        ...prev,
        messages: prev.messages.filter(msg => msg.id !== messageId),
        updatedAt: new Date(),
      }
    })
  }

  const getMessageStatusIcon = (status?: string) => {
    switch (status) {
      case 'sending':
        return <Loader2 className="w-3 h-3 animate-spin text-muted-foreground" />
      case 'sent':
        return <CheckCircle className="w-3 h-3 text-green-500" />
      case 'error':
        return <AlertCircle className="w-3 h-3 text-red-500" />
      default:
        return null
    }
  }

  const formatTimestamp = (timestamp: Date) => {
    return timestamp.toLocaleTimeString('zh-CN', {
      hour: '2-digit',
      minute: '2-digit',
    })
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="flex flex-col items-center space-y-4">
          <Loader2 className="h-8 w-8 animate-spin text-primary" />
          <p className="text-sm text-muted-foreground">正在加载对话...</p>
        </div>
      </div>
    )
  }

  if (!conversation) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <p className="text-lg font-medium">对话不存在</p>
          <p className="text-sm text-muted-foreground mt-2">
            请检查链接是否正确，或创建新的对话
          </p>
          <Button className="mt-4" onClick={() => navigate('/chat')}>
            开始新对话
          </Button>
        </div>
      </div>
    )
  }

  return (
    <div className="flex flex-col h-[calc(100vh-8rem)]">
      {/* 对话头部 */}
      <Card className="mb-4">
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-primary/10 rounded-lg flex items-center justify-center">
                <Bot className="w-5 h-5 text-primary" />
              </div>
              <div>
                <CardTitle className="text-lg">{conversation.title}</CardTitle>
                <p className="text-sm text-muted-foreground">
                  {conversation.messages.length} 条消息 • 
                  {isConnected ? (
                    <span className="text-green-600 ml-1">已连接</span>
                  ) : (
                    <span className="text-red-600 ml-1">未连接</span>
                  )}
                </p>
              </div>
            </div>
            
            <div className="flex items-center space-x-2">
              <Badge variant="secondary">
                {conversation.messages.filter(m => m.role === 'assistant').length} 回复
              </Badge>
              
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button variant="ghost" size="sm">
                    <MoreVertical className="w-4 h-4" />
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end">
                  <DropdownMenuItem>
                    <Download className="w-4 h-4 mr-2" />
                    导出对话
                  </DropdownMenuItem>
                  <DropdownMenuItem>
                    <Copy className="w-4 h-4 mr-2" />
                    复制链接
                  </DropdownMenuItem>
                  <Separator />
                  <DropdownMenuItem className="text-red-600">
                    <Trash2 className="w-4 h-4 mr-2" />
                    删除对话
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            </div>
          </div>
        </CardHeader>
      </Card>

      {/* 消息区域 */}
      <Card className="flex-1 flex flex-col">
        <CardContent className="flex-1 p-0">
          <ScrollArea className="h-full p-4">
            <div className="space-y-4">
              {conversation.messages.length === 0 ? (
                <div className="text-center py-12">
                  <Bot className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
                  <h3 className="text-lg font-medium">开始对话</h3>
                  <p className="text-sm text-muted-foreground mt-2">
                    向AI助手发送消息开始对话
                  </p>
                </div>
              ) : (
                conversation.messages.map((message) => (
                  <div
                    key={message.id}
                    className={cn(
                      "flex items-start space-x-3",
                      message.role === 'user' ? 'flex-row-reverse space-x-reverse' : ''
                    )}
                  >
                    {/* 头像 */}
                    <Avatar className="w-8 h-8">
                      {message.role === 'user' ? (
                        <>
                          <AvatarImage src={user?.avatar_url} />
                          <AvatarFallback>
                            <User className="w-4 h-4" />
                          </AvatarFallback>
                        </>
                      ) : (
                        <AvatarFallback className="bg-primary/10">
                          <Bot className="w-4 h-4 text-primary" />
                        </AvatarFallback>
                      )}
                    </Avatar>

                    {/* 消息内容 */}
                    <div
                      className={cn(
                        "flex-1 max-w-[80%]",
                        message.role === 'user' ? 'text-right' : ''
                      )}
                    >
                      <div
                        className={cn(
                          "rounded-lg px-4 py-2 text-sm",
                          message.role === 'user'
                            ? 'bg-primary text-primary-foreground ml-auto inline-block'
                            : 'bg-muted'
                        )}
                      >
                        <div className="whitespace-pre-wrap">{message.content}</div>
                        
                        {/* 消息元数据 */}
                        {message.metadata && (
                          <div className="text-xs opacity-70 mt-2 pt-2 border-t border-current/20">
                            {message.metadata.model && (
                              <span>模型: {message.metadata.model}</span>
                            )}
                            {message.metadata.tokens && (
                              <span className="ml-2">令牌: {message.metadata.tokens}</span>
                            )}
                            {message.metadata.responseTime && (
                              <span className="ml-2">
                                响应时间: {message.metadata.responseTime}s
                              </span>
                            )}
                          </div>
                        )}
                      </div>

                      {/* 时间戳和状态 */}
                      <div
                        className={cn(
                          "flex items-center mt-1 text-xs text-muted-foreground",
                          message.role === 'user' ? 'justify-end' : 'justify-start'
                        )}
                      >
                        <span>{formatTimestamp(message.timestamp)}</span>
                        {message.role === 'user' && (
                          <span className="ml-2">
                            {getMessageStatusIcon(message.status)}
                          </span>
                        )}
                        
                        {/* 消息操作 */}
                        <DropdownMenu>
                          <DropdownMenuTrigger asChild>
                            <Button
                              variant="ghost"
                              size="sm"
                              className="ml-2 h-6 w-6 p-0 opacity-0 group-hover:opacity-100"
                            >
                              <MoreVertical className="w-3 h-3" />
                            </Button>
                          </DropdownMenuTrigger>
                          <DropdownMenuContent align="end">
                            <DropdownMenuItem
                              onClick={() => handleCopyMessage(message.content)}
                            >
                              <Copy className="w-4 h-4 mr-2" />
                              复制
                            </DropdownMenuItem>
                            <DropdownMenuItem
                              onClick={() => handleDeleteMessage(message.id)}
                              className="text-red-600"
                            >
                              <Trash2 className="w-4 h-4 mr-2" />
                              删除
                            </DropdownMenuItem>
                          </DropdownMenuContent>
                        </DropdownMenu>
                      </div>
                    </div>
                  </div>
                ))
              )}

              {/* 正在输入指示器 */}
              {isTyping && (
                <div className="flex items-start space-x-3">
                  <Avatar className="w-8 h-8">
                    <AvatarFallback className="bg-primary/10">
                      <Bot className="w-4 h-4 text-primary" />
                    </AvatarFallback>
                  </Avatar>
                  <div className="bg-muted rounded-lg px-4 py-2">
                    <div className="flex space-x-1">
                      <div className="w-2 h-2 bg-current rounded-full animate-bounce" />
                      <div className="w-2 h-2 bg-current rounded-full animate-bounce delay-100" />
                      <div className="w-2 h-2 bg-current rounded-full animate-bounce delay-200" />
                    </div>
                  </div>
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>
          </ScrollArea>
        </CardContent>

        {/* 输入区域 */}
        <div className="border-t p-4">
          <div className="flex items-end space-x-2">
            <div className="flex-1">
              <Input
                ref={inputRef}
                value={inputMessage}
                onChange={(e) => setInputMessage(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder={
                  isConnected 
                    ? "输入消息..." 
                    : "连接断开，无法发送消息"
                }
                disabled={!isConnected}
                className="min-h-[40px] resize-none"
              />
            </div>
            
            <div className="flex items-center space-x-1">
              <Button
                variant="ghost"
                size="sm"
                disabled={!isConnected}
              >
                <Paperclip className="w-4 h-4" />
              </Button>
              
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setIsRecording(!isRecording)}
                disabled={!isConnected}
                className={cn(
                  isRecording && "text-red-500"
                )}
              >
                {isRecording ? (
                  <MicOff className="w-4 h-4" />
                ) : (
                  <Mic className="w-4 h-4" />
                )}
              </Button>
              
              <Button
                onClick={handleSendMessage}
                disabled={!inputMessage.trim() || !isConnected}
                size="sm"
              >
                <Send className="w-4 h-4" />
              </Button>
            </div>
          </div>
        </div>
      </Card>
    </div>
  )
}