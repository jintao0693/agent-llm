import { useState, useEffect } from 'react'
import { useAuth } from '@/contexts/AuthContext'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Switch } from '@/components/ui/switch'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { ScrollArea } from '@/components/ui/scroll-area'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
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
  Settings,
  Plus,
  Edit,
  Trash2,
  Copy,
  Play,
  RefreshCw,
  CheckCircle,
  XCircle,
  AlertCircle,
  MoreVertical,
  Code,
  Database,
  Globe,
  Cpu,
  Zap,
  Tool,
  Save,
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { useToast } from '@/hooks/use-toast'

interface MCPConfig {
  id: string
  name: string
  type: 'openai' | 'anthropic' | 'local' | 'custom'
  description?: string
  isActive: boolean
  configData: {
    apiKey?: string
    baseUrl?: string
    model?: string
    temperature?: number
    maxTokens?: number
    systemPrompt?: string
    [key: string]: any
  }
  tools: MCPTool[]
  createdAt: Date
  updatedAt: Date
  status: 'active' | 'inactive' | 'error' | 'testing'
  lastTestAt?: Date
  testResult?: {
    success: boolean
    message: string
    responseTime?: number
  }
}

interface MCPTool {
  id: string
  name: string
  description: string
  parameters: {
    [key: string]: {
      type: string
      description: string
      required?: boolean
      default?: any
    }
  }
  isEnabled: boolean
}

// 模拟数据
const mockConfigs: MCPConfig[] = [
  {
    id: '1',
    name: 'OpenAI GPT-4',
    type: 'openai',
    description: '使用OpenAI GPT-4模型进行对话',
    isActive: true,
    configData: {
      apiKey: 'sk-*********************',
      model: 'gpt-4',
      temperature: 0.7,
      maxTokens: 2048,
      systemPrompt: '你是一个有用的AI助手，请用中文回答问题。',
    },
    tools: [
      {
        id: 'tool1',
        name: 'web_search',
        description: '搜索网络信息',
        parameters: {
          query: { type: 'string', description: '搜索查询', required: true },
          limit: { type: 'number', description: '结果数量', default: 10 },
        },
        isEnabled: true,
      },
      {
        id: 'tool2',
        name: 'code_interpreter',
        description: '执行Python代码',
        parameters: {
          code: { type: 'string', description: 'Python代码', required: true },
        },
        isEnabled: true,
      },
    ],
    createdAt: new Date(Date.now() - 86400000 * 7),
    updatedAt: new Date(Date.now() - 3600000),
    status: 'active',
    lastTestAt: new Date(Date.now() - 3600000),
    testResult: {
      success: true,
      message: '连接正常',
      responseTime: 1.2,
    },
  },
  {
    id: '2',
    name: 'Anthropic Claude',
    type: 'anthropic',
    description: '使用Anthropic Claude模型',
    isActive: false,
    configData: {
      apiKey: 'sk-ant-*********************',
      model: 'claude-3-sonnet-20240229',
      temperature: 0.5,
      maxTokens: 4096,
    },
    tools: [],
    createdAt: new Date(Date.now() - 86400000 * 3),
    updatedAt: new Date(Date.now() - 86400000),
    status: 'inactive',
  },
]

const configTypes = [
  { value: 'openai', label: 'OpenAI', icon: Globe },
  { value: 'anthropic', label: 'Anthropic', icon: Cpu },
  { value: 'local', label: '本地模型', icon: Database },
  { value: 'custom', label: '自定义', icon: Code },
]

export default function MCPPage() {
  const { user } = useAuth()
  const { toast } = useToast()

  const [configs, setConfigs] = useState<MCPConfig[]>(mockConfigs)
  const [selectedConfig, setSelectedConfig] = useState<MCPConfig | null>(null)
  const [isCreateDialogOpen, setIsCreateDialogOpen] = useState(false)
  const [isEditDialogOpen, setIsEditDialogOpen] = useState(false)
  const [isDeleteDialogOpen, setIsDeleteDialogOpen] = useState(false)
  const [isTestingConfig, setIsTestingConfig] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState('overview')

  // 表单状态
  const [formData, setFormData] = useState({
    name: '',
    type: 'openai' as MCPConfig['type'],
    description: '',
    configData: {} as any,
  })

  useEffect(() => {
    loadConfigs()
  }, [])

  const loadConfigs = async () => {
    try {
      // 这里应该调用API
      // const response = await mcpAPI.getConfigs()
      // setConfigs(response.configs)
    } catch (error) {
      console.error('加载配置失败:', error)
      toast({
        title: '加载失败',
        description: '无法加载MCP配置，请稍后重试',
        variant: 'destructive',
      })
    }
  }

  const handleCreateConfig = async () => {
    try {
      const newConfig: MCPConfig = {
        id: Date.now().toString(),
        ...formData,
        isActive: false,
        tools: [],
        createdAt: new Date(),
        updatedAt: new Date(),
        status: 'inactive',
      }

      setConfigs(prev => [...prev, newConfig])
      setIsCreateDialogOpen(false)
      resetForm()

      toast({
        title: '创建成功',
        description: 'MCP配置已创建',
      })
    } catch (error) {
      console.error('创建配置失败:', error)
      toast({
        title: '创建失败',
        description: '无法创建MCP配置',
        variant: 'destructive',
      })
    }
  }

  const handleToggleConfig = async (configId: string) => {
    try {
      const updatedConfigs = configs.map(config => {
        if (config.id === configId) {
          if (!config.isActive) {
            return { ...config, isActive: true, status: 'active' as const }
          } else {
            return { ...config, isActive: false, status: 'inactive' as const }
          }
        } else if (config.isActive) {
          return { ...config, isActive: false, status: 'inactive' as const }
        }
        return config
      })

      setConfigs(updatedConfigs)

      toast({
        title: '状态更新',
        description: '配置状态已更新',
      })
    } catch (error) {
      console.error('切换配置状态失败:', error)
      toast({
        title: '操作失败',
        description: '无法更新配置状态',
        variant: 'destructive',
      })
    }
  }

  const handleTestConfig = async (configId: string) => {
    try {
      setIsTestingConfig(configId)

      // 模拟测试结果
      await new Promise(resolve => setTimeout(resolve, 2000))
      const success = Math.random() > 0.3

      const updatedConfigs = configs.map(config =>
        config.id === configId
          ? {
              ...config,
              lastTestAt: new Date(),
              testResult: {
                success,
                message: success ? '连接测试成功' : '连接测试失败',
                responseTime: success ? Math.random() * 2 + 0.5 : undefined,
              },
              status: success ? 'active' as const : 'error' as const,
            }
          : config
      )

      setConfigs(updatedConfigs)

      toast({
        title: success ? '测试成功' : '测试失败',
        description: success ? '配置连接正常' : '配置连接失败',
        variant: success ? 'default' : 'destructive',
      })
    } catch (error) {
      console.error('测试配置失败:', error)
      toast({
        title: '测试失败',
        description: '无法测试配置连接',
        variant: 'destructive',
      })
    } finally {
      setIsTestingConfig(null)
    }
  }

  const resetForm = () => {
    setFormData({
      name: '',
      type: 'openai',
      description: '',
      configData: {},
    })
  }

  const getStatusIcon = (status: MCPConfig['status']) => {
    switch (status) {
      case 'active':
        return <CheckCircle className="w-4 h-4 text-green-500" />
      case 'inactive':
        return <XCircle className="w-4 h-4 text-gray-500" />
      case 'error':
        return <AlertCircle className="w-4 h-4 text-red-500" />
      case 'testing':
        return <RefreshCw className="w-4 h-4 text-blue-500 animate-spin" />
      default:
        return <XCircle className="w-4 h-4 text-gray-500" />
    }
  }

  const getStatusBadge = (status: MCPConfig['status']) => {
    const variants = {
      active: 'default',
      inactive: 'secondary',
      error: 'destructive',
      testing: 'outline',
    } as const

    const labels = {
      active: '运行中',
      inactive: '未激活',
      error: '错误',
      testing: '测试中',
    }

    return (
      <Badge variant={variants[status]}>
        {labels[status]}
      </Badge>
    )
  }

  const activeConfig = configs.find(config => config.isActive)

  return (
    <div className="space-y-6">
      {/* 页面头部 */}
      <div className="flex flex-col space-y-4 md:flex-row md:items-center md:justify-between md:space-y-0">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">MCP配置管理</h1>
          <p className="text-muted-foreground">
            管理模型配置和参数设置
          </p>
        </div>
        
        <div className="flex items-center space-x-2">
          <Button variant="outline" onClick={loadConfigs}>
            <RefreshCw className="w-4 h-4 mr-2" />
            刷新
          </Button>
          <Dialog open={isCreateDialogOpen} onOpenChange={setIsCreateDialogOpen}>
            <DialogTrigger asChild>
              <Button>
                <Plus className="w-4 h-4 mr-2" />
                新建配置
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-2xl">
              <DialogHeader>
                <DialogTitle>创建MCP配置</DialogTitle>
                <DialogDescription>
                  创建新的模型配置和参数设置
                </DialogDescription>
              </DialogHeader>
              
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="name">配置名称</Label>
                    <Input
                      id="name"
                      value={formData.name}
                      onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
                      placeholder="输入配置名称"
                    />
                  </div>
                  
                  <div className="space-y-2">
                    <Label htmlFor="type">配置类型</Label>
                    <Select
                      value={formData.type}
                      onValueChange={(value) => setFormData(prev => ({ ...prev, type: value as MCPConfig['type'] }))}
                    >
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        {configTypes.map(type => (
                          <SelectItem key={type.value} value={type.value}>
                            <div className="flex items-center">
                              <type.icon className="w-4 h-4 mr-2" />
                              {type.label}
                            </div>
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                </div>
                
                <div className="space-y-2">
                  <Label htmlFor="description">描述</Label>
                  <Textarea
                    id="description"
                    value={formData.description}
                    onChange={(e) => setFormData(prev => ({ ...prev, description: e.target.value }))}
                    placeholder="输入配置描述（可选）"
                    rows={3}
                  />
                </div>

                {/* 根据类型显示不同的配置字段 */}
                {formData.type === 'openai' && (
                  <div className="space-y-4">
                    <div className="space-y-2">
                      <Label htmlFor="apiKey">API Key</Label>
                      <Input
                        id="apiKey"
                        type="password"
                        value={formData.configData.apiKey || ''}
                        onChange={(e) => setFormData(prev => ({
                          ...prev,
                          configData: { ...prev.configData, apiKey: e.target.value }
                        }))}
                        placeholder="sk-..."
                      />
                    </div>
                    
                    <div className="grid grid-cols-2 gap-4">
                      <div className="space-y-2">
                        <Label htmlFor="model">模型</Label>
                        <Select
                          value={formData.configData.model || 'gpt-3.5-turbo'}
                          onValueChange={(value) => setFormData(prev => ({
                            ...prev,
                            configData: { ...prev.configData, model: value }
                          }))}
                        >
                          <SelectTrigger>
                            <SelectValue />
                          </SelectTrigger>
                          <SelectContent>
                            <SelectItem value="gpt-3.5-turbo">GPT-3.5 Turbo</SelectItem>
                            <SelectItem value="gpt-4">GPT-4</SelectItem>
                            <SelectItem value="gpt-4-turbo">GPT-4 Turbo</SelectItem>
                          </SelectContent>
                        </Select>
                      </div>
                      
                      <div className="space-y-2">
                        <Label htmlFor="temperature">Temperature</Label>
                        <Input
                          id="temperature"
                          type="number"
                          min="0"
                          max="2"
                          step="0.1"
                          value={formData.configData.temperature || 0.7}
                          onChange={(e) => setFormData(prev => ({
                            ...prev,
                            configData: { ...prev.configData, temperature: parseFloat(e.target.value) }
                          }))}
                        />
                      </div>
                    </div>
                  </div>
                )}
              </div>

              <DialogFooter>
                <Button variant="outline" onClick={() => setIsCreateDialogOpen(false)}>
                  取消
                </Button>
                <Button onClick={handleCreateConfig}>
                  <Save className="w-4 h-4 mr-2" />
                  创建
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
        </div>
      </div>

      <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
        <TabsList>
          <TabsTrigger value="overview">概览</TabsTrigger>
          <TabsTrigger value="configs">配置管理</TabsTrigger>
          <TabsTrigger value="tools">工具管理</TabsTrigger>
          <TabsTrigger value="monitoring">监控</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-6">
          {/* 当前活跃配置 */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center">
                <Zap className="w-5 h-5 mr-2" />
                当前活跃配置
              </CardTitle>
              <CardDescription>
                当前正在使用的MCP配置
              </CardDescription>
            </CardHeader>
            <CardContent>
              {activeConfig ? (
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-4">
                    <div className="w-12 h-12 bg-primary/10 rounded-lg flex items-center justify-center">
                      <Globe className="w-6 h-6 text-primary" />
                    </div>
                    <div>
                      <h3 className="font-medium">{activeConfig.name}</h3>
                      <p className="text-sm text-muted-foreground">
                        {activeConfig.description}
                      </p>
                      <div className="flex items-center space-x-2 mt-1">
                        {getStatusIcon(activeConfig.status)}
                        {getStatusBadge(activeConfig.status)}
                        {activeConfig.testResult && (
                          <Badge variant="outline" className="text-xs">
                            {activeConfig.testResult.responseTime?.toFixed(1)}s
                          </Badge>
                        )}
                      </div>
                    </div>
                  </div>
                  
                  <div className="flex items-center space-x-2">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleTestConfig(activeConfig.id)}
                      disabled={isTestingConfig === activeConfig.id}
                    >
                      {isTestingConfig === activeConfig.id ? (
                        <RefreshCw className="w-4 h-4 animate-spin" />
                      ) : (
                        <Play className="w-4 h-4" />
                      )}
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                    >
                      <Edit className="w-4 h-4" />
                    </Button>
                  </div>
                </div>
              ) : (
                <div className="text-center py-8">
                  <Settings className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
                  <h3 className="text-lg font-medium">没有活跃配置</h3>
                  <p className="text-sm text-muted-foreground mt-2">
                    请创建并激活一个MCP配置
                  </p>
                </div>
              )}
            </CardContent>
          </Card>

          {/* 统计信息 */}
          <div className="grid gap-4 md:grid-cols-4">
            <Card>
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-muted-foreground">总配置数</p>
                    <p className="text-2xl font-bold">{configs.length}</p>
                  </div>
                  <Settings className="h-8 w-8 text-muted-foreground" />
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-muted-foreground">活跃配置</p>
                    <p className="text-2xl font-bold">
                      {configs.filter(c => c.status === 'active').length}
                    </p>
                  </div>
                  <CheckCircle className="h-8 w-8 text-muted-foreground" />
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-muted-foreground">可用工具</p>
                    <p className="text-2xl font-bold">
                      {configs.reduce((sum, c) => sum + c.tools.filter(t => t.isEnabled).length, 0)}
                    </p>
                  </div>
                  <Tool className="h-8 w-8 text-muted-foreground" />
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-muted-foreground">错误配置</p>
                    <p className="text-2xl font-bold">
                      {configs.filter(c => c.status === 'error').length}
                    </p>
                  </div>
                  <AlertCircle className="h-8 w-8 text-muted-foreground" />
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="configs" className="space-y-6">
          {/* 配置列表 */}
          <Card>
            <CardHeader>
              <CardTitle>配置列表</CardTitle>
              <CardDescription>
                管理所有MCP配置
              </CardDescription>
            </CardHeader>
            <CardContent className="p-0">
              <ScrollArea className="h-[600px]">
                {configs.length === 0 ? (
                  <div className="text-center py-12">
                    <Settings className="w-16 h-16 text-muted-foreground mx-auto mb-4" />
                    <h3 className="text-lg font-medium">暂无配置</h3>
                    <p className="text-sm text-muted-foreground mt-2">
                      点击"新建配置"创建您的第一个MCP配置
                    </p>
                  </div>
                ) : (
                  <div className="space-y-4 p-6">
                    {configs.map((config) => (
                      <div
                        key={config.id}
                        className={cn(
                          "flex items-center justify-between p-4 border rounded-lg transition-colors",
                          config.isActive ? "border-primary bg-primary/5" : "border-border"
                        )}
                      >
                        <div className="flex items-center space-x-4">
                          <div className="w-10 h-10 bg-muted rounded-lg flex items-center justify-center">
                            <Globe className="w-5 h-5" />
                          </div>
                          
                          <div className="flex-1">
                            <div className="flex items-center space-x-2">
                              <h3 className="font-medium">{config.name}</h3>
                              {getStatusIcon(config.status)}
                              {getStatusBadge(config.status)}
                            </div>
                            <p className="text-sm text-muted-foreground mt-1">
                              {config.description || '无描述'}
                            </p>
                            <div className="flex items-center space-x-4 mt-2 text-xs text-muted-foreground">
                              <span>类型: {configTypes.find(t => t.value === config.type)?.label}</span>
                              <span>工具: {config.tools.length}</span>
                              <span>更新: {config.updatedAt.toLocaleDateString()}</span>
                            </div>
                          </div>
                        </div>

                        <div className="flex items-center space-x-2">
                          <Switch
                            checked={config.isActive}
                            onCheckedChange={() => handleToggleConfig(config.id)}
                          />
                          
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => handleTestConfig(config.id)}
                            disabled={isTestingConfig === config.id}
                          >
                            {isTestingConfig === config.id ? (
                              <RefreshCw className="w-4 h-4 animate-spin" />
                            ) : (
                              <Play className="w-4 h-4" />
                            )}
                          </Button>

                          <DropdownMenu>
                            <DropdownMenuTrigger asChild>
                              <Button variant="outline" size="sm">
                                <MoreVertical className="w-4 h-4" />
                              </Button>
                            </DropdownMenuTrigger>
                            <DropdownMenuContent align="end">
                              <DropdownMenuItem>
                                <Edit className="w-4 h-4 mr-2" />
                                编辑
                              </DropdownMenuItem>
                              <DropdownMenuItem>
                                <Copy className="w-4 h-4 mr-2" />
                                复制
                              </DropdownMenuItem>
                              <DropdownMenuSeparator />
                              <DropdownMenuItem className="text-destructive">
                                <Trash2 className="w-4 h-4 mr-2" />
                                删除
                              </DropdownMenuItem>
                            </DropdownMenuContent>
                          </DropdownMenu>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </ScrollArea>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="tools" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>工具管理</CardTitle>
              <CardDescription>
                管理MCP配置中的可用工具
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-center py-8">
                <Tool className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
                <h3 className="text-lg font-medium">工具管理功能</h3>
                <p className="text-sm text-muted-foreground mt-2">
                  此功能正在开发中...
                </p>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="monitoring" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>监控面板</CardTitle>
              <CardDescription>
                监控MCP配置的运行状态和性能
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-center py-8">
                <AlertCircle className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
                <h3 className="text-lg font-medium">监控功能</h3>
                <p className="text-sm text-muted-foreground mt-2">
                  此功能正在开发中...
                </p>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      {/* 删除确认对话框 */}
      <AlertDialog open={isDeleteDialogOpen} onOpenChange={setIsDeleteDialogOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>确认删除</AlertDialogTitle>
            <AlertDialogDescription>
              您确定要删除配置 "{selectedConfig?.name}" 吗？此操作无法撤销。
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>取消</AlertDialogCancel>
            <AlertDialogAction
              onClick={() => {
                // handleDeleteConfig()
                setIsDeleteDialogOpen(false)
              }}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              删除
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}