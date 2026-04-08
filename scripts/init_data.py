"""
M13: Data Initialization Script
Initializes database, RAG corpus, and configuration files.
"""
import os
import sys
import json
import sqlite3
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any

project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))


class DataInitializer:
    """Initialize all data for NL2SQL system."""
    
    def __init__(self, force: bool = False):
        self.project_root = project_root
        self.data_dir = self.project_root / "data"
        self.logs_dir = self.project_root / "logs"
        self.configs_dir = self.project_root / "configs"
        self.force = force
        self.results = {
            "directories": False,
            "database": False,
            "rag_corpus": False,
            "schema": False,
            "logs": False,
            "configs": False,
        }
    
    def create_directories(self) -> bool:
        """Create necessary directory structure."""
        print("\n=== Creating Directories ===")
        
        directories = [
            self.data_dir,
            self.logs_dir,
            self.logs_dir / "observability",
            self.configs_dir,
        ]
        
        for directory in directories:
            if directory.exists() and self.force:
                print(f"  Removing existing: {directory}")
                shutil.rmtree(directory)
            
            directory.mkdir(parents=True, exist_ok=True)
            print(f"  ✓ Created: {directory}")
        
        self.results["directories"] = True
        return True
    
    def create_database(self) -> bool:
        """Create and populate Chinook database."""
        print("\n=== Creating Database ===")
        
        db_path = self.data_dir / "chinook.db"
        
        if db_path.exists() and not self.force:
            print(f"  ✓ Database exists: {db_path}")
            self.results["database"] = True
            return True
        
        if db_path.exists():
            db_path.unlink()
        
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        cursor.executescript("""
            CREATE TABLE customers (
                customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT,
                country TEXT,
                city TEXT,
                age INTEGER,
                status TEXT DEFAULT 'active',
                total_spent REAL DEFAULT 0.0
            );

            CREATE TABLE orders (
                order_id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                product_name TEXT NOT NULL,
                quantity INTEGER DEFAULT 1,
                price REAL NOT NULL,
                order_date TEXT NOT NULL,
                status TEXT DEFAULT 'completed',
                FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
            );

            CREATE TABLE products (
                product_id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name TEXT NOT NULL,
                category TEXT NOT NULL,
                price REAL NOT NULL,
                stock INTEGER DEFAULT 0
            );

            CREATE TABLE employees (
                employee_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                department TEXT NOT NULL,
                salary REAL NOT NULL,
                age INTEGER,
                hire_date TEXT NOT NULL
            );

            CREATE TABLE users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT,
                age INTEGER,
                status TEXT DEFAULT 'active',
                created_at TEXT NOT NULL
            );

            INSERT INTO customers (name, email, country, city, age, status, total_spent) VALUES
                ('张三', 'zhangsan@example.com', '中国', '北京', 28, 'active', 15000.00),
                ('李四', 'lisi@example.com', '中国', '上海', 35, 'active', 28000.50),
                ('王五', 'wangwu@example.com', '中国', '广州', 22, 'inactive', 3200.00),
                ('赵六', 'zhaoliu@example.com', '中国', '深圳', 30, 'active', 45000.00),
                ('Alice', 'alice@example.com', 'USA', 'New York', 25, 'active', 9800.00),
                ('Bob', 'bob@example.com', 'USA', 'Los Angeles', 40, 'active', 22000.00),
                ('Charlie', 'charlie@example.com', 'UK', 'London', 33, 'inactive', 5600.00),
                ('David', 'david@example.com', 'UK', 'Manchester', 27, 'active', 12300.00);

            INSERT INTO products (product_name, category, price, stock) VALUES
                ('iPhone 15', '电子产品', 7999.00, 100),
                ('MacBook Pro', '电子产品', 14999.00, 50),
                ('AirPods Pro', '电子产品', 1899.00, 200),
                ('iPad Air', '电子产品', 4799.00, 80),
                ('机械键盘', '外设', 599.00, 150),
                ('显示器', '外设', 2999.00, 60),
                ('鼠标', '外设', 299.00, 300),
                ('笔记本支架', '配件', 199.00, 500);

            INSERT INTO orders (customer_id, product_name, quantity, price, order_date, status) VALUES
                (1, 'iPhone 15', 1, 7999.00, '2023-01-15', 'completed'),
                (1, 'AirPods Pro', 2, 1899.00, '2023-02-20', 'completed'),
                (1, '机械键盘', 1, 599.00, '2023-03-10', 'completed'),
                (2, 'MacBook Pro', 1, 14999.00, '2023-01-25', 'completed'),
                (2, '显示器', 2, 2999.00, '2023-04-05', 'completed'),
                (2, 'iPad Air', 1, 4799.00, '2023-05-12', 'completed'),
                (3, '鼠标', 3, 299.00, '2023-02-14', 'completed'),
                (3, '笔记本支架', 2, 199.00, '2023-03-20', 'cancelled'),
                (4, 'iPhone 15', 2, 7999.00, '2023-01-05', 'completed'),
                (4, 'MacBook Pro', 1, 14999.00, '2023-02-28', 'completed'),
                (4, 'AirPods Pro', 3, 1899.00, '2023-06-15', 'completed'),
                (4, 'iPad Air', 2, 4799.00, '2023-07-20', 'completed'),
                (5, 'iPhone 15', 1, 7999.00, '2023-03-01', 'completed'),
                (6, 'MacBook Pro', 1, 14999.00, '2023-04-10', 'completed'),
                (6, '机械键盘', 2, 599.00, '2023-05-22', 'completed'),
                (7, 'AirPods Pro', 1, 1899.00, '2023-06-30', 'completed'),
                (8, 'iPad Air', 1, 4799.00, '2023-07-15', 'completed'),
                (8, '显示器', 1, 2999.00, '2023-08-01', 'completed'),
                (1, '鼠标', 2, 299.00, '2023-08-10', 'completed'),
                (2, '笔记本支架', 1, 199.00, '2023-09-05', 'completed');

            INSERT INTO employees (name, department, salary, age, hire_date) VALUES
                ('陈一', '技术部', 25000.00, 30, '2021-03-15'),
                ('周二', '技术部', 30000.00, 35, '2020-06-01'),
                ('吴三', '技术部', 22000.00, 28, '2022-01-10'),
                ('郑四', '市场部', 18000.00, 32, '2021-09-20'),
                ('王五', '市场部', 20000.00, 29, '2022-04-15'),
                ('刘六', '财务部', 28000.00, 38, '2019-11-01'),
                ('孙七', '财务部', 24000.00, 33, '2020-08-20'),
                ('周八', '人事部', 16000.00, 26, '2023-02-01'),
                ('黄九', '人事部', 17000.00, 31, '2022-07-15'),
                ('林十', '技术部', 35000.00, 40, '2018-05-01');

            INSERT INTO users (name, email, age, status, created_at) VALUES
                ('user1', 'user1@test.com', 20, 'active', '2023-01-01 10:00:00'),
                ('user2', 'user2@test.com', 25, 'active', '2023-01-05 14:30:00'),
                ('user3', 'user3@test.com', 30, 'inactive', '2023-02-10 09:15:00'),
                ('user4', 'user4@test.com', 18, 'active', '2023-03-15 16:45:00'),
                ('user5', 'user5@test.com', 40, 'active', '2023-04-20 11:00:00'),
                ('user6', 'user6@test.com', 22, 'active', '2023-05-25 08:30:00'),
                ('user7', 'user7@test.com', 35, 'inactive', '2023-06-30 13:20:00'),
                ('user8', 'user8@test.com', 28, 'active', '2023-07-10 15:00:00'),
                ('user9', 'user9@test.com', 45, 'active', '2023-08-15 10:10:00'),
                ('user10', 'user10@test.com', 19, 'active', '2023-09-20 17:30:00');
        """)
        
        conn.commit()
        conn.close()
        
        print(f"  ✓ Database created: {db_path}")
        self.results["database"] = True
        return True
    
    def create_rag_corpus(self) -> bool:
        """Create RAG corpus files."""
        print("\n=== Creating RAG Corpus ===")
        
        domain_terms_path = self.data_dir / "domain_terms.jsonl"
        qa_pairs_path = self.data_dir / "qa_pairs.jsonl"
        
        domain_terms = [
            {"term": "GMV", "meaning": "商品交易总额", "category": "电商"},
            {"term": "DAU", "meaning": "日活跃用户数", "category": "通用"},
            {"term": "MAU", "meaning": "月活跃用户数", "category": "通用"},
            {"term": "ARPU", "meaning": "每用户平均收入", "category": "电商"},
            {"term": "转化率", "meaning": "访客转化为客户的比率", "category": "电商"},
            {"term": "客单价", "meaning": "平均每笔订单金额", "category": "电商"},
            {"term": "复购率", "meaning": "重复购买客户比例", "category": "电商"},
            {"term": "SKU", "meaning": "库存单位", "category": "电商"},
            {"term": "ROI", "meaning": "投资回报率", "category": "金融"},
            {"term": "KPI", "meaning": "关键绩效指标", "category": "通用"},
            {"term": "留存率", "meaning": "用户持续使用产品的比例", "category": "通用"},
            {"term": "活跃用户", "meaning": "有互动行为的用户", "category": "通用"},
            {"term": "新客", "meaning": "首次购买的客户", "category": "电商"},
            {"term": "老客", "meaning": "重复购买的客户", "category": "电商"},
            {"term": "退款率", "meaning": "退款订单占总订单比例", "category": "电商"},
            {"term": "毛利率", "meaning": "毛利占销售收入比例", "category": "金融"},
            {"term": "净利率", "meaning": "净利润占销售收入比例", "category": "金融"},
            {"term": "同比增长", "meaning": "与去年同期相比增长", "category": "通用"},
            {"term": "环比增长", "meaning": "与上一期相比增长", "category": "通用"},
            {"term": "用户画像", "meaning": "用户特征标签集合", "category": "通用"},
        ]
        
        qa_pairs = [
            {"question": "查询所有用户", "sql": "SELECT * FROM users;"},
            {"question": "查询所有客户信息", "sql": "SELECT * FROM customers;"},
            {"question": "统计用户总数", "sql": "SELECT COUNT(*) as total_users FROM users;"},
            {"question": "查询活跃用户数量", "sql": "SELECT COUNT(*) FROM users WHERE status = 'active';"},
            {"question": "查询所有产品", "sql": "SELECT * FROM products;"},
            {"question": "查询电子产品类别的产品", "sql": "SELECT * FROM products WHERE category = '电子产品';"},
            {"question": "查询价格大于5000的产品", "sql": "SELECT * FROM products WHERE price > 5000;"},
            {"question": "查询所有订单", "sql": "SELECT * FROM orders;"},
            {"question": "查询已完成订单", "sql": "SELECT * FROM orders WHERE status = 'completed';"},
            {"question": "查询2023年的订单", "sql": "SELECT * FROM orders WHERE order_date LIKE '2023%';"},
            {"question": "查询每个客户的订单数量", "sql": "SELECT customer_id, COUNT(*) as order_count FROM orders GROUP BY customer_id;"},
            {"question": "查询销售额最高的客户", "sql": "SELECT customer_id, SUM(price * quantity) as total FROM orders GROUP BY customer_id ORDER BY total DESC LIMIT 1;"},
            {"question": "查询所有员工", "sql": "SELECT * FROM employees;"},
            {"question": "查询技术部员工", "sql": "SELECT * FROM employees WHERE department = '技术部';"},
            {"question": "查询薪资最高的员工", "sql": "SELECT * FROM employees ORDER BY salary DESC LIMIT 1;"},
            {"question": "统计每个部门的员工数量", "sql": "SELECT department, COUNT(*) as count FROM employees GROUP BY department;"},
            {"question": "查询每个部门的平均薪资", "sql": "SELECT department, AVG(salary) as avg_salary FROM employees GROUP BY department;"},
            {"question": "查询客户及其订单", "sql": "SELECT c.name, o.product_name, o.price FROM customers c JOIN orders o ON c.customer_id = o.customer_id;"},
            {"question": "查询每个客户的总消费", "sql": "SELECT c.name, SUM(o.price * o.quantity) as total_spent FROM customers c JOIN orders o ON c.customer_id = o.customer_id GROUP BY c.customer_id;"},
            {"question": "查询最受欢迎的产品", "sql": "SELECT product_name, SUM(quantity) as total_qty FROM orders GROUP BY product_name ORDER BY total_qty DESC LIMIT 1;"},
        ]
        
        with open(domain_terms_path, 'w', encoding='utf-8') as f:
            for term in domain_terms:
                f.write(json.dumps(term, ensure_ascii=False) + '\n')
        print(f"  ✓ Domain terms created: {domain_terms_path}")
        
        with open(qa_pairs_path, 'w', encoding='utf-8') as f:
            for qa in qa_pairs:
                f.write(json.dumps(qa, ensure_ascii=False) + '\n')
        print(f"  ✓ QA pairs created: {qa_pairs_path}")
        
        self.results["rag_corpus"] = True
        return True
    
    def create_schema_json(self) -> bool:
        """Generate schema JSON from database."""
        print("\n=== Creating Schema JSON ===")
        
        db_path = self.data_dir / "chinook.db"
        schema_path = self.data_dir / "schema.json"
        
        if not db_path.exists():
            print("  ✗ Database not found, skipping schema generation")
            return False
        
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        schema = {"tables": {}}
        
        for (table_name,) in tables:
            cursor.execute(f"PRAGMA table_info({table_name});")
            columns = cursor.fetchall()
            
            cursor.execute(f"PRAGMA foreign_key_list({table_name});")
            foreign_keys = cursor.fetchall()
            
            schema["tables"][table_name] = {
                "columns": [
                    {
                        "name": col[1],
                        "type": col[2],
                        "nullable": not col[3],
                        "primary_key": bool(col[5])
                    }
                    for col in columns
                ],
                "foreign_keys": [
                    {
                        "column": fk[3],
                        "references_table": fk[2],
                        "references_column": fk[4]
                    }
                    for fk in foreign_keys
                ]
            }
        
        conn.close()
        
        with open(schema_path, 'w', encoding='utf-8') as f:
            json.dump(schema, f, ensure_ascii=False, indent=2)
        
        print(f"  ✓ Schema JSON created: {schema_path}")
        self.results["schema"] = True
        return True
    
    def create_initial_logs(self) -> bool:
        """Create initial log files."""
        print("\n=== Creating Initial Logs ===")
        
        log_files = [
            self.logs_dir / "app.log",
            self.logs_dir / "observability" / "traces.log",
            self.logs_dir / "observability" / "events.log",
        ]
        
        for log_file in log_files:
            log_file.parent.mkdir(parents=True, exist_ok=True)
            if not log_file.exists():
                with open(log_file, 'w', encoding='utf-8') as f:
                    f.write(f"# NL2SQL Log File\n# Created at {datetime.now().isoformat()}\n\n")
                print(f"  ✓ Created: {log_file}")
            else:
                print(f"  ✓ Exists: {log_file}")
        
        self.results["logs"] = True
        return True
    
    def create_config_files(self) -> bool:
        """Create configuration files if not exist."""
        print("\n=== Creating Configuration Files ===")
        
        prod_config_path = self.configs_dir / "prod.yaml"
        
        if not prod_config_path.exists():
            prod_config = """# Production Environment Configuration
# M13: Deployment configuration

system:
  name: "nl2sql-langgraph"
  version: "1.0.0"
  environment: "production"
  log_level: "INFO"

llm:
  provider: "deepseek"
  temperature: 0.0
  max_tokens: 2000
  timeout: 60

  deepseek:
    model: "deepseek-chat"
    base_url: "https://api.deepseek.com"

  qwen:
    model: "qwen-plus"
    base_url: "https://dashscope.aliyuncs.com/compatible-mode/v1"

  openai:
    model: "gpt-4"
    base_url: "https://api.openai.com/v1"

database:
  type: "sqlite"
  path: "data/chinook.db"
  read_only: true
  max_rows: 1000
  timeout: 30

rag:
  enabled: true
  vector_store: "faiss"
  top_k: 5

  embedding:
    provider: "local"
    model: "BAAI/bge-small-zh-v1.5"

graph:
  max_iterations: 10
  enable_logging: true
  trace_enabled: true

security:
  enable_sandbox: true
  allowed_operations: ["SELECT"]
  max_execution_time: 10
  max_result_rows: 1000

cache:
  enabled: true
  backend: "redis"
  url: "redis://redis:6379/0"
  ttl: 3600

monitoring:
  enabled: true
  metrics_port: 9090
  health_check_interval: 30
"""
            with open(prod_config_path, 'w', encoding='utf-8') as f:
                f.write(prod_config)
            print(f"  ✓ Created: {prod_config_path}")
        else:
            print(f"  ✓ Exists: {prod_config_path}")
        
        self.results["configs"] = True
        return True
    
    def run_all(self) -> Dict[str, bool]:
        """Run all initialization steps."""
        print("=" * 60)
        print("NL2SQL Data Initialization")
        print("=" * 60)
        
        self.create_directories()
        self.create_database()
        self.create_rag_corpus()
        self.create_schema_json()
        self.create_initial_logs()
        self.create_config_files()
        
        print("\n" + "=" * 60)
        print("Initialization Summary")
        print("=" * 60)
        
        for step, success in self.results.items():
            status = "✓" if success else "✗"
            print(f"  {status} {step}")
        
        all_success = all(self.results.values())
        if all_success:
            print("\n✓ All initialization steps completed successfully!")
        else:
            print("\n✗ Some initialization steps failed!")
        
        return self.results


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Initialize NL2SQL data")
    parser.add_argument("--force", action="store_true", help="Force re-initialization")
    args = parser.parse_args()
    
    initializer = DataInitializer(force=args.force)
    results = initializer.run_all()
    
    if not all(results.values()):
        sys.exit(1)


if __name__ == "__main__":
    main()
