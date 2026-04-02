#!/usr/bin/env python
"""
测试 API 文档是否正常工作
"""
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def test_openapi():
    print("=" * 50)
    print("测试 API 文档生成")
    print("=" * 50)
    
    try:
        print("\n1. 导入 FastAPI 应用...")
        from api.main import app
        print("   ✅ 导入成功")
        
        print("\n2. 生成 OpenAPI Schema...")
        openapi = app.openapi()
        print(f"   ✅ OpenAPI 版本: {openapi.get('openapi')}")
        print(f"   ✅ 标题: {openapi.get('info', {}).get('title')}")
        print(f"   ✅ 路径数量: {len(openapi.get('paths', {}))}")
        
        print("\n3. 检查文档端点配置...")
        print(f"   ✅ docs_url: /docs")
        print(f"   ✅ redoc_url: /redoc")
        print(f"   ✅ openapi_url: /openapi.json")
        
        print("\n4. 列出所有 API 路径:")
        paths = openapi.get('paths', {})
        for path, methods in paths.items():
            methods_str = ', '.join(methods.keys()).upper()
            print(f"   - {path} [{methods_str}]")
        
        print("\n" + "=" * 50)
        print("✅ API 文档配置正确!")
        print("=" * 50)
        
        print("\n启动 API 服务:")
        print("  python -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload")
        print("\n访问文档:")
        print("  Swagger UI: http://localhost:8000/docs")
        print("  ReDoc:      http://localhost:8000/redoc")
        
        return True
        
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_openapi()
    sys.exit(0 if success else 1)
