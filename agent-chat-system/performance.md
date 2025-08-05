# Agent对话系统性能优化指南

## 🚀 性能优化概览

本文档提供了Agent对话系统的性能优化建议和最佳实践。

## 📊 性能指标

### 目标性能指标
- **响应时间**: API响应 < 200ms，对话响应 < 2s
- **并发用户**: 支持1000+并发用户
- **内存使用**: 后端 < 512MB，前端 < 100MB
- **数据库查询**: 平均查询时间 < 50ms
- **WebSocket连接**: 支持10000+并发连接

## 🔧 后端优化

### 1. FastAPI优化
```python
# 启用异步处理
from fastapi import FastAPI
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Agent Chat API",
    docs_url="/docs",
    redoc_url="/redoc"
)

# 启用Gzip压缩
app.add_middleware(GZipMiddleware, minimum_size=1000)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### 2. 数据库优化
```sql
-- 创建索引优化查询性能
CREATE INDEX idx_messages_conversation_id ON messages(conversation_id);
CREATE INDEX idx_messages_timestamp ON messages(timestamp);
CREATE INDEX idx_conversations_user_id ON conversations(user_id);
CREATE INDEX idx_conversations_created_at ON conversations(created_at);

-- 分区表优化大数据量
CREATE TABLE messages_2024 PARTITION OF messages
FOR VALUES FROM ('2024-01-01') TO ('2025-01-01');
```

### 3. Redis缓存策略
```python
# 缓存用户会话
CACHE_KEYS = {
    "user_session": "session:{user_id}",
    "conversation": "conv:{conversation_id}",
    "mcp_config": "mcp:{config_id}",
}

# 缓存过期时间
CACHE_TTL = {
    "user_session": 3600,  # 1小时
    "conversation": 1800,  # 30分钟
    "mcp_config": 7200,    # 2小时
}
```

### 4. 连接池配置
```python
# SQLAlchemy连接池
engine = create_engine(
    DATABASE_URL,
    pool_size=20,
    max_overflow=30,
    pool_pre_ping=True,
    pool_recycle=3600
)

# Redis连接池
redis_pool = redis.ConnectionPool(
    host='localhost',
    port=6379,
    db=0,
    max_connections=100
)
```

## 🎨 前端优化

### 1. React性能优化
```typescript
// 使用React.memo优化组件渲染
const ChatMessage = React.memo(({ message }: { message: Message }) => {
  return <div>{message.content}</div>
})

// 使用useMemo缓存计算结果
const filteredMessages = useMemo(() => {
  return messages.filter(msg => msg.type === 'user')
}, [messages])

// 使用useCallback缓存函数
const handleSendMessage = useCallback((content: string) => {
  sendMessage(content)
}, [sendMessage])
```

### 2. 代码分割和懒加载
```typescript
// 路由级别的代码分割
const ChatPage = lazy(() => import('./pages/ChatPage'))
const HistoryPage = lazy(() => import('./pages/HistoryPage'))
const MCPPage = lazy(() => import('./pages/MCPPage'))

// 组件级别的懒加载
const LazyComponent = lazy(() => import('./components/HeavyComponent'))
```

### 3. 虚拟滚动优化
```typescript
// 对话历史虚拟滚动
import { FixedSizeList as List } from 'react-window'

const MessageList = ({ messages }: { messages: Message[] }) => (
  <List
    height={600}
    itemCount={messages.length}
    itemSize={80}
    itemData={messages}
  >
    {MessageItem}
  </List>
)
```

### 4. 图片和资源优化
```typescript
// 图片懒加载
const LazyImage = ({ src, alt }: { src: string, alt: string }) => (
  <img
    src={src}
    alt={alt}
    loading="lazy"
    decoding="async"
  />
)

// 资源预加载
<link rel="preload" href="/fonts/inter.woff2" as="font" type="font/woff2" crossOrigin="" />
```

## 🌐 WebSocket优化

### 1. 连接管理
```python
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.connection_pool_size = 10000
        
    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        self.active_connections[user_id] = websocket
        
    async def disconnect(self, user_id: str):
        if user_id in self.active_connections:
            del self.active_connections[user_id]
            
    async def send_message(self, user_id: str, message: dict):
        if user_id in self.active_connections:
            websocket = self.active_connections[user_id]
            await websocket.send_json(message)
```

### 2. 消息队列优化
```python
# 使用Redis作为消息队列
import aioredis

class MessageQueue:
    def __init__(self):
        self.redis = aioredis.from_url("redis://localhost:6379")
        
    async def publish(self, channel: str, message: dict):
        await self.redis.publish(channel, json.dumps(message))
        
    async def subscribe(self, channel: str):
        pubsub = self.redis.pubsub()
        await pubsub.subscribe(channel)
        return pubsub
```

## 🗄️ 数据库优化

### 1. 查询优化
```python
# 使用批量查询减少数据库访问
async def get_conversations_with_messages(user_id: str):
    query = select(Conversation).options(
        selectinload(Conversation.messages)
    ).where(Conversation.user_id == user_id)
    
    result = await session.execute(query)
    return result.scalars().all()

# 分页查询优化
async def get_messages_paginated(conversation_id: str, page: int, size: int):
    offset = (page - 1) * size
    query = select(Message).where(
        Message.conversation_id == conversation_id
    ).order_by(Message.timestamp.desc()).offset(offset).limit(size)
    
    result = await session.execute(query)
    return result.scalars().all()
```

### 2. 数据库连接优化
```python
# 异步数据库会话
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

async_engine = create_async_engine(
    "postgresql+asyncpg://user:password@localhost/dbname",
    echo=False,
    pool_size=20,
    max_overflow=30
)

async def get_async_session():
    async with AsyncSession(async_engine) as session:
        yield session
```

## 📈 监控和分析

### 1. 性能监控
```python
# 添加性能监控中间件
import time
from fastapi import Request

@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response
```

### 2. 日志配置
```python
import logging
from logging.handlers import RotatingFileHandler

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        RotatingFileHandler('logs/app.log', maxBytes=10485760, backupCount=5),
        logging.StreamHandler()
    ]
)
```

### 3. 健康检查
```python
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow(),
        "version": "1.0.0",
        "database": await check_database_health(),
        "redis": await check_redis_health()
    }
```

## 🚀 部署优化

### 1. Docker优化
```dockerfile
# 多阶段构建减少镜像大小
FROM node:18-alpine AS frontend-build
WORKDIR /app
COPY frontend/package*.json ./
RUN npm ci --only=production
COPY frontend/ .
RUN npm run build

FROM python:3.11-slim AS backend
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ .
COPY --from=frontend-build /app/dist ./static
```

### 2. Nginx配置
```nginx
server {
    listen 80;
    server_name localhost;
    
    # 启用gzip压缩
    gzip on;
    gzip_types text/plain text/css application/json application/javascript;
    
    # 静态资源缓存
    location /static/ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
    
    # API代理
    location /api/ {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
    
    # WebSocket代理
    location /ws/ {
        proxy_pass http://backend:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

## 📋 性能测试

### 1. 负载测试
```bash
# 使用Apache Bench进行API负载测试
ab -n 1000 -c 10 http://localhost:8000/api/v1/health

# 使用wrk进行WebSocket测试
wrk -t12 -c400 -d30s http://localhost:8000/api/v1/conversations
```

### 2. 性能分析
```python
# 使用cProfile进行性能分析
import cProfile
import pstats

def profile_function(func):
    def wrapper(*args, **kwargs):
        pr = cProfile.Profile()
        pr.enable()
        result = func(*args, **kwargs)
        pr.disable()
        stats = pstats.Stats(pr)
        stats.sort_stats('cumulative')
        stats.print_stats(10)
        return result
    return wrapper
```

## 🎯 优化检查清单

### 后端优化
- [ ] 启用异步处理
- [ ] 配置连接池
- [ ] 添加Redis缓存
- [ ] 优化数据库查询
- [ ] 添加索引
- [ ] 启用Gzip压缩
- [ ] 配置日志轮转

### 前端优化
- [ ] 代码分割
- [ ] 组件懒加载
- [ ] 虚拟滚动
- [ ] 图片懒加载
- [ ] 缓存策略
- [ ] Bundle分析
- [ ] 性能监控

### 数据库优化
- [ ] 查询优化
- [ ] 索引优化
- [ ] 连接池配置
- [ ] 分区表
- [ ] 定期维护
- [ ] 备份策略

### 部署优化
- [ ] Docker镜像优化
- [ ] Nginx配置
- [ ] CDN配置
- [ ] 负载均衡
- [ ] 监控告警
- [ ] 自动扩缩容

## 📚 相关资源

- [FastAPI性能优化](https://fastapi.tiangolo.com/advanced/performance/)
- [React性能优化](https://react.dev/learn/render-and-commit)
- [PostgreSQL性能调优](https://www.postgresql.org/docs/current/performance-tips.html)
- [Redis最佳实践](https://redis.io/docs/manual/performance/)