#!/bin/bash
# M12 NL2SQL Web API 启动脚本

echo "=========================================="
echo "M12 NL2SQL Web API 服务"
echo "=========================================="

cd "$(dirname "$0")"

export PYTHONPATH="${PYTHONPATH}:$(pwd)"

if [ ! -d "logs/observability" ]; then
    mkdir -p logs/observability
    echo "创建日志目录: logs/observability"
fi

echo ""
echo "启动 FastAPI 后端服务..."
echo "API 文档: http://localhost:8000/docs"
echo "ReDoc 文档: http://localhost:8000/redoc"
echo ""

python -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
