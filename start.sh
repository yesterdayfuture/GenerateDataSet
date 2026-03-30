#!/bin/bash

echo "======================================"
echo "GenerateDataset 智能生成数据集平台"
echo "======================================"

PROJECT_DIR="/Users/zhangtian/gitProject/GenerateDataSet"
cd "$PROJECT_DIR"

echo ""
echo "[1/5] 检查Python环境..."
if command -v python3 &> /dev/null; then
    echo "✓ Python3 已安装"
else
    echo "✗ Python3 未安装"
    exit 1
fi

echo ""
echo "[2/5] 检查Node.js环境..."
if command -v node &> /dev/null; then
    echo "✓ Node.js 已安装"
else
    echo "✗ Node.js 未安装"
    exit 1
fi

echo ""
echo "[3/5] 安装后端依赖..."
cd "$PROJECT_DIR/backend"
pip install -r requirements.txt -q
echo "✓ 后端依赖安装完成"

echo ""
echo "[4/5] 初始化数据库..."
cd "$PROJECT_DIR/backend"
python init_db.py
echo "✓ 数据库初始化完成"

echo ""
echo "[5/5] 安装前端依赖..."
cd "$PROJECT_DIR/frontend"
if [ ! -d "node_modules" ]; then
    npm install
fi
echo "✓ 前端依赖安装完成"

echo ""
echo "======================================"
echo "启动服务..."
echo "======================================"
echo ""
echo "后端服务: http://localhost:8000"
echo "前端服务: http://localhost:3000"
echo "API文档:  http://localhost:8000/docs"
echo ""
echo "默认管理员账户:"
echo "  用户名: root"
echo "  密码: root123"
echo ""
echo "按 Ctrl+C 停止所有服务"
echo "======================================"

cd "$PROJECT_DIR/backend"
echo "启动后端服务..."
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

cd "$PROJECT_DIR/frontend"
echo "启动前端服务..."
npm run dev &
FRONTEND_PID=$!

echo ""
echo "后端服务PID: $BACKEND_PID"
echo "前端服务PID: $FRONTEND_PID"
echo ""
echo "服务正在启动，请稍候..."

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; echo '已停止所有服务'; exit 0" INT TERM

wait $BACKEND_PID
