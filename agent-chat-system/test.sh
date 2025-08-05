#!/bin/bash

# Agent对话系统测试脚本
echo "🧪 开始系统集成测试..."

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 测试结果统计
TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0

# 测试函数
run_test() {
    local test_name="$1"
    local test_command="$2"
    
    echo -n "测试: $test_name ... "
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    
    if eval "$test_command" > /dev/null 2>&1; then
        echo -e "${GREEN}✅ 通过${NC}"
        PASSED_TESTS=$((PASSED_TESTS + 1))
        return 0
    else
        echo -e "${RED}❌ 失败${NC}"
        FAILED_TESTS=$((FAILED_TESTS + 1))
        return 1
    fi
}

# 检查服务状态
check_service() {
    local service_name="$1"
    local port="$2"
    
    echo -n "检查服务: $service_name (端口 $port) ... "
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    
    if curl -s "http://localhost:$port" > /dev/null 2>&1; then
        echo -e "${GREEN}✅ 运行中${NC}"
        PASSED_TESTS=$((PASSED_TESTS + 1))
        return 0
    else
        echo -e "${RED}❌ 无法连接${NC}"
        FAILED_TESTS=$((FAILED_TESTS + 1))
        return 1
    fi
}

# API测试
test_api() {
    local endpoint="$1"
    local expected_status="$2"
    local description="$3"
    
    echo -n "API测试: $description ... "
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    
    local status_code=$(curl -s -o /dev/null -w "%{http_code}" "http://localhost:8000$endpoint")
    
    if [ "$status_code" = "$expected_status" ]; then
        echo -e "${GREEN}✅ 通过 ($status_code)${NC}"
        PASSED_TESTS=$((PASSED_TESTS + 1))
        return 0
    else
        echo -e "${RED}❌ 失败 (期望: $expected_status, 实际: $status_code)${NC}"
        FAILED_TESTS=$((FAILED_TESTS + 1))
        return 1
    fi
}

echo "🔍 检查Docker服务状态..."
if ! docker-compose ps | grep -q "Up"; then
    echo -e "${YELLOW}⚠️  Docker服务未运行，尝试启动...${NC}"
    docker-compose up -d
    sleep 10
fi

echo ""
echo "🌐 测试服务连接..."

# 测试基础服务连接
check_service "前端应用" "3000"
check_service "后端API" "8000"

echo ""
echo "🔌 测试API端点..."

# 测试API端点
test_api "/docs" "200" "API文档"
test_api "/health" "200" "健康检查"
test_api "/api/v1/auth/register" "422" "注册端点"
test_api "/api/v1/auth/login" "422" "登录端点"

echo ""
echo "🗄️  测试数据库连接..."

# 测试数据库连接
run_test "PostgreSQL连接" "docker-compose exec -T postgres pg_isready -U postgres"
run_test "Redis连接" "docker-compose exec -T redis redis-cli ping | grep -q PONG"

echo ""
echo "📦 测试前端构建..."

# 测试前端构建
cd frontend/agent-chat-frontend
if [ -d "node_modules" ]; then
    run_test "前端依赖检查" "npm list --depth=0"
    run_test "前端类型检查" "npm run type-check || npx tsc --noEmit"
    run_test "前端构建测试" "npm run build"
else
    echo -e "${YELLOW}⚠️  前端依赖未安装，跳过前端测试${NC}"
fi
cd ../..

echo ""
echo "🔧 测试后端功能..."

# 测试后端功能
run_test "后端依赖检查" "docker-compose exec -T backend pip check"
run_test "数据库迁移检查" "docker-compose exec -T backend alembic current"

echo ""
echo "📊 测试结果统计:"
echo "================================"
echo -e "总测试数: ${YELLOW}$TOTAL_TESTS${NC}"
echo -e "通过: ${GREEN}$PASSED_TESTS${NC}"
echo -e "失败: ${RED}$FAILED_TESTS${NC}"
echo -e "成功率: ${YELLOW}$(( PASSED_TESTS * 100 / TOTAL_TESTS ))%${NC}"

if [ $FAILED_TESTS -eq 0 ]; then
    echo ""
    echo -e "${GREEN}🎉 所有测试通过！系统运行正常。${NC}"
    exit 0
else
    echo ""
    echo -e "${RED}⚠️  有 $FAILED_TESTS 个测试失败，请检查系统配置。${NC}"
    echo ""
    echo "🛠️  故障排除建议:"
    echo "1. 检查Docker服务是否正常运行: docker-compose ps"
    echo "2. 查看服务日志: docker-compose logs"
    echo "3. 检查端口占用: netstat -tulpn | grep -E ':(3000|8000|5432|6379)'"
    echo "4. 重启服务: docker-compose restart"
    exit 1
fi