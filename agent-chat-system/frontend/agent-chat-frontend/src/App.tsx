import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom'
import { ThemeProvider } from '@/components/theme-provider'
import { Toaster } from '@/components/ui/toaster'
import { AuthProvider } from '@/contexts/AuthContext'
import { WebSocketProvider } from '@/contexts/WebSocketContext'

// 页面组件
import LoginPage from '@/pages/auth/LoginPage'
import RegisterPage from '@/pages/auth/RegisterPage'
import DashboardPage from '@/pages/DashboardPage'
import ChatPage from '@/pages/chat/ChatPage'
import HistoryPage from '@/pages/history/HistoryPage'
import MCPConfigPage from '@/pages/mcp/MCPConfigPage'
import SettingsPage from '@/pages/settings/SettingsPage'

// 布局组件
import MainLayout from '@/components/layout/MainLayout'
import AuthLayout from '@/components/layout/AuthLayout'

// 路由守卫
import ProtectedRoute from '@/components/auth/ProtectedRoute'

function App() {
  return (
    <ThemeProvider defaultTheme="dark" storageKey="agent-chat-theme">
      <AuthProvider>
        <WebSocketProvider>
          <Router>
            <div className="min-h-screen bg-background font-sans antialiased">
              <Routes>
                {/* 认证路由 */}
                <Route path="/auth" element={<AuthLayout />}>
                  <Route path="login" element={<LoginPage />} />
                  <Route path="register" element={<RegisterPage />} />
                  <Route index element={<Navigate to="/auth/login" replace />} />
                </Route>

                {/* 主应用路由 */}
                <Route path="/" element={
                  <ProtectedRoute>
                    <MainLayout />
                  </ProtectedRoute>
                }>
                  <Route index element={<Navigate to="/dashboard" replace />} />
                  <Route path="dashboard" element={<DashboardPage />} />
                  <Route path="chat" element={<ChatPage />} />
                  <Route path="chat/:conversationId" element={<ChatPage />} />
                  <Route path="history" element={<HistoryPage />} />
                  <Route path="mcp" element={<MCPConfigPage />} />
                  <Route path="settings" element={<SettingsPage />} />
                </Route>

                {/* 404 重定向 */}
                <Route path="*" element={<Navigate to="/dashboard" replace />} />
              </Routes>
            </div>
            <Toaster />
          </Router>
        </WebSocketProvider>
      </AuthProvider>
    </ThemeProvider>
  )
}

export default App