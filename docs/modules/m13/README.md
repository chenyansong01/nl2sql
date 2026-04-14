# M13: NL2SQL 系统部署与配置

## 模块概述

M13 实现完整的 NL2SQL 系统部署与配置，包括 Docker 容器化、多环境配置、一键部署自动化、数据自动导入和生产级安全设置。

## 🎯 目标要求

- ✅ Docker Compose 一键部署
- ✅ Dev/Prod 环境区分
- ✅ 启动脚本自动导入数据与索引
- ✅ 15分钟内可跑通端到端 Demo

## 🏗️ 架构设计

### 容器化架构

```
Dockerfile (Multi-stage)
├── base           # 基础环境 (Python 3.11)
├── development    # 开发环境 (调试工具、热重载)
├── production     # 生产环境 (安全加固、资源限制)
└── init           # 数据初始化环境
```

### 服务编排架构

#### Development Environment (docker-compose.dev.yaml)

```
├── nl2sql         # 主应用服务
├── redis          # 缓存服务
├── adminer        # 数据库管理
├── minio          # 对象存储
├── grafana        # 监控面板
└── prometheus     # 指标收集
```

#### Production Environment (docker-compose.prod.yaml)

```
├── nl2sql         # 主应用服务
├── redis          # 缓存服务
├── nginx          # 反向代理
├── fluentd        # 日志聚合
└── db-backup      # 数据备份
```

### 数据初始化架构

```
scripts/init_data.py
├── create_directories()    # 创建目录结构
├── download_database()     # 初始化数据库
├── create_rag_corpus()     # 创建 RAG 语料
├── create_schema_json()    # 生成 Schema
├── create_initial_logs()   # 创建日志文件
└── create_config_files()   # 生成配置文件
```

## 📁 文件结构

```
rookie-nl2sql/
├── docker/
│   ├── Dockerfile              # 多阶段构建
│   ├── docker-compose.dev.yaml # 开发环境
│   ├── docker-compose.prod.yaml# 生产环境
│   ├── docker-compose.init.yaml# 初始化环境
│   └── .dockerignore           # Docker 忽略文件
├── deploy/
│   ├── deploy.sh               # 一键部署脚本
│   ├── nginx/
│   │   └── nginx.conf          # Nginx 配置
│   └── prometheus/
│       └── prometheus.yml      # Prometheus 配置
├── scripts/
│   ├── init_data.py            # 数据初始化脚本
│   └── health_check.py         # 健康检查脚本
├── configs/
│   ├── dev.yaml                # 开发环境配置
│   └── prod.yaml               # 生产环境配置
└── start_m13_demo.py           # Demo 启动脚本
```

## 🚀 快速开始

### 方式一：一键部署（推荐）

```bash
# 克隆项目
git clone <repository-url>
cd rookie-nl2sql

# 一键部署
./deploy/deploy.sh

# 或使用 Python 脚本
python start_m13_demo.py
```

### 方式二：Docker Compose

```bash
# 开发环境
docker compose -f docker/docker-compose.dev.yaml up -d

# 生产环境
docker compose -f docker/docker-compose.prod.yaml up -d

# 初始化数据
docker compose -f docker/docker-compose.init.yaml up --build
```

### 方式三：手动部署

```bash
# 1. 初始化数据
python scripts/init_data.py

# 2. 启动 API 服务
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000

# 3. 启动前端界面
python -m streamlit run frontend/app.py --server.port 8501
```

## 🔧 配置说明

### 环境变量

| 变量名                | 说明               | 默认值                      |
| ------------------ | ---------------- | ------------------------ |
| `LLM_PROVIDER`     | LLM 提供商          | `deepseek`               |
| `DEEPSEEK_API_KEY` | DeepSeek API Key | -                        |
| `ENVIRONMENT`      | 运行环境             | `development`            |
| `LOG_LEVEL`        | 日志级别             | `INFO`                   |
| `REDIS_URL`        | Redis 连接地址       | `redis://localhost:6379` |

### 多环境配置

#### 开发环境 (dev.yaml)

- 调试模式启用
- 热重载支持
- 详细日志输出
- 监控服务启用

#### 生产环境 (prod.yaml)

- 安全加固配置
- 资源限制设置
- 日志聚合配置
- 备份策略启用

## 📊 监控与可观测性

### Prometheus 指标

- `nl2sql_query_total` - 查询总数
- `nl2sql_query_duration_seconds` - 查询耗时
- `nl2sql_query_errors_total` - 错误总数
- `nl2sql_cache_hits_total` - 缓存命中数

### Grafana 面板

- 查询性能监控
- 错误率分析
- 缓存效率统计
- 资源使用情况

## 🔒 安全配置

### 网络安全

- Nginx 反向代理
- HTTPS 支持
- CORS 配置
- Rate Limiting

### 应用安全

- 非 root 用户运行
- 只读文件系统
- 资源限制
- 敏感信息加密

## 📝 部署检查清单

- [ ] 环境变量配置完成
- [ ] 数据库初始化成功
- [ ] RAG 索引创建完成
- [ ] API 服务健康检查通过
- [ ] 前端界面可访问
- [ ] 监控服务正常运行
- [ ] 日志收集正常

## 🧪 验收测试

```bash
# 运行 M13 验收测试
python tests/test_m13_acceptance.py
```

### 验收标准

1. **Docker 镜像构建成功** - 多阶段构建无错误
2. **服务启动正常** - 所有容器健康
3. **数据初始化完成** - 数据库和 RAG 索引就绪
4. **API 可访问** - 健康检查返回正常
5. **前端可访问** - Streamlit 界面正常
6. **端到端查询成功** - 完整流程可执行

## 🛠️ 故障排查

### 常见问题

**Q: Docker 构建失败？**

```bash
# 清理 Docker 缓存
docker system prune -a
docker builder prune

# 重新构建
docker-compose -f docker/docker-compose.dev.yaml build --no-cache
```

**Q: 服务无法启动？**

```bash
# 查看日志
docker-compose -f docker/docker-compose.dev.yaml logs nl2sql

# 检查端口占用
netstat -tlnp | grep -E '8000|8501|6379'
```

**Q: 数据初始化失败？**

```bash
# 手动初始化
python scripts/init_data.py --force

# 检查权限
chmod -R 755 data/ logs/
```

## 📚 相关文档

- [Dockerfile 最佳实践](./dockerfile-best-practices.md)
- [Docker Compose 配置详解](./compose-config.md)
- [生产环境部署指南](./production-deployment.md)
- [监控配置说明](./monitoring.md)

## 下一步

- 配置 CI/CD 流水线
- 设置自动备份策略
- 配置日志告警规则
- 性能调优

