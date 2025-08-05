# Agent对话系统

一个基于FastAPI + LangGraph + React的智能对话系统，支持实时对话、历史记录管理和MCP配置功能。

## 🚀 功能特性

- **智能对话界面** - 支持实时对话交互和流式响应
- **对话历史管理** - 完整的对话记录存储、检索和管理
- **MCP配置管理** - 灵活的模型配置和参数调整界面
- **用户认证系统** - 安全的用户登录和权限管理
- **实时通信** - WebSocket支持的实时消息推送

## 🛠️ 技术栈

### 后端
- **FastAPI** - 高性能异步Web框架
- **LangGraph** - 智能对话流程编排
- **PostgreSQL** - 关系型数据库
- **SQLAlchemy** - ORM框架
- **Redis** - 缓存和会话存储
- **JWT** - 用户认证

### 前端
- **React 18** - 现代化前端框架
- **TypeScript** - 类型安全
- **Shadcn/ui** - UI组件库
- **Tailwind CSS** - CSS框架
- **React Query** - 数据状态管理
- **WebSocket** - 实时通信

## 📁 项目结构

```
agent-chat-system/
├── backend/          # FastAPI后端服务
├── frontend/         # React前端应用
├── database/         # 数据库脚本和迁移
├── docs/            # 项目文档
├── docker-compose.yml
├── .env.example
└── README.md
```

## 🚀 快速开始

### 环境要求
- Docker & Docker Compose
- Node.js 18+
- Python 3.11+
- PostgreSQL 15+

### 安装步骤

1. **克隆项目**
```bash
git clone <repository-url>
cd agent-chat-system
```

2. **配置环境变量**
```bash
cp .env.example .env
# 编辑 .env 文件，填入必要的配置信息
```

3. **启动服务**
```bash
# 使用Docker Compose启动所有服务
docker-compose up -d

# 或者分别启动各个服务
# 启动数据库
docker-compose up -d postgres redis

# 启动后端
cd backend
pip install -r requirements.txt
uvicorn main:app --reload

# 启动前端
cd frontend
npm install
npm start
```

4. **访问应用**
- 前端应用: http://localhost:3000
- 后端API: http://localhost:8000
- API文档: http://localhost:8000/docs

## 📖 开发指南

### 后端开发
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 前端开发
```bash
cd frontend
npm install
npm start
```

### 数据库迁移
```bash
cd backend
alembic upgrade head
```

## 🔧 配置说明

主要配置项在 `.env` 文件中：

- `DATABASE_URL` - PostgreSQL数据库连接
- `REDIS_URL` - Redis缓存连接
- `JWT_SECRET_KEY` - JWT密钥
- `OPENAI_API_KEY` - OpenAI API密钥
- `LANGCHAIN_API_KEY` - LangChain API密钥

## 📚 API文档

启动后端服务后，访问 http://localhost:8000/docs 查看完整的API文档。

## 🤝 贡献指南

1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 📞 联系方式

如有问题或建议，请提交 Issue 或联系项目维护者。