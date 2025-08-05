#!/bin/bash

# Agent对话系统部署脚本
# 用于生产环境的一键部署

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查必要的工具
check_requirements() {
    log_info "检查部署环境..."
    
    # 检查Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker未安装，请先安装Docker"
        exit 1
    fi
    
    # 检查Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose未安装，请先安装Docker Compose"
        exit 1
    fi
    
    # 检查环境变量文件
    if [ ! -f ".env" ]; then
        log_warning ".env文件不存在，将从.env.example复制"
        cp .env.example .env
        log_warning "请编辑.env文件设置正确的环境变量"
        read -p "是否继续部署？(y/N): " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
    
    log_success "环境检查完成"
}

# 创建必要的目录
create_directories() {
    log_info "创建必要的目录..."
    
    mkdir -p logs/nginx
    mkdir -p nginx/ssl
    mkdir -p uploads
    mkdir -p monitoring
    
    log_success "目录创建完成"
}

# 生成SSL证书（自签名，生产环境请使用真实证书）
generate_ssl_cert() {
    log_info "生成SSL证书..."
    
    if [ ! -f "nginx/ssl/cert.pem" ] || [ ! -f "nginx/ssl/key.pem" ]; then
        log_warning "SSL证书不存在，生成自签名证书（仅用于测试）"
        
        openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
            -keyout nginx/ssl/key.pem \
            -out nginx/ssl/cert.pem \
            -subj "/C=CN/ST=Beijing/L=Beijing/O=Agent Chat/CN=localhost"
        
        log_warning "生产环境请使用真实的SSL证书"
    fi
    
    log_success "SSL证书准备完成"
}

# 构建镜像
build_images() {
    log_info "构建Docker镜像..."
    
    # 构建后端镜像
    log_info "构建后端镜像..."
    docker-compose -f docker-compose.prod.yml build backend
    
    # 构建前端镜像
    log_info "构建前端镜像..."
    docker-compose -f docker-compose.prod.yml build frontend
    
    log_success "镜像构建完成"
}

# 启动服务
start_services() {
    log_info "启动服务..."
    
    # 启动数据库和缓存
    log_info "启动数据库和缓存服务..."
    docker-compose -f docker-compose.prod.yml up -d postgres redis
    
    # 等待数据库启动
    log_info "等待数据库启动..."
    sleep 10
    
    # 运行数据库迁移
    log_info "运行数据库迁移..."
    docker-compose -f docker-compose.prod.yml exec -T backend alembic upgrade head
    
    # 启动后端服务
    log_info "启动后端服务..."
    docker-compose -f docker-compose.prod.yml up -d backend
    
    # 等待后端启动
    log_info "等待后端服务启动..."
    sleep 15
    
    # 启动前端和Nginx
    log_info "启动前端和代理服务..."
    docker-compose -f docker-compose.prod.yml up -d frontend nginx
    
    # 启动监控服务
    log_info "启动监控服务..."
    docker-compose -f docker-compose.prod.yml up -d prometheus grafana loki promtail
    
    log_success "所有服务启动完成"
}

# 健康检查
health_check() {
    log_info "执行健康检查..."
    
    # 检查后端健康状态
    for i in {1..30}; do
        if curl -f http://localhost:8000/health &> /dev/null; then
            log_success "后端服务健康检查通过"
            break
        fi
        if [ $i -eq 30 ]; then
            log_error "后端服务健康检查失败"
            return 1
        fi
        sleep 2
    done
    
    # 检查前端服务
    for i in {1..30}; do
        if curl -f http://localhost:3000 &> /dev/null; then
            log_success "前端服务健康检查通过"
            break
        fi
        if [ $i -eq 30 ]; then
            log_error "前端服务健康检查失败"
            return 1
        fi
        sleep 2
    done
    
    # 检查Nginx代理
    for i in {1..30}; do
        if curl -f http://localhost/health &> /dev/null; then
            log_success "Nginx代理健康检查通过"
            break
        fi
        if [ $i -eq 30 ]; then
            log_error "Nginx代理健康检查失败"
            return 1
        fi
        sleep 2
    done
    
    log_success "所有服务健康检查通过"
}

# 显示部署信息
show_deployment_info() {
    log_success "部署完成！"
    echo
    echo "==================================="
    echo "🚀 Agent对话系统部署信息"
    echo "==================================="
    echo "📱 前端应用: http://localhost"
    echo "🔧 API文档: http://localhost/docs"
    echo "📊 监控面板: http://localhost:3001 (admin/admin)"
    echo "📈 Prometheus: http://localhost:9090"
    echo "📋 Grafana: http://localhost:3001"
    echo "==================================="
    echo
    echo "📝 重要提醒:"
    echo "1. 请修改默认密码"
    echo "2. 配置真实的SSL证书"
    echo "3. 设置正确的域名"
    echo "4. 配置防火墙规则"
    echo "5. 定期备份数据"
    echo
    echo "📚 查看日志: docker-compose -f docker-compose.prod.yml logs -f"
    echo "🔄 重启服务: docker-compose -f docker-compose.prod.yml restart"
    echo "🛑 停止服务: docker-compose -f docker-compose.prod.yml down"
    echo
}

# 清理函数
cleanup() {
    log_info "清理临时文件..."
    # 这里可以添加清理逻辑
}

# 错误处理
error_handler() {
    log_error "部署过程中发生错误，正在清理..."
    cleanup
    exit 1
}

# 主函数
main() {
    echo "==================================="
    echo "🚀 Agent对话系统生产环境部署"
    echo "==================================="
    echo
    
    # 设置错误处理
    trap error_handler ERR
    
    # 执行部署步骤
    check_requirements
    create_directories
    generate_ssl_cert
    build_images
    start_services
    health_check
    show_deployment_info
    
    log_success "部署成功完成！"
}

# 解析命令行参数
case "${1:-}" in
    "build")
        log_info "仅构建镜像..."
        build_images
        ;;
    "start")
        log_info "仅启动服务..."
        start_services
        ;;
    "stop")
        log_info "停止所有服务..."
        docker-compose -f docker-compose.prod.yml down
        ;;
    "restart")
        log_info "重启所有服务..."
        docker-compose -f docker-compose.prod.yml restart
        ;;
    "logs")
        log_info "查看服务日志..."
        docker-compose -f docker-compose.prod.yml logs -f
        ;;
    "status")
        log_info "查看服务状态..."
        docker-compose -f docker-compose.prod.yml ps
        ;;
    "clean")
        log_info "清理所有容器和镜像..."
        docker-compose -f docker-compose.prod.yml down -v --rmi all
        ;;
    "help"|"-h"|"--help")
        echo "用法: $0 [命令]"
        echo
        echo "命令:"
        echo "  (无参数)  完整部署流程"
        echo "  build     仅构建镜像"
        echo "  start     仅启动服务"
        echo "  stop      停止所有服务"
        echo "  restart   重启所有服务"
        echo "  logs      查看服务日志"
        echo "  status    查看服务状态"
        echo "  clean     清理所有容器和镜像"
        echo "  help      显示此帮助信息"
        ;;
    "")
        main
        ;;
    *)
        log_error "未知命令: $1"
        echo "使用 '$0 help' 查看可用命令"
        exit 1
        ;;
esac