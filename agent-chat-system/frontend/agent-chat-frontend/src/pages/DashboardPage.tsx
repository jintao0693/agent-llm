import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '@/contexts/AuthContext'
import { useWebSocket } from '@/contexts/WebSocketContext'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import {
  MessageSquare,
  History,
  Settings,
  Users,
  Activity,
  TrendingUp,
  Clock,
  Zap,
  Plus,
  ArrowRight,
} from 'lucide-react'

// 模拟数据
const mockStats = {
  totalConversations: 156,
  totalMessages: 2847,
  activeUsers: 23,
  systemUptime: '99.9%',
  avgResponseTime: '1.2s',
  todayConversations: 12,
  weeklyGrowth: 15.3,
}

const recentConversations = [
  {
    id: '1',
    title: '关于React开发的讨论',
    lastMessage: '感谢您的详细解答，这对我很有帮助。',
    timestamp: '2分钟前',
    messageCount: 15,
  },
  {
    id: '2',
    title: 'Python数据分析问题',
    lastMessage: '我需要处理一个大型数据集...',
    timestamp: '10分钟前',
    messageCount: 8,
  },
  {
    id: '3',
    title: '机器学习模型优化',
    lastMessage: '模型的准确率还需要进一步提升。',
    timestamp: '1小时前',
    messageCount: 23,
  },
]

const quickActions = [
  {
    title: '开始新对话',
    description: '与AI助手开始一个新的对话',
    icon: MessageSquare,
    action: '/chat',
    color: 'bg-blue-500',
  },
  {
    title: '查看历史',
    description: '浏览您的对话历史记录',
    icon: History,
    action: '/history',
    color: 'bg-green-500',
  },
  {
    title: 'MCP配置',
    description: '管理模型配置和参数',
    icon: Settings,
    action: '/mcp',
    color: 'bg-purple-500',
  },
]

export default function DashboardPage() {
  const { user } = useAuth()
  const { isConnected, isConnecting } = useWebSocket()
  const navigate = useNavigate()
  const [currentTime, setCurrentTime] = useState(new Date())

  // 更新当前时间
  useEffect(() => {
    const timer = setInterval(() => {
      setCurrentTime(new Date())
    }, 1000)

    return () => clearInterval(timer)
  }, [])

  const getGreeting = () => {
    const hour = currentTime.getHours()
    if (hour < 12) return '早上好'
    if (hour < 18) return '下午好'
    return '晚上好'
  }

  const getConnectionStatusColor = () => {
    if (isConnected) return 'bg-green-500'
    if (isConnecting) return 'bg-yellow-500'
    return 'bg-red-500'
  }

  return (
    <div className="space-y-8">
      {/* 欢迎区域 */}
      <div className="flex flex-col space-y-4 md:flex-row md:items-center md:justify-between md:space-y-0">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">
            {getGreeting()}，{user?.full_name || user?.username}！
          </h1>
          <p className="text-muted-foreground">
            欢迎回到Agent对话系统，今天是 {currentTime.toLocaleDateString('zh-CN', {
              year: 'numeric',
              month: 'long',
              day: 'numeric',
              weekday: 'long'
            })}
          </p>
        </div>
        
        <div className="flex items-center space-x-4">
          {/* 连接状态 */}
          <div className="flex items-center space-x-2">
            <div className={`w-2 h-2 rounded-full ${getConnectionStatusColor()}`} />
            <span className="text-sm text-muted-foreground">
              {isConnected ? '实时连接正常' : isConnecting ? '连接中...' : '连接断开'}
            </span>
          </div>
          
          <Button onClick={() => navigate('/chat')}>
            <Plus className="w-4 h-4 mr-2" />
            新建对话
          </Button>
        </div>
      </div>

      {/* 统计卡片 */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">总对话数</CardTitle>
            <MessageSquare className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{mockStats.totalConversations}</div>
            <p className="text-xs text-muted-foreground">
              今日新增 {mockStats.todayConversations} 个
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">总消息数</CardTitle>
            <Activity className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{mockStats.totalMessages.toLocaleString()}</div>
            <p className="text-xs text-muted-foreground">
              <TrendingUp className="inline w-3 h-3 mr-1" />
              周增长 {mockStats.weeklyGrowth}%
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">平均响应时间</CardTitle>
            <Clock className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{mockStats.avgResponseTime}</div>
            <p className="text-xs text-muted-foreground">
              系统运行时间 {mockStats.systemUptime}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">在线用户</CardTitle>
            <Users className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{mockStats.activeUsers}</div>
            <p className="text-xs text-muted-foreground">
              当前活跃用户数量
            </p>
          </CardContent>
        </Card>
      </div>

      {/* 主要内容区域 */}
      <div className="grid gap-6 lg:grid-cols-3">
        {/* 快速操作 */}
        <div className="lg:col-span-1">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center">
                <Zap className="w-5 h-5 mr-2" />
                快速操作
              </CardTitle>
              <CardDescription>
                常用功能快速入口
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {quickActions.map((action, index) => (
                <div
                  key={index}
                  className="flex items-center space-x-4 p-3 rounded-lg border hover:bg-accent cursor-pointer transition-colors"
                  onClick={() => navigate(action.action)}
                >
                  <div className={`p-2 rounded-md ${action.color}`}>
                    <action.icon className="w-4 h-4 text-white" />
                  </div>
                  <div className="flex-1">
                    <h4 className="text-sm font-medium">{action.title}</h4>
                    <p className="text-xs text-muted-foreground">{action.description}</p>
                  </div>
                  <ArrowRight className="w-4 h-4 text-muted-foreground" />
                </div>
              ))}
            </CardContent>
          </Card>
        </div>

        {/* 最近对话 */}
        <div className="lg:col-span-2">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="flex items-center">
                    <History className="w-5 h-5 mr-2" />
                    最近对话
                  </CardTitle>
                  <CardDescription>
                    您最近的对话记录
                  </CardDescription>
                </div>
                <Button variant="outline" size="sm" onClick={() => navigate('/history')}>
                  查看全部
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {recentConversations.map((conversation) => (
                  <div
                    key={conversation.id}
                    className="flex items-start space-x-4 p-3 rounded-lg border hover:bg-accent cursor-pointer transition-colors"
                    onClick={() => navigate(`/chat/${conversation.id}`)}
                  >
                    <div className="w-10 h-10 bg-primary/10 rounded-lg flex items-center justify-center">
                      <MessageSquare className="w-5 h-5 text-primary" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center justify-between">
                        <h4 className="text-sm font-medium truncate">
                          {conversation.title}
                        </h4>
                        <div className="flex items-center space-x-2">
                          <Badge variant="secondary" className="text-xs">
                            {conversation.messageCount} 条消息
                          </Badge>
                          <span className="text-xs text-muted-foreground">
                            {conversation.timestamp}
                          </span>
                        </div>
                      </div>
                      <p className="text-sm text-muted-foreground truncate mt-1">
                        {conversation.lastMessage}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>
      </div>

      {/* 系统状态 */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center">
            <Activity className="w-5 h-5 mr-2" />
            系统状态
          </CardTitle>
          <CardDescription>
            当前系统运行状态和性能指标
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium">CPU使用率</span>
                <span className="text-sm text-muted-foreground">23%</span>
              </div>
              <Progress value={23} className="h-2" />
            </div>
            
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium">内存使用率</span>
                <span className="text-sm text-muted-foreground">67%</span>
              </div>
              <Progress value={67} className="h-2" />
            </div>
            
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium">存储使用率</span>
                <span className="text-sm text-muted-foreground">45%</span>
              </div>
              <Progress value={45} className="h-2" />
            </div>
            
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium">网络延迟</span>
                <span className="text-sm text-muted-foreground">12ms</span>
              </div>
              <Progress value={12} className="h-2" />
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}