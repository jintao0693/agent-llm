import { Outlet } from 'react-router-dom'
import { MessageSquare } from 'lucide-react'

export default function AuthLayout() {
  return (
    <div className="min-h-screen flex">
      {/* 左侧品牌区域 */}
      <div className="hidden lg:flex lg:flex-1 lg:flex-col lg:justify-center lg:px-8 bg-primary">
        <div className="mx-auto w-full max-w-sm">
          <div className="text-center">
            <div className="mx-auto w-16 h-16 bg-primary-foreground rounded-2xl flex items-center justify-center mb-6">
              <MessageSquare className="w-8 h-8 text-primary" />
            </div>
            <h1 className="text-3xl font-bold text-primary-foreground mb-4">
              Agent Chat System
            </h1>
            <p className="text-lg text-primary-foreground/80 mb-8">
              基于LangGraph的智能对话系统
            </p>
            <div className="space-y-4 text-primary-foreground/70">
              <div className="flex items-center justify-center space-x-2">
                <div className="w-2 h-2 bg-primary-foreground/60 rounded-full"></div>
                <span className="text-sm">智能对话交互</span>
              </div>
              <div className="flex items-center justify-center space-x-2">
                <div className="w-2 h-2 bg-primary-foreground/60 rounded-full"></div>
                <span className="text-sm">历史记录管理</span>
              </div>
              <div className="flex items-center justify-center space-x-2">
                <div className="w-2 h-2 bg-primary-foreground/60 rounded-full"></div>
                <span className="text-sm">MCP配置管理</span>
              </div>
              <div className="flex items-center justify-center space-x-2">
                <div className="w-2 h-2 bg-primary-foreground/60 rounded-full"></div>
                <span className="text-sm">实时通信支持</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* 右侧表单区域 */}
      <div className="flex flex-1 flex-col justify-center px-6 py-12 lg:px-8 bg-background">
        <div className="mx-auto w-full max-w-sm">
          {/* 移动端Logo */}
          <div className="text-center mb-8 lg:hidden">
            <div className="mx-auto w-12 h-12 bg-primary rounded-xl flex items-center justify-center mb-4">
              <MessageSquare className="w-6 h-6 text-primary-foreground" />
            </div>
            <h1 className="text-2xl font-bold text-foreground">
              Agent Chat System
            </h1>
          </div>

          {/* 表单内容 */}
          <Outlet />
        </div>
      </div>
    </div>
  )
}