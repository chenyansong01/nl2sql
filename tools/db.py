"""
Database tools for NL2SQL system.
M2: Provides query() function for executing SQL against SQLite database.
"""
import sys
import sqlite3
import os
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime

_PROJECT_ROOT = Path(__file__).parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from configs.config import config


_DEFAULT_DB_PATH = str(_PROJECT_ROOT / "data" / "chinook.db")


def _get_db_path() -> str:
    """Get database path from config, falling back to default."""
    db_path = config.get("db_path", _DEFAULT_DB_PATH)
    if not os.path.isabs(db_path):
        db_path = str(_PROJECT_ROOT / db_path)
    return db_path


def _ensure_db_exists(db_path: str):
    """Create the database with sample data if it does not exist or is empty."""
    if os.path.exists(db_path):
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM orders")
            count = cursor.fetchone()[0]
            conn.close()
            if count > 0:
                return
        except Exception:
            pass
        os.remove(db_path)

    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    c = conn.cursor()

    c.execute("""CREATE TABLE IF NOT EXISTS customers (
        customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, email TEXT, country TEXT, city TEXT,
        age INTEGER, status TEXT DEFAULT 'active', total_spent REAL DEFAULT 0.0)""")

    c.execute("""CREATE TABLE IF NOT EXISTS orders (
        order_id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL, product_name TEXT NOT NULL,
        quantity INTEGER DEFAULT 1, price REAL NOT NULL,
        order_date TEXT NOT NULL, status TEXT DEFAULT 'completed',
        FOREIGN KEY (customer_id) REFERENCES customers(customer_id))""")

    c.execute("""CREATE TABLE IF NOT EXISTS products (
        product_id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_name TEXT NOT NULL, category TEXT NOT NULL,
        price REAL NOT NULL, stock INTEGER DEFAULT 0)""")

    c.execute("""CREATE TABLE IF NOT EXISTS employees (
        employee_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, department TEXT NOT NULL,
        salary REAL NOT NULL, age INTEGER, hire_date TEXT NOT NULL)""")

    c.execute("""CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, email TEXT, age INTEGER,
        status TEXT DEFAULT 'active', created_at TEXT NOT NULL)""")

    c.executemany("INSERT INTO customers VALUES (?,?,?,?,?,?,?,?)", [
        (1, "张三", "zhangsan@example.com", "中国", "北京", 28, "active", 15000.00),
        (2, "李四", "lisi@example.com", "中国", "上海", 35, "active", 28000.50),
        (3, "王五", "wangwu@example.com", "中国", "广州", 22, "inactive", 3200.00),
        (4, "赵六", "zhaoliu@example.com", "中国", "深圳", 30, "active", 45000.00),
        (5, "Alice", "alice@example.com", "USA", "New York", 25, "active", 9800.00),
        (6, "Bob", "bob@example.com", "USA", "Los Angeles", 40, "active", 22000.00),
        (7, "Charlie", "charlie@example.com", "UK", "London", 33, "inactive", 5600.00),
        (8, "David", "david@example.com", "UK", "Manchester", 27, "active", 12300.00),
    ])

    c.executemany("INSERT INTO products VALUES (?,?,?,?,?)", [
        (1, "iPhone 15", "电子产品", 7999.00, 100),
        (2, "MacBook Pro", "电子产品", 14999.00, 50),
        (3, "AirPods Pro", "电子产品", 1899.00, 200),
        (4, "iPad Air", "电子产品", 4799.00, 80),
        (5, "机械键盘", "外设", 599.00, 150),
        (6, "显示器", "外设", 2999.00, 60),
        (7, "鼠标", "外设", 299.00, 300),
        (8, "笔记本支架", "配件", 199.00, 500),
    ])

    c.executemany("INSERT INTO orders VALUES (?,?,?,?,?,?,?)", [
        (1, 1, "iPhone 15", 1, 7999.00, "2023-01-15", "completed"),
        (2, 1, "AirPods Pro", 2, 1899.00, "2023-02-20", "completed"),
        (3, 1, "机械键盘", 1, 599.00, "2023-03-10", "completed"),
        (4, 2, "MacBook Pro", 1, 14999.00, "2023-01-25", "completed"),
        (5, 2, "显示器", 2, 2999.00, "2023-04-05", "completed"),
        (6, 2, "iPad Air", 1, 4799.00, "2023-05-12", "completed"),
        (7, 3, "鼠标", 3, 299.00, "2023-02-14", "completed"),
        (8, 3, "笔记本支架", 2, 199.00, "2023-03-20", "cancelled"),
        (9, 4, "iPhone 15", 2, 7999.00, "2023-01-05", "completed"),
        (10, 4, "MacBook Pro", 1, 14999.00, "2023-02-28", "completed"),
        (11, 4, "AirPods Pro", 3, 1899.00, "2023-06-15", "completed"),
        (12, 4, "iPad Air", 2, 4799.00, "2023-07-20", "completed"),
        (13, 5, "iPhone 15", 1, 7999.00, "2023-03-01", "completed"),
        (14, 6, "MacBook Pro", 1, 14999.00, "2023-04-10", "completed"),
        (15, 6, "机械键盘", 2, 599.00, "2023-05-22", "completed"),
        (16, 7, "AirPods Pro", 1, 1899.00, "2023-06-30", "completed"),
        (17, 8, "iPad Air", 1, 4799.00, "2023-07-15", "completed"),
        (18, 8, "显示器", 1, 2999.00, "2023-08-01", "completed"),
        (19, 1, "鼠标", 2, 299.00, "2023-08-10", "completed"),
        (20, 2, "笔记本支架", 1, 199.00, "2023-09-05", "completed"),
    ])

    c.executemany("INSERT INTO employees VALUES (?,?,?,?,?,?)", [
        (1, "陈一", "技术部", 25000.00, 30, "2021-03-15"),
        (2, "周二", "技术部", 30000.00, 35, "2020-06-01"),
        (3, "吴三", "技术部", 22000.00, 28, "2022-01-10"),
        (4, "郑四", "市场部", 18000.00, 32, "2021-09-20"),
        (5, "王五", "市场部", 20000.00, 29, "2022-04-15"),
        (6, "刘六", "财务部", 28000.00, 38, "2019-11-01"),
        (7, "孙七", "财务部", 24000.00, 33, "2020-08-20"),
        (8, "周八", "人事部", 16000.00, 26, "2023-02-01"),
        (9, "黄九", "人事部", 17000.00, 31, "2022-07-15"),
        (10, "林十", "技术部", 35000.00, 40, "2018-05-01"),
    ])

    c.executemany("INSERT INTO users VALUES (?,?,?,?,?,?)", [
        (1, "user1", "user1@test.com", 20, "active", "2023-01-01 10:00:00"),
        (2, "user2", "user2@test.com", 25, "active", "2023-01-05 14:30:00"),
        (3, "user3", "user3@test.com", 30, "inactive", "2023-02-10 09:15:00"),
        (4, "user4", "user4@test.com", 18, "active", "2023-03-15 16:45:00"),
        (5, "user5", "user5@test.com", 40, "active", "2023-04-20 11:00:00"),
        (6, "user6", "user6@test.com", 22, "active", "2023-05-25 08:30:00"),
        (7, "user7", "user7@test.com", 35, "inactive", "2023-06-30 13:20:00"),
        (8, "user8", "user8@test.com", 28, "active", "2023-07-10 15:00:00"),
        (9, "user9", "user9@test.com", 45, "active", "2023-08-15 10:10:00"),
        (10, "user10", "user10@test.com", 19, "active", "2023-09-20 17:30:00"),
    ])

    conn.commit()
    conn.close()


def query(sql: str, max_rows: int = 1000) -> Dict[str, Any]:
    """
    Execute a SELECT query against the database.

    Args:
        sql: SQL statement to execute (SELECT only)
        max_rows: Maximum number of rows to return

    Returns:
        Dictionary with execution results:
        {
            "ok": bool,
            "columns": list[str] | None,
            "rows": list[tuple] | None,
            "row_count": int,
            "error": str | None
        }
    """
    db_path = _get_db_path()
    _ensure_db_exists(db_path)

    sql = sql.strip().rstrip(";").strip()
    sql_upper = sql.upper()
    if not sql_upper.startswith("SELECT"):
        return {
            "ok": False,
            "columns": None,
            "rows": None,
            "row_count": 0,
            "error": f"Only SELECT queries are allowed. Got: {sql_upper[:20]}"
        }

    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute(sql)

        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        rows = cursor.fetchmany(max_rows)
        row_count = len(rows)

        conn.close()

        return {
            "ok": True,
            "columns": columns,
            "rows": [tuple(row) for row in rows],
            "row_count": row_count,
            "error": None
        }

    except sqlite3.Error as e:
        return {
            "ok": False,
            "columns": None,
            "rows": None,
            "row_count": 0,
            "error": str(e)
        }


def execute_query(sql: str, max_rows: int = 1000) -> Dict[str, Any]:
    """Alias for query() for backward compatibility."""
    return query(sql, max_rows)


def format_result(result: Dict[str, Any]) -> str:
    """Format query result as a readable string."""
    if not result.get("ok"):
        return f"查询失败: {result.get('error', '未知错误')}"
    
    columns = result.get("columns", [])
    rows = result.get("rows", [])
    
    if not columns or not rows:
        return "查询成功，无数据返回"
    
    lines = []
    header = " | ".join(str(col) for col in columns)
    separator = "-+-".join("-" * len(str(col)) for col in columns)
    lines.append(header)
    lines.append(separator)
    
    for row in rows[:10]:
        line = " | ".join(str(val) if val is not None else "NULL" for val in row)
        lines.append(line)
    
    if len(rows) > 10:
        lines.append(f"... ({len(rows) - 10} more rows)")
    
    return "\n".join(lines)


def get_table_names() -> List[str]:
    """Get list of all table names in the database."""
    db_path = _get_db_path()
    _ensure_db_exists(db_path)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = [row[0] for row in cursor.fetchall()]
    conn.close()
    return tables


def get_table_schema(table_name: str) -> Optional[Dict[str, Any]]:
    """Get schema information for a specific table."""
    db_path = _get_db_path()
    _ensure_db_exists(db_path)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = cursor.fetchall()

    if not columns:
        conn.close()
        return None

    col_info = []
    for col in columns:
        col_info.append({
            "name": col[1],
            "type": col[2],
            "notnull": bool(col[3]),
            "default": col[4],
            "primary_key": bool(col[5])
        })

    conn.close()
    return {"table_name": table_name, "columns": col_info}


def get_table_foreign_keys(table_name: str) -> List[Dict[str, Any]]:
    """Get foreign key information for a specific table."""
    db_path = _get_db_path()
    _ensure_db_exists(db_path)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute(f"PRAGMA foreign_key_list({table_name})")
    fks = cursor.fetchall()

    fk_info = []
    for fk in fks:
        fk_info.append({
            "id": fk[0],
            "seq": fk[1],
            "table": fk[2],
            "from": fk[3],
            "to": fk[4],
            "on_update": fk[5],
            "on_delete": fk[6],
            "match": fk[7]
        })

    conn.close()
    return fk_info


def get_full_schema() -> str:
    """
    Extract full database schema as a formatted string for LLM prompt injection.

    Returns:
        Formatted schema string with all tables and columns
    """
    db_path = _get_db_path()
    _ensure_db_exists(db_path)

    tables = get_table_names()
    tables = [t for t in tables if not t.startswith("sqlite_")]

    lines = []
    for table in tables:
        schema = get_table_schema(table)
        if schema is None:
            continue
        
        # Get foreign keys for this table
        foreign_keys = get_table_foreign_keys(table)
        fk_map = {fk['from']: fk for fk in foreign_keys}
        
        lines.append(f"### {table} 表")
        lines.append("| 列名 | 类型 | 说明 |")
        lines.append("|------|------|------|")
        for col in schema["columns"]:
            pk = " (主键)" if col["primary_key"] else ""
            fk_info = ""
            if col['name'] in fk_map:
                fk = fk_map[col['name']]
                fk_info = f" (外键，关联 {fk['table']}.{fk['to']})"
            lines.append(f"| {col['name']} | {col['type']}{pk}{fk_info} | |")
        lines.append("")

    return "\n".join(lines)


if __name__ == "__main__":
    print("=== Database Tools Test ===\n")

    print(f"DB Path: {_get_db_path()}")
    print(f"Tables: {get_table_names()}\n")

    for table in get_table_names():
        schema = get_table_schema(table)
        print(f"Table: {schema['table_name']}")
        for col in schema["columns"]:
            pk = " [PK]" if col["primary_key"] else ""
            print(f"  - {col['name']} ({col['type']}){pk}")
        print()

    result = query("SELECT COUNT(*) as total FROM orders")
    print(f"Query: SELECT COUNT(*) as total FROM orders")
    print(f"Result: ok={result['ok']}, rows={result['rows']}")
