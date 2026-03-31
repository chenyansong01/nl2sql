# M4: SQL 校验与自修复

## 概述

M4 模块为 NL2SQL 系统添加了 SQL 校验与自我修复机制，确保 LLM 生成的 SQL 在执行前经过多层校验，并在发现错误时自动修复。

## 核心功能

1. **SQL 语法校验** - 使用 sqlglot 解析 SQL 语法
2. **Schema 校验** - 检测幻觉字段（不存在的表名/列名）
3. **安全校验** - 阻止危险操作（DROP/DELETE/UPDATE 等）
4. **LLM 自修复** - 通过 Critique 节点让 LLM 修复错误 SQL
5. **条件路由** - validate → critique 循环，最多重试 3 次

## 图结构

```
parse_intent → schema_loader → generate_sql → validate_sql
    → [pass] execute_sql → echo → END
    → [fail] critique_sql → validate_sql (loop)
```

## 验收标准

3 个错误用例（列名错/聚合错/别名错）可自动修复。

## 快速开始

```bash
python tests/test_m4_acceptance.py
```
