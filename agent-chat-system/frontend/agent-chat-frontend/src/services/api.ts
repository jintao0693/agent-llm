// API服务配置和请求函数
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1'

// 请求配置
const defaultHeaders = {
  'Content-Type': 'application/json',
}

// 获取认证头
const getAuthHeaders = () => {
  const token = localStorage.getItem('access_token')
  return token ? { Authorization: `Bearer ${token}` } : {}
}

// 通用请求函数
async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE_URL}${endpoint}`
  
  const config: RequestInit = {
    ...options,
    headers: {
      ...defaultHeaders,
      ...getAuthHeaders(),
      ...options.headers,
    },
  }

  try {
    const response = await fetch(url, config)
    
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}))
      throw new Error(errorData.detail || `HTTP ${response.status}: ${response.statusText}`)
    }

    return await response.json()
  } catch (error) {
    console.error('API请求失败:', error)
    throw error
  }
}

// 认证相关API
export const authAPI = {
  // 登录
  login: async (email: string, password: string) => {
    const formData = new FormData()
    formData.append('username', email)
    formData.append('password', password)
    
    return apiRequest<{
      access_token: string
      refresh_token: string
      token_type: string
      user: any
    }>('/auth/login', {
      method: 'POST',
      headers: {}, // 不使用默认的JSON头
      body: formData,
    })
  },

  // 注册
  register: async (userData: {
    username: string
    email: string
    password: string
    full_name?: string
  }) => {
    return apiRequest<{ user: any }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(userData),
    })
  },

  // 刷新令牌
  refreshToken: async (refreshToken: string) => {
    return apiRequest<{
      access_token: string
      refresh_token: string
      token_type: string
    }>('/auth/refresh', {
      method: 'POST',
      body: JSON.stringify({ refresh_token: refreshToken }),
    })
  },

  // 登出
  logout: async () => {
    return apiRequest<{ message: string }>('/auth/logout', {
      method: 'POST',
    })
  },

  // 获取当前用户信息
  getCurrentUser: async () => {
    return apiRequest<{ user: any }>('/auth/me')
  },
}

// 对话相关API
export const conversationAPI = {
  // 获取对话列表
  getConversations: async (params?: {
    skip?: number
    limit?: number
    search?: string
  }) => {
    const searchParams = new URLSearchParams()
    if (params?.skip) searchParams.append('skip', params.skip.toString())
    if (params?.limit) searchParams.append('limit', params.limit.toString())
    if (params?.search) searchParams.append('search', params.search)
    
    const query = searchParams.toString()
    return apiRequest<{
      conversations: any[]
      total: number
    }>(`/conversations${query ? `?${query}` : ''}`)
  },

  // 获取单个对话
  getConversation: async (conversationId: string) => {
    return apiRequest<{ conversation: any }>(`/conversations/${conversationId}`)
  },

  // 创建新对话
  createConversation: async (data: { title?: string }) => {
    return apiRequest<{ conversation: any }>('/conversations', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  },

  // 更新对话
  updateConversation: async (conversationId: string, data: { title?: string }) => {
    return apiRequest<{ conversation: any }>(`/conversations/${conversationId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    })
  },

  // 删除对话
  deleteConversation: async (conversationId: string) => {
    return apiRequest<{ message: string }>(`/conversations/${conversationId}`, {
      method: 'DELETE',
    })
  },
}

// 消息相关API
export const messageAPI = {
  // 获取对话消息
  getMessages: async (conversationId: string, params?: {
    skip?: number
    limit?: number
  }) => {
    const searchParams = new URLSearchParams()
    if (params?.skip) searchParams.append('skip', params.skip.toString())
    if (params?.limit) searchParams.append('limit', params.limit.toString())
    
    const query = searchParams.toString()
    return apiRequest<{
      messages: any[]
      total: number
    }>(`/conversations/${conversationId}/messages${query ? `?${query}` : ''}`)
  },

  // 发送消息
  sendMessage: async (conversationId: string, content: string) => {
    return apiRequest<{ message: any }>(`/conversations/${conversationId}/messages`, {
      method: 'POST',
      body: JSON.stringify({ content }),
    })
  },

  // 删除消息
  deleteMessage: async (conversationId: string, messageId: string) => {
    return apiRequest<{ message: string }>(`/conversations/${conversationId}/messages/${messageId}`, {
      method: 'DELETE',
    })
  },
}

// MCP配置相关API
export const mcpAPI = {
  // 获取MCP配置列表
  getConfigs: async () => {
    return apiRequest<{ configs: any[] }>('/mcp/configs')
  },

  // 获取单个MCP配置
  getConfig: async (configId: string) => {
    return apiRequest<{ config: any }>(`/mcp/configs/${configId}`)
  },

  // 创建MCP配置
  createConfig: async (data: {
    name: string
    type: string
    config_data: any
    description?: string
  }) => {
    return apiRequest<{ config: any }>('/mcp/configs', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  },

  // 更新MCP配置
  updateConfig: async (configId: string, data: {
    name?: string
    type?: string
    config_data?: any
    description?: string
    is_active?: boolean
  }) => {
    return apiRequest<{ config: any }>(`/mcp/configs/${configId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    })
  },

  // 删除MCP配置
  deleteConfig: async (configId: string) => {
    return apiRequest<{ message: string }>(`/mcp/configs/${configId}`, {
      method: 'DELETE',
    })
  },

  // 获取MCP工具列表
  getTools: async (configId: string) => {
    return apiRequest<{ tools: any[] }>(`/mcp/configs/${configId}/tools`)
  },

  // 测试MCP配置
  testConfig: async (configId: string) => {
    return apiRequest<{ result: any }>(`/mcp/configs/${configId}/test`, {
      method: 'POST',
    })
  },
}

// 聊天相关API
export const chatAPI = {
  // 发送聊天消息
  sendChatMessage: async (data: {
    conversation_id?: string
    message: string
    stream?: boolean
  }) => {
    return apiRequest<{ response: any }>('/chat/send', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  },

  // 获取聊天历史
  getChatHistory: async (conversationId: string) => {
    return apiRequest<{ history: any[] }>(`/chat/history/${conversationId}`)
  },

  // 清除聊天历史
  clearChatHistory: async (conversationId: string) => {
    return apiRequest<{ message: string }>(`/chat/history/${conversationId}`, {
      method: 'DELETE',
    })
  },
}

// 用户相关API
export const userAPI = {
  // 获取用户资料
  getProfile: async () => {
    return apiRequest<{ user: any }>('/users/me')
  },

  // 更新用户资料
  updateProfile: async (data: {
    full_name?: string
    avatar_url?: string
  }) => {
    return apiRequest<{ user: any }>('/users/me', {
      method: 'PUT',
      body: JSON.stringify(data),
    })
  },

  // 修改密码
  changePassword: async (data: {
    current_password: string
    new_password: string
  }) => {
    return apiRequest<{ message: string }>('/users/me/password', {
      method: 'PUT',
      body: JSON.stringify(data),
    })
  },

  // 获取用户统计信息
  getStats: async () => {
    return apiRequest<{
      total_conversations: number
      total_messages: number
      created_at: string
    }>('/users/me/stats')
  },
}

// WebSocket连接管理
export class WebSocketManager {
  private ws: WebSocket | null = null
  private reconnectAttempts = 0
  private maxReconnectAttempts = 5
  private reconnectDelay = 1000
  private messageHandlers: ((message: MessageEvent) => void)[] = []
  private connectionHandlers: {
    onOpen?: () => void
    onClose?: () => void
    onError?: (error: Event) => void
  } = {}

  constructor(private url: string) {}

  connect(token?: string) {
    const wsUrl = token 
      ? `${this.url}?token=${token}`
      : this.url

    this.ws = new WebSocket(wsUrl)

    this.ws.onopen = () => {
      console.log('WebSocket连接已建立')
      this.reconnectAttempts = 0
      this.connectionHandlers.onOpen?.()
    }

    this.ws.onmessage = (event) => {
      this.messageHandlers.forEach(handler => handler(event))
    }

    this.ws.onclose = () => {
      console.log('WebSocket连接已关闭')
      this.connectionHandlers.onClose?.()
      this.attemptReconnect(token)
    }

    this.ws.onerror = (error) => {
      console.error('WebSocket错误:', error)
      this.connectionHandlers.onError?.(error)
    }
  }

  private attemptReconnect(token?: string) {
    if (this.reconnectAttempts < this.maxReconnectAttempts) {
      this.reconnectAttempts++
      console.log(`尝试重连 (${this.reconnectAttempts}/${this.maxReconnectAttempts})`)
      
      setTimeout(() => {
        this.connect(token)
      }, this.reconnectDelay * this.reconnectAttempts)
    }
  }

  send(data: any) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(data))
    } else {
      console.error('WebSocket未连接，无法发送消息')
      throw new Error('WebSocket未连接')
    }
  }

  addMessageHandler(handler: (message: MessageEvent) => void) {
    this.messageHandlers.push(handler)
  }

  removeMessageHandler(handler: (message: MessageEvent) => void) {
    const index = this.messageHandlers.indexOf(handler)
    if (index > -1) {
      this.messageHandlers.splice(index, 1)
    }
  }

  setConnectionHandlers(handlers: {
    onOpen?: () => void
    onClose?: () => void
    onError?: (error: Event) => void
  }) {
    this.connectionHandlers = handlers
  }

  disconnect() {
    if (this.ws) {
      this.ws.close()
      this.ws = null
    }
  }

  get isConnected() {
    return this.ws?.readyState === WebSocket.OPEN
  }

  get isConnecting() {
    return this.ws?.readyState === WebSocket.CONNECTING
  }
}

// 导出WebSocket管理器实例
export const wsManager = new WebSocketManager(
  process.env.REACT_APP_WS_URL || 'ws://localhost:8000/api/v1/ws/chat'
)