"""
Chinook sample database initialization script.
Creates a SQLite database with sample tables for NL2SQL testing.
"""
import sqlite3
import os
from pathlib import Path


def create_chinook_db(db_path: str):
    """Create Chinook sample database with test data."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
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
    print(f"Chinook database created at: {db_path}")


if __name__ == "__main__":
    project_root = Path(__file__).parent.parent
    db_path = str(project_root / "data" / "chinook.db")
    create_chinook_db(db_path)
