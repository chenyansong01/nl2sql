#!/bin/bash
# M12 NL2SQL Streamlit 前端启动脚本

echo "=========================================="
echo "M12 NL2SQL Streamlit 前端"
echo "=========================================="

cd "$(dirname "$0")/.."

export PYTHONPATH="${PYTHONPATH}:$(pwd)"

export NL2SQL_API_URL="${NL2SQL_API_URL:-http://localhost:8000}"

echo ""
echo "启动 Streamlit 前端..."
echo "前端地址: http://localhost:8501"
echo "API 地址: $NL2SQL_API_URL"
echo ""

python -m streamlit run frontend/app.py --server.port 8501 --server.address 0.0.0.0
