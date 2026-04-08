# M5: 执行安全与沙箱

## 概述

M5 模块为 NL2SQL 系统添加了执行安全防护与权限隔离，确保 SQL 在受控沙箱环境中执行。

## 核心功能

1. **操作白名单** — 仅允许 SELECT 操作
2. **危险关键字检测** — 拦截 DROP/DELETE/UPDATE/INSERT 等
3. **危险模式检测** — 拦截多语句注入、LOAD EXTENSION 等
4. **只读连接** — SQLite URI mode=ro
5. **行数限制** — fetchmany(max_rows)
6. **超时控制** — SIGALRM 信号
7. **执行日志** — SQLLogger 记录所有执行历史
8. **结构化错误** — error_code + block_reason

## 验收标准

恶意 SQL 被拒且返回结构化错误信息。

## 快速开始

```bash
python tests/test_m5_acceptance.py
```

## 下一步

- **M6 (06-rag-domain-qa)**: RAG 行业黑话与 QA-SQL 检索，提升对行业黑话的理解能力
- **M7 (07-dialog-clarify)**: 多轮对话与澄清，识别模糊问题并主动向用户澄清
