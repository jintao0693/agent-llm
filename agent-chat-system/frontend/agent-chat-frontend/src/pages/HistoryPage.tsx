import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '@/contexts/AuthContext'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Separator } from '@/components/ui/separator'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog'
import {
  Search,
  Filter,
  Calendar,
  MessageSquare,
  Clock,
  MoreVertical,
  Eye,
  Download,
  Trash2,
  Bot,
  User,
  SortAsc,
  SortDesc,
  RefreshCw,
  Archive,
  Star,
  StarOff,
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { useToast } from '@/hooks/use-toast'
import { conversationAPI } from '@/services/api'

interface ConversationItem {
  id: string
  title: string
  preview: string
  messageCount: number
  lastMessageAt: Date
  createdAt: Date
  isStarred: boolean
  isArchived: boolean
  tags: string[]
  participants: {
    user: boolean
    assistant: boolean
  }
}

// 模拟数据
const mockConversations: ConversationItem[] = [
  {
    id: '1',
    title: 'React开发最佳实践讨论',
    preview: '我想了解一下React Hooks的使用方法和最佳实践...',
    messageCount: 24,
    lastMessageAt: new Date(Date.now() - 1000 * 60 * 30), // 30分钟前
    createdAt: new Date(Date.now() - 1000 * 60 * 60 * 2), // 2小时前
    isStarred: true,
    isArchived: false,
    tags: ['React', '前端开发'],
    participants: { user: true, assistant: true },
  },
  {
    id: '2',
    title: 'Python数据分析项目',
    preview: '需要处理一个大型CSV文件，包含用户行为数据...',
    messageCount: 18,
    lastMessageAt: new Date(Date.now() - 1000 * 60 * 60 * 2), // 2小时前
    createdAt: new Date(Date.now() - 1000 * 60 * 60 * 24), // 1天前
    isStarred: false,
    isArchived: false,
    tags: ['Python', '数据分析'],
    participants: { user: true, assistant: true },
  },
  {
    id: '3',
    title: '机器学习模型优化',
    preview: '当前模型的准确率只有85%，需要进一步优化...',
    messageCount: 32,
    lastMessageAt: new Date(Date.now() - 1000 * 60 * 60 * 6), // 6小时前
    createdAt: new Date(Date.now() - 1000 * 60 * 60 * 24 * 3), // 3天前
    isStarred: true,
    isArchived: false,
    tags: ['机器学习', 'AI'],
    participants: { user: true, assistant: true },
  },
  {
    id: '4',
    title: 'API设计规范讨论',
    preview: '关于RESTful API的设计原则和最佳实践...',
    messageCount: 15,
    lastMessageAt: new Date(Date.now() - 1000 * 60 * 60 * 24), // 1天前
    createdAt: new Date(Date.now() - 1000 * 60 * 60 * 24 * 5), // 5天前
    isStarred: false,
    isArchived: true,
    tags: ['API', '后端开发'],
    participants: { user: true, assistant: true },
  },
]

const sortOptions = [
  { value: 'lastMessage', label: '最近消息' },
  { value: 'created', label: '创建时间' },
  { value: 'messageCount', label: '消息数量' },
  { value: 'title', label: '标题' },
]

const filterOptions = [
  { value: 'all', label: '全部对话' },
  { value: 'starred', label: '已收藏' },
  { value: 'archived', label: '已归档' },
  { value: 'recent', label: '最近7天' },
]

export default function HistoryPage() {
  const { user } = useAuth()
  const { toast } = useToast()
  const navigate = useNavigate()

  const [conversations, setConversations] = useState<ConversationItem[]>(mockConversations)
  const [filteredConversations, setFilteredConversations] = useState<ConversationItem[]>(mockConversations)
  const [searchQuery, setSearchQuery] = useState('')
  const [sortBy, setSortBy] = useState('lastMessage')
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc')
  const [filterBy, setFilterBy] = useState('all')
  const [selectedConversation, setSelectedConversation] = useState<ConversationItem | null>(null)
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false)
  const [isLoading, setIsLoading] = useState(false)

  // 加载对话列表
  useEffect(() => {
    loadConversations()
  }, [])

  // 应用搜索和过滤
  useEffect(() => {
    let filtered = [...conversations]

    // 搜索过滤
    if (searchQuery) {
      filtered = filtered.filter(conv =>
        conv.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
        conv.preview.toLowerCase().includes(searchQuery.toLowerCase()) ||
        conv.tags.some(tag => tag.toLowerCase().includes(searchQuery.toLowerCase()))
      )
    }

    // 状态过滤
    switch (filterBy) {
      case 'starred':
        filtered = filtered.filter(conv => conv.isStarred)
        break
      case 'archived':
        filtered = filtered.filter(conv => conv.isArchived)
        break
      case 'recent':
        const weekAgo = new Date(Date.now() - 7 * 24 * 60 * 60 * 1000)
        filtered = filtered.filter(conv => conv.lastMessageAt > weekAgo)
        break
    }

    // 排序
    filtered.sort((a, b) => {
      let aValue: any, bValue: any

      switch (sortBy) {
        case 'lastMessage':
          aValue = a.lastMessageAt.getTime()
          bValue = b.lastMessageAt.getTime()
          break
        case 'created':
          aValue = a.createdAt.getTime()
          bValue = b.createdAt.getTime()
          break
        case 'messageCount':
          aValue = a.messageCount
          bValue = b.messageCount
          break
        case 'title':
          aValue = a.title.toLowerCase()
          bValue = b.title.toLowerCase()
          break
        default:
          return 0
      }

      if (sortOrder === 'asc') {
        return aValue > bValue ? 1 : -1
      } else {
        return aValue < bValue ? 1 : -1
      }
    })

    setFilteredConversations(filtered)
  }, [conversations, searchQuery, sortBy, sortOrder, filterBy])

  const loadConversations = async () => {
    try {
      setIsLoading(true)
      // 这里应该调用API
      // const response = await conversationAPI.getConversations()
      // setConversations(response.conversations)
    } catch (error) {
      console.error('加载对话列表失败:', error)
      toast({
        title: '加载失败',
        description: '无法加载对话列表，请稍后重试',
        variant: 'destructive',
      })
    } finally {
      setIsLoading(false)
    }
  }

  const handleStarConversation = async (conversationId: string) => {
    try {
      const conversation = conversations.find(c => c.id === conversationId)
      if (!conversation) return

      const updatedConversations = conversations.map(conv =>
        conv.id === conversationId
          ? { ...conv, isStarred: !conv.isStarred }
          : conv
      )
      setConversations(updatedConversations)

      toast({
        title: conversation.isStarred ? '取消收藏' : '已收藏',
        description: conversation.isStarred ? '对话已取消收藏' : '对话已添加到收藏',
      })
    } catch (error) {
      console.error('操作失败:', error)
      toast({
        title: '操作失败',
        description: '无法更新对话状态',
        variant: 'destructive',
      })
    }
  }

  const handleArchiveConversation = async (conversationId: string) => {
    try {
      const conversation = conversations.find(c => c.id === conversationId)
      if (!conversation) return

      const updatedConversations = conversations.map(conv =>
        conv.id === conversationId
          ? { ...conv, isArchived: !conv.isArchived }
          : conv
      )
      setConversations(updatedConversations)

      toast({
        title: conversation.isArchived ? '取消归档' : '已归档',
        description: conversation.isArchived ? '对话已恢复' : '对话已归档',
      })
    } catch (error) {
      console.error('操作失败:', error)
      toast({
        title: '操作失败',
        description: '无法更新对话状态',
        variant: 'destructive',
      })
    }
  }

  const handleDeleteConversation = async () => {
    if (!selectedConversation) return

    try {
      // 这里应该调用API删除
      // await conversationAPI.deleteConversation(selectedConversation.id)

      const updatedConversations = conversations.filter(
        conv => conv.id !== selectedConversation.id
      )
      setConversations(updatedConversations)

      toast({
        title: '删除成功',
        description: '对话已被删除',
      })
    } catch (error) {
      console.error('删除失败:', error)
      toast({
        title: '删除失败',
        description: '无法删除对话，请稍后重试',
        variant: 'destructive',
      })
    } finally {
      setDeleteDialogOpen(false)
      setSelectedConversation(null)
    }
  }

  const handleExportConversation = async (conversationId: string) => {
    try {
      // 这里应该调用API导出对话
      toast({
        title: '导出成功',
        description: '对话已导出到下载文件夹',
      })
    } catch (error) {
      console.error('导出失败:', error)
      toast({
        title: '导出失败',
        description: '无法导出对话，请稍后重试',
        variant: 'destructive',
      })
    }
  }

  const formatDate = (date: Date) => {
    const now = new Date()
    const diff = now.getTime() - date.getTime()
    const minutes = Math.floor(diff / (1000 * 60))
    const hours = Math.floor(diff / (1000 * 60 * 60))
    const days = Math.floor(diff / (1000 * 60 * 60 * 24))

    if (minutes < 60) {
      return `${minutes}分钟前`
    } else if (hours < 24) {
      return `${hours}小时前`
    } else if (days < 7) {
      return `${days}天前`
    } else {
      return date.toLocaleDateString('zh-CN')
    }
  }

  return (
    <div className="space-y-6">
      {/* 页面头部 */}
      <div className="flex flex-col space-y-4 md:flex-row md:items-center md:justify-between md:space-y-0">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">对话历史</h1>
          <p className="text-muted-foreground">
            管理和查看您的所有对话记录
          </p>
        </div>
        
        <div className="flex items-center space-x-2">
          <Button
            variant="outline"
            size="sm"
            onClick={loadConversations}
            disabled={isLoading}
          >
            <RefreshCw className={cn("w-4 h-4 mr-2", isLoading && "animate-spin")} />
            刷新
          </Button>
          <Button onClick={() => navigate('/chat')}>
            <MessageSquare className="w-4 h-4 mr-2" />
            新建对话
          </Button>
        </div>
      </div>

      {/* 搜索和过滤栏 */}
      <Card>
        <CardContent className="pt-6">
          <div className="flex flex-col space-y-4 md:flex-row md:items-center md:space-y-0 md:space-x-4">
            {/* 搜索框 */}
            <div className="flex-1 relative">
              <Search className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="搜索对话标题、内容或标签..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-10"
              />
            </div>

            {/* 过滤器 */}
            <Select value={filterBy} onValueChange={setFilterBy}>
              <SelectTrigger className="w-[140px]">
                <Filter className="w-4 h-4 mr-2" />
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {filterOptions.map(option => (
                  <SelectItem key={option.value} value={option.value}>
                    {option.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            {/* 排序 */}
            <Select value={sortBy} onValueChange={setSortBy}>
              <SelectTrigger className="w-[140px]">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {sortOptions.map(option => (
                  <SelectItem key={option.value} value={option.value}>
                    {option.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            {/* 排序方向 */}
            <Button
              variant="outline"
              size="sm"
              onClick={() => setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc')}
            >
              {sortOrder === 'asc' ? (
                <SortAsc className="w-4 h-4" />
              ) : (
                <SortDesc className="w-4 h-4" />
              )}
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* 统计信息 */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-muted-foreground">总对话数</p>
                <p className="text-2xl font-bold">{conversations.length}</p>
              </div>
              <MessageSquare className="h-8 w-8 text-muted-foreground" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-muted-foreground">已收藏</p>
                <p className="text-2xl font-bold">
                  {conversations.filter(c => c.isStarred).length}
                </p>
              </div>
              <Star className="h-8 w-8 text-muted-foreground" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-muted-foreground">已归档</p>
                <p className="text-2xl font-bold">
                  {conversations.filter(c => c.isArchived).length}
                </p>
              </div>
              <Archive className="h-8 w-8 text-muted-foreground" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-muted-foreground">总消息数</p>
                <p className="text-2xl font-bold">
                  {conversations.reduce((sum, c) => sum + c.messageCount, 0)}
                </p>
              </div>
              <Clock className="h-8 w-8 text-muted-foreground" />
            </div>
          </CardContent>
        </Card>
      </div>

      {/* 对话列表 */}
      <Card>
        <CardHeader>
          <CardTitle>对话列表</CardTitle>
          <CardDescription>
            找到 {filteredConversations.length} 个对话
          </CardDescription>
        </CardHeader>
        <CardContent className="p-0">
          <ScrollArea className="h-[600px]">
            {filteredConversations.length === 0 ? (
              <div className="text-center py-12">
                <MessageSquare className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
                <h3 className="text-lg font-medium">没有找到对话</h3>
                <p className="text-sm text-muted-foreground mt-2">
                  {searchQuery || filterBy !== 'all' 
                    ? '尝试调整搜索条件或过滤器'
                    : '开始您的第一个对话吧'
                  }
                </p>
              </div>
            ) : (
              <div className="divide-y">
                {filteredConversations.map((conversation, index) => (
                  <div
                    key={conversation.id}
                    className="p-4 hover:bg-accent cursor-pointer transition-colors group"
                    onClick={() => navigate(`/chat/${conversation.id}`)}
                  >
                    <div className="flex items-start space-x-4">
                      {/* 对话图标 */}
                      <div className="w-10 h-10 bg-primary/10 rounded-lg flex items-center justify-center flex-shrink-0">
                        <MessageSquare className="w-5 h-5 text-primary" />
                      </div>

                      {/* 对话信息 */}
                      <div className="flex-1 min-w-0">
                        <div className="flex items-start justify-between">
                          <div className="flex-1 min-w-0">
                            <div className="flex items-center space-x-2">
                              <h3 className="text-sm font-medium truncate">
                                {conversation.title}
                              </h3>
                              {conversation.isStarred && (
                                <Star className="w-4 h-4 text-yellow-500 fill-current" />
                              )}
                              {conversation.isArchived && (
                                <Archive className="w-4 h-4 text-muted-foreground" />
                              )}
                            </div>
                            <p className="text-sm text-muted-foreground truncate mt-1">
                              {conversation.preview}
                            </p>
                            
                            {/* 标签 */}
                            {conversation.tags.length > 0 && (
                              <div className="flex items-center space-x-1 mt-2">
                                {conversation.tags.map(tag => (
                                  <Badge key={tag} variant="secondary" className="text-xs">
                                    {tag}
                                  </Badge>
                                ))}
                              </div>
                            )}
                          </div>

                          {/* 操作按钮 */}
                          <div className="flex items-center space-x-2 opacity-0 group-hover:opacity-100 transition-opacity">
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={(e) => {
                                e.stopPropagation()
                                handleStarConversation(conversation.id)
                              }}
                            >
                              {conversation.isStarred ? (
                                <StarOff className="w-4 h-4" />
                              ) : (
                                <Star className="w-4 h-4" />
                              )}
                            </Button>

                            <DropdownMenu>
                              <DropdownMenuTrigger asChild>
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  onClick={(e) => e.stopPropagation()}
                                >
                                  <MoreVertical className="w-4 h-4" />
                                </Button>
                              </DropdownMenuTrigger>
                              <DropdownMenuContent align="end">
                                <DropdownMenuItem
                                  onClick={(e) => {
                                    e.stopPropagation()
                                    navigate(`/chat/${conversation.id}`)
                                  }}
                                >
                                  <Eye className="w-4 h-4 mr-2" />
                                  查看对话
                                </DropdownMenuItem>
                                <DropdownMenuItem
                                  onClick={(e) => {
                                    e.stopPropagation()
                                    handleExportConversation(conversation.id)
                                  }}
                                >
                                  <Download className="w-4 h-4 mr-2" />
                                  导出对话
                                </DropdownMenuItem>
                                <DropdownMenuItem
                                  onClick={(e) => {
                                    e.stopPropagation()
                                    handleArchiveConversation(conversation.id)
                                  }}
                                >
                                  <Archive className="w-4 h-4 mr-2" />
                                  {conversation.isArchived ? '取消归档' : '归档'}
                                </DropdownMenuItem>
                                <DropdownMenuSeparator />
                                <DropdownMenuItem
                                  onClick={(e) => {
                                    e.stopPropagation()
                                    setSelectedConversation(conversation)
                                    setDeleteDialogOpen(true)
                                  }}
                                  className="text-red-600"
                                >
                                  <Trash2 className="w-4 h-4 mr-2" />
                                  删除对话
                                </DropdownMenuItem>
                              </DropdownMenuContent>
                            </DropdownMenu>
                          </div>
                        </div>

                        {/* 对话元数据 */}
                        <div className="flex items-center justify-between mt-3 text-xs text-muted-foreground">
                          <div className="flex items-center space-x-4">
                            <span className="flex items-center">
                              <MessageSquare className="w-3 h-3 mr-1" />
                              {conversation.messageCount} 条消息
                            </span>
                            <span className="flex items-center">
                              <Clock className="w-3 h-3 mr-1" />
                              {formatDate(conversation.lastMessageAt)}
                            </span>
                          </div>
                          
                          <div className="flex items-center space-x-1">
                            {conversation.participants.user && (
                              <Avatar className="w-4 h-4">
                                <AvatarFallback className="text-xs">
                                  <User className="w-2 h-2" />
                                </AvatarFallback>
                              </Avatar>
                            )}
                            {conversation.participants.assistant && (
                              <Avatar className="w-4 h-4">
                                <AvatarFallback className="text-xs bg-primary/10">
                                  <Bot className="w-2 h-2 text-primary" />
                                </AvatarFallback>
                              </Avatar>
                            )}
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </ScrollArea>
        </CardContent>
      </Card>

      {/* 删除确认对话框 */}
      <AlertDialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>确认删除对话</AlertDialogTitle>
            <AlertDialogDescription>
              您确定要删除对话 "{selectedConversation?.title}" 吗？
              此操作无法撤销，所有相关的消息都将被永久删除。
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>取消</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleDeleteConversation}
              className="bg-red-600 hover:bg-red-700"
            >
              删除
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}