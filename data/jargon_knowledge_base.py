"""
行业术语映射表与 QA 对应集数据
M6: RAG 增强 - 行业黑话理解
"""

# 行业术语映射表
# 将行业黑话映射到标准的数据库术语和 SQL 模式
INDUSTRY_TERMS = {
    # 电商行业黑话
    "GMV": {
        "standard_term": "商品交易总额",
        "sql_pattern": "SUM(quantity * price)",
        "description": "Gross Merchandise Value - 商品交易总额",
        "related_tables": ["orders"],
        "related_columns": ["quantity", "price"]
    },
    "DAU": {
        "standard_term": "日活跃用户数",
        "sql_pattern": "COUNT(DISTINCT user_id)",
        "description": "Daily Active Users - 日活跃用户数",
        "related_tables": ["users", "user_activity"],
        "related_columns": ["user_id", "activity_date"]
    },
    "MAU": {
        "standard_term": "月活跃用户数",
        "sql_pattern": "COUNT(DISTINCT user_id)",
        "description": "Monthly Active Users - 月活跃用户数",
        "related_tables": ["users", "user_activity"],
        "related_columns": ["user_id", "activity_month"]
    },
    "ARPU": {
        "standard_term": "每用户平均收入",
        "sql_pattern": "SUM(revenue) / COUNT(DISTINCT user_id)",
        "description": "Average Revenue Per User - 每用户平均收入",
        "related_tables": ["orders", "users"],
        "related_columns": ["revenue", "user_id"]
    },
    "转化率": {
        "standard_term": "conversion_rate",
        "sql_pattern": "COUNT(orders) / COUNT(visits)",
        "description": "Conversion Rate - 转化率",
        "related_tables": ["orders", "visits"],
        "related_columns": ["order_id", "visit_id"]
    },
    "复购率": {
        "standard_term": "repurchase_rate",
        "sql_pattern": "COUNT(users_with_multiple_orders) / COUNT(total_users)",
        "description": "Repurchase Rate - 复购率",
        "related_tables": ["orders", "users"],
        "related_columns": ["user_id", "order_date"]
    },
    "客单价": {
        "standard_term": "average_order_value",
        "sql_pattern": "AVG(total_amount)",
        "description": "Average Order Value - 客单价",
        "related_tables": ["orders"],
        "related_columns": ["total_amount"]
    },
    "留存率": {
        "standard_term": "retention_rate",
        "sql_pattern": "COUNT(returning_users) / COUNT(initial_users)",
        "description": "Retention Rate - 留存率",
        "related_tables": ["users", "user_activity"],
        "related_columns": ["user_id", "activity_date"]
    },
    "流失率": {
        "standard_term": "churn_rate",
        "sql_pattern": "1 - retention_rate",
        "description": "Churn Rate - 流失率",
        "related_tables": ["users", "user_activity"],
        "related_columns": ["user_id", "last_activity_date"]
    },
    "LTV": {
        "standard_term": "客户终身价值",
        "sql_pattern": "SUM(total_revenue) / COUNT(DISTINCT user_id)",
        "description": "Lifetime Value - 客户终身价值",
        "related_tables": ["orders", "users"],
        "related_columns": ["revenue", "user_id"]
    },
    "铁粉": {
        "standard_term": "高价值忠诚客户",
        "sql_pattern": "ORDER BY total_spent DESC, COUNT(*) DESC",
        "description": "铁粉 - 消费金额高、购买次数多、活跃度高的忠诚客户",
        "related_tables": ["customers", "orders"],
        "related_columns": ["total_spent", "customer_id", "order_date"]
    },
    "核心用户": {
        "standard_term": "core_users",
        "sql_pattern": "WHERE total_spent > threshold AND status = 'active'",
        "description": "Core Users - 核心用户，消费金额高且活跃的用户",
        "related_tables": ["customers", "users"],
        "related_columns": ["total_spent", "status"]
    },
    
    # 金融行业黑话
    "坏账率": {
        "standard_term": "bad_debt_ratio",
        "sql_pattern": "SUM(bad_debt_amount) / SUM(total_loan_amount)",
        "description": "Bad Debt Ratio - 坏账率",
        "related_tables": ["loans", "payments"],
        "related_columns": ["bad_debt_amount", "total_loan_amount"]
    },
    "逾期率": {
        "standard_term": "overdue_ratio",
        "sql_pattern": "COUNT(overdue_loans) / COUNT(total_loans)",
        "description": "Overdue Ratio - 逾期率",
        "related_tables": ["loans"],
        "related_columns": ["loan_status", "due_date"]
    },
    "杠杆率": {
        "standard_term": "leverage_ratio",
        "sql_pattern": "total_assets / total_equity",
        "description": "Leverage Ratio - 杠杆率",
        "related_tables": ["balance_sheet"],
        "related_columns": ["total_assets", "total_equity"]
    },
    
    # 通用黑话
    "Top N": {
        "standard_term": "top_n_records",
        "sql_pattern": "ORDER BY ... LIMIT N",
        "description": "Top N records - 前 N 条记录",
        "related_tables": [],
        "related_columns": []
    },
    "同比": {
        "standard_term": "year_over_year",
        "sql_pattern": "(current_year_value - last_year_value) / last_year_value",
        "description": "Year-over-Year growth - 同比增长率",
        "related_tables": [],
        "related_columns": []
    },
    "环比": {
        "standard_term": "month_over_month",
        "sql_pattern": "(current_month_value - last_month_value) / last_month_value",
        "description": "Month-over-Month growth - 环比增长率",
        "related_tables": [],
        "related_columns": []
    },
    "YoY": {
        "standard_term": "year_over_year",
        "sql_pattern": "(current_year_value - last_year_value) / last_year_value",
        "description": "Year-over-Year - 同比",
        "related_tables": [],
        "related_columns": []
    },
    "MoM": {
        "standard_term": "month_over_month",
        "sql_pattern": "(current_month_value - last_month_value) / last_month_value",
        "description": "Month-over-Month - 环比",
        "related_tables": [],
        "related_columns": []
    },
}

# QA 对应集 - 历史问题和 SQL 模板
QA_PAIRS = [
    {
        "question": "查询上个月的 GMV",
        "sql": "SELECT SUM(quantity * price) AS gmv FROM orders WHERE order_date >= date('now', 'start of month', '-1 month') AND order_date < date('now', 'start of month')",
        "domain": "ecommerce",
        "key_terms": ["GMV", "上个月"],
        "difficulty": "medium"
    },
    {
        "question": "统计每天的订单数量",
        "sql": "SELECT order_date, COUNT(*) AS order_count FROM orders GROUP BY order_date ORDER BY order_date",
        "domain": "ecommerce",
        "key_terms": ["每天", "统计"],
        "difficulty": "medium"
    },
    {
        "question": "查询消费最高的前 10 个客户",
        "sql": "SELECT c.customer_id, c.name, SUM(o.quantity * o.price) AS total_revenue FROM customers c JOIN orders o ON c.customer_id = o.customer_id GROUP BY c.customer_id ORDER BY total_revenue DESC LIMIT 10",
        "domain": "ecommerce",
        "key_terms": ["Top 10", "消费", "客户"],
        "difficulty": "medium"
    },
    {
        "question": "查询平均订单金额",
        "sql": "SELECT AVG(quantity * price) AS avg_order_value FROM orders",
        "domain": "ecommerce",
        "key_terms": ["平均", "订单金额"],
        "difficulty": "easy"
    },
    {
        "question": "统计每个部门的员工数量",
        "sql": "SELECT department, COUNT(*) as employee_count FROM employees GROUP BY department",
        "domain": "ecommerce",
        "key_terms": ["统计", "部门", "员工数量"],
        "difficulty": "easy"
    },
    {
        "question": "查询销售额最高的前 5 个客户",
        "sql": "SELECT c.customer_id, c.name, SUM(o.quantity * o.price) AS total_sales FROM customers c JOIN orders o ON c.customer_id = o.customer_id GROUP BY c.customer_id ORDER BY total_sales DESC LIMIT 5",
        "domain": "ecommerce",
        "key_terms": ["Top 5", "销售额", "客户"],
        "difficulty": "medium"
    },
    {
        "question": "统计每月的订单总数",
        "sql": "SELECT strftime('%Y-%m', order_date) AS month, COUNT(*) AS order_count FROM orders GROUP BY strftime('%Y-%m', order_date) ORDER BY month",
        "domain": "ecommerce",
        "key_terms": ["每月", "订单", "统计"],
        "difficulty": "medium"
    },
    {
        "question": "查询年龄大于 25 的用户",
        "sql": "SELECT * FROM users WHERE age > 25",
        "domain": "ecommerce",
        "key_terms": ["年龄", "大于"],
        "difficulty": "easy"
    },
    {
        "question": "查询活跃用户数量",
        "sql": "SELECT COUNT(*) AS active_users FROM users WHERE status = 'active'",
        "domain": "ecommerce",
        "key_terms": ["活跃", "用户"],
        "difficulty": "easy"
    },
    {
        "question": "查询每个客户的订单数量",
        "sql": "SELECT customer_id, COUNT(*) as order_count FROM orders GROUP BY customer_id",
        "domain": "ecommerce",
        "key_terms": ["订单数量", "客户"],
        "difficulty": "medium"
    },
    {
        "question": "查询技术部员工的平均薪资",
        "sql": "SELECT AVG(salary) AS avg_salary FROM employees WHERE department = '技术部'",
        "domain": "ecommerce",
        "key_terms": ["平均", "薪资", "技术部"],
        "difficulty": "medium"
    },
    {
        "question": "查询 2023 年的订单",
        "sql": "SELECT * FROM orders WHERE order_date >= '2023-01-01' AND order_date < '2024-01-01'",
        "domain": "ecommerce",
        "key_terms": ["2023年", "订单"],
        "difficulty": "easy"
    },
    {
        "question": "查询已完成的订单数量",
        "sql": "SELECT COUNT(*) AS completed_orders FROM orders WHERE status = 'completed'",
        "domain": "ecommerce",
        "key_terms": ["已完成", "订单"],
        "difficulty": "easy"
    },
    {
        "question": "查询消费总额最高的客户",
        "sql": "SELECT c.customer_id, c.name, c.total_spent FROM customers ORDER BY c.total_spent DESC LIMIT 1",
        "domain": "ecommerce",
        "key_terms": ["消费总额", "客户"],
        "difficulty": "medium"
    },
    {
        "question": "统计每个产品的销量",
        "sql": "SELECT product_name, SUM(quantity) AS total_quantity FROM orders GROUP BY product_name ORDER BY total_quantity DESC",
        "domain": "ecommerce",
        "key_terms": ["销量", "产品"],
        "difficulty": "medium"
    },
    {
        "question": "查询最近 30 天的订单",
        "sql": "SELECT * FROM orders WHERE order_date >= date('now', '-30 days') ORDER BY order_date DESC",
        "domain": "ecommerce",
        "key_terms": ["最近30天", "订单"],
        "difficulty": "easy"
    },
    {
        "question": "查询购买了 iPhone 15 的客户及其消费总额",
        "sql": "SELECT c.customer_id, c.name, c.city, SUM(o.quantity * o.price) AS total_spent FROM customers c JOIN orders o ON c.customer_id = o.customer_id WHERE o.product_name = 'iPhone 15' GROUP BY c.customer_id",
        "domain": "ecommerce",
        "key_terms": ["iPhone 15", "消费总额"],
        "difficulty": "hard"
    },
    {
        "question": "统计每个产品的销量和销售额",
        "sql": "SELECT product_name, SUM(quantity) AS total_quantity, SUM(quantity * price) AS total_sales FROM orders GROUP BY product_name ORDER BY total_sales DESC",
        "domain": "ecommerce",
        "key_terms": ["销量", "销售额"],
        "difficulty": "hard"
    },
    {
        "question": "查询技术部员工的平均薪资",
        "sql": "SELECT AVG(salary) AS avg_salary FROM employees WHERE department = '技术部'",
        "domain": "ecommerce",
        "key_terms": ["平均", "薪资", "技术部"],
        "difficulty": "medium"
    },
    {
        "question": "查询消费超过 10000 的客户",
        "sql": "SELECT customer_id, name, total_spent FROM customers WHERE total_spent > 10000 ORDER BY total_spent DESC",
        "domain": "ecommerce",
        "key_terms": ["消费", "超过"],
        "difficulty": "medium"
    },
    {
        "question": "统计每个城市的客户数量",
        "sql": "SELECT city, COUNT(*) AS customer_count FROM customers GROUP BY city ORDER BY customer_count DESC",
        "domain": "ecommerce",
        "key_terms": ["城市", "客户数量"],
        "difficulty": "medium"
    },
    {
        "question": "查询购买了电子产品的订单",
        "sql": "SELECT * FROM orders o JOIN products p ON o.product_name = p.product_name WHERE p.category = '电子产品' ORDER BY o.order_date DESC",
        "domain": "ecommerce",
        "key_terms": ["电子产品"],
        "difficulty": "medium"
    },
    {
        "question": "查询年龄大于 25 的用户",
        "sql": "SELECT * FROM users WHERE age > 25",
        "domain": "ecommerce",
        "key_terms": ["年龄", "大于"],
        "difficulty": "easy"
    },
    {
        "question": "查询消费超过 10000 的客户",
        "sql": "SELECT customer_id, name, total_spent FROM customers WHERE total_spent > 10000 ORDER BY total_spent DESC",
        "domain": "ecommerce",
        "key_terms": ["消费", "超过"],
        "difficulty": "medium"
    },
    {
        "question": "查询最近 7 天的活跃用户",
        "sql": "SELECT * FROM users WHERE status = 'active' AND created_at >= date('now', '-7 days') ORDER BY created_at DESC",
        "domain": "ecommerce",
        "key_terms": ["活跃", "最近7天"],
        "difficulty": "medium"
    },
    {
        "question": "查询 30 岁以下用户的平均订单金额",
        "sql": "SELECT AVG(o.quantity * o.price) AS avg_order_value FROM orders o JOIN users u ON o.customer_id = u.user_id WHERE u.age <= 30",
        "domain": "ecommerce",
        "key_terms": ["30岁", "平均", "订单金额"],
        "difficulty": "hard"
    },
    {
        "question": "查询购买了电子产品的订单",
        "sql": "SELECT o.* FROM orders o JOIN products p ON o.product_name = p.product_name WHERE p.category = '电子产品' ORDER BY o.order_date DESC",
        "domain": "ecommerce",
        "key_terms": ["电子产品"],
        "difficulty": "medium"
    },
    {
        "question": "查询购买了外设产品的订单",
        "sql": "SELECT o.* FROM orders o JOIN products p ON o.product_name = p.product_name WHERE p.category = '外设' ORDER BY o.order_date DESC",
        "domain": "ecommerce",
        "key_terms": ["外设"],
        "difficulty": "medium"
    },
    {
        "question": "查询购买了配件产品的订单",
        "sql": "SELECT o.* FROM orders o JOIN products p ON o.product_name = p.product_name WHERE p.category = '配件' ORDER BY o.order_date DESC",
        "domain": "ecommerce",
        "key_terms": ["配件"],
        "difficulty": "medium"
    },
    {
        "question": "查询 2023 年 1 月的订单",
        "sql": "SELECT * FROM orders WHERE order_date >= '2023-01-01' AND order_date < '2023-02-01' ORDER BY order_date",
        "domain": "ecommerce",
        "key_terms": ["2023年", "1月"],
        "difficulty": "medium"
    },
    {
        "question": "查询 2023 年上半年的 GMV",
        "sql": "SELECT SUM(quantity * price) AS gmv FROM orders WHERE order_date >= '2023-01-01' AND order_date < '2023-07-01'",
        "domain": "ecommerce",
        "key_terms": ["GMV", "2023年", "上半年"],
        "difficulty": "hard"
    },
    {
        "question": "查询购买了超过 2 个产品的客户",
        "sql": "SELECT customer_id, name, COUNT(*) AS product_count FROM orders GROUP BY customer_id HAVING COUNT(*) > 2",
        "domain": "ecommerce",
        "key_terms": ["超过", "产品"],
        "difficulty": "hard"
    },
    {
        "question": "查询技术部和市场部的员工数量对比",
        "sql": "SELECT department, COUNT(*) AS employee_count FROM employees WHERE department IN ('技术部', '市场部') GROUP BY department",
        "domain": "ecommerce",
        "key_terms": ["技术部", "市场部"],
        "difficulty": "medium"
    },
    {
        "question": "查询 2023 年 Q4 的 GMV",
        "sql": "SELECT SUM(quantity * price) AS gmv FROM orders WHERE order_date >= '2023-10-01' AND order_date < '2024-01-01'",
        "domain": "ecommerce",
        "key_terms": ["GMV", "2023年", "Q4"],
        "difficulty": "hard"
    },
    {
        "question": "查询消费额最高的前 3 个客户",
        "sql": "SELECT c.customer_id, c.name, c.total_spent FROM customers ORDER BY c.total_spent DESC LIMIT 3",
        "domain": "ecommerce",
        "key_terms": ["Top 3", "消费额"],
        "difficulty": "medium"
    },
    {
        "question": "查询 2023 年下半年的 GMV",
        "sql": "SELECT SUM(quantity * price) AS gmv FROM orders WHERE order_date >= '2023-07-01' AND order_date < '2024-01-01'",
        "domain": "ecommerce",
        "key_terms": ["GMV", "2023年", "下半年"],
        "difficulty": "hard"
    },
    {
        "question": "查询 2023 年全年的 GMV",
        "sql": "SELECT SUM(quantity * price) AS gmv FROM orders WHERE order_date >= '2023-01-01' AND order_date < '2024-01-01'",
        "domain": "ecommerce",
        "key_terms": ["GMV", "2023年"],
        "difficulty": "hard"
    },
    {
        "question": "查询销售额最高的10个铁粉",
        "sql": "SELECT c.customer_id, c.name, c.total_spent, COUNT(o.order_id) AS order_count FROM customers c JOIN orders o ON c.customer_id = o.customer_id GROUP BY c.customer_id ORDER BY c.total_spent DESC, COUNT(o.order_id) DESC LIMIT 10",
        "domain": "ecommerce",
        "key_terms": ["铁粉", "销售额", "Top 10"],
        "difficulty": "hard"
    },
    {
        "question": "查询铁粉的消费总额和订单数量",
        "sql": "SELECT c.customer_id, c.name, c.total_spent, COUNT(o.order_id) AS order_count, SUM(o.quantity * o.price) AS actual_sales FROM customers c JOIN orders o ON c.customer_id = o.customer_id WHERE c.total_spent > 10000 GROUP BY c.customer_id ORDER BY c.total_spent DESC",
        "domain": "ecommerce",
        "key_terms": ["铁粉", "消费总额", "订单数量"],
        "difficulty": "hard"
    },
    {
        "question": "查询核心用户列表",
        "sql": "SELECT customer_id, name, total_spent, status FROM customers WHERE total_spent > 15000 AND status = 'active' ORDER BY total_spent DESC",
        "domain": "ecommerce",
        "key_terms": ["核心用户", "活跃"],
        "difficulty": "medium"
    },
    {
        "question": "统计铁粉的复购率",
        "sql": "SELECT COUNT(DISTINCT c.customer_id) AS total_fans, COUNT(CASE WHEN order_count > 1 THEN 1 END) AS repurchase_fans, ROUND(CAST(COUNT(CASE WHEN order_count > 1 THEN 1 END) AS FLOAT) / COUNT(DISTINCT c.customer_id) * 100, 2) AS repurchase_rate FROM (SELECT c.customer_id, COUNT(o.order_id) AS order_count FROM customers c JOIN orders o ON c.customer_id = o.customer_id WHERE c.total_spent > 10000 GROUP BY c.customer_id) AS fans_data",
        "domain": "ecommerce",
        "key_terms": ["铁粉", "复购率"],
        "difficulty": "hard"
    },
]

# 黑话测试数据集（用于验收测试）
JARGON_TEST_DATASET = [
    {
        "question": "查询上个月的 GMV",
        "expected_sql_pattern": "SUM(quantity * price)",
        "key_terms": ["GMV"],
        "difficulty": "medium"
    },
    {
        "question": "统计每天的订单数量",
        "expected_sql_pattern": "COUNT(*)",
        "key_terms": ["每天", "统计"],
        "difficulty": "medium"
    },
    {
        "question": "查询消费最高的前 10 个客户",
        "expected_sql_pattern": "ORDER BY ... LIMIT 10",
        "key_terms": ["Top 10"],
        "difficulty": "medium"
    },
    {
        "question": "查询平均订单金额",
        "expected_sql_pattern": "AVG(quantity * price)",
        "key_terms": ["平均", "订单金额"],
        "difficulty": "easy"
    },
    {
        "question": "统计每个部门的员工数量",
        "expected_sql_pattern": "COUNT(*)",
        "key_terms": ["统计", "部门"],
        "difficulty": "easy"
    },
    {
        "question": "查询销售额最高的前 5 个客户",
        "expected_sql_pattern": "ORDER BY ... LIMIT 5",
        "key_terms": ["Top 5", "销售额"],
        "difficulty": "medium"
    },
    {
        "question": "统计每月的订单总数",
        "expected_sql_pattern": "COUNT(*)",
        "key_terms": ["每月", "订单"],
        "difficulty": "medium"
    },
    {
        "question": "查询年龄大于 25 的用户",
        "expected_sql_pattern": "age > 25",
        "key_terms": ["年龄", "大于"],
        "difficulty": "easy"
    },
    {
        "question": "查询活跃用户数量",
        "expected_sql_pattern": "COUNT(*)",
        "key_terms": ["活跃", "用户"],
        "difficulty": "easy"
    },
    {
        "question": "查询每个客户的订单数量",
        "expected_sql_pattern": "COUNT(*)",
        "key_terms": ["订单数量", "客户"],
        "difficulty": "medium"
    },
    {
        "question": "查询购买了 iPhone 15 的客户及其消费总额",
        "expected_sql_pattern": "JOIN",
        "key_terms": ["iPhone 15", "消费总额"],
        "difficulty": "hard"
    },
    {
        "question": "统计每个产品的销量和销售额",
        "expected_sql_pattern": "SUM",
        "key_terms": ["销量", "销售额"],
        "difficulty": "hard"
    },
    {
        "question": "查询技术部员工的平均薪资",
        "expected_sql_pattern": "AVG",
        "key_terms": ["平均", "薪资", "技术部"],
        "difficulty": "medium"
    },
    {
        "question": "查询消费超过 10000 的客户",
        "expected_sql_pattern": "total_spent > 10000",
        "key_terms": ["消费", "超过"],
        "difficulty": "medium"
    },
    {
        "question": "统计每个城市的客户数量",
        "expected_sql_pattern": "COUNT",
        "key_terms": ["城市", "客户数量"],
        "difficulty": "medium"
    },
    {
        "question": "查询购买了电子产品的订单",
        "expected_sql_pattern": "category = '电子产品'",
        "key_terms": ["电子产品"],
        "difficulty": "medium"
    },
    {
        "question": "查询 2023 年 1 月的订单",
        "expected_sql_pattern": "order_date >= '2023-01-01'",
        "key_terms": ["2023年", "1月"],
        "difficulty": "medium"
    },
    {
        "question": "查询本季度客单价",
        "expected_sql_pattern": "AVG(quantity * price)",
        "key_terms": ["客单价", "季度"],
        "difficulty": "medium"
    },
    {
        "question": "统计北京地区的客户消费总额",
        "expected_sql_pattern": "SUM",
        "key_terms": ["北京", "消费总额"],
        "difficulty": "medium"
    },
    {
        "question": "查询购买了 MacBook Pro 的客户数量",
        "expected_sql_pattern": "product_name = 'MacBook Pro'",
        "key_terms": ["MacBook Pro"],
        "difficulty": "medium"
    },
    {
        "question": "查询 30 岁以下用户的平均订单金额",
        "expected_sql_pattern": "AVG",
        "key_terms": ["30岁", "平均", "订单金额"],
        "difficulty": "medium"
    },
    {
        "question": "查询 2023 年上半年的 GMV",
        "expected_sql_pattern": "SUM(quantity * price)",
        "key_terms": ["GMV", "2023年", "上半年"],
        "difficulty": "hard"
    },
    {
        "question": "查询购买了超过 2 个产品的客户",
        "expected_sql_pattern": "HAVING COUNT(*) > 2",
        "key_terms": ["超过", "产品"],
        "difficulty": "hard"
    },
    {
        "question": "查询技术部和市场部的员工数量对比",
        "expected_sql_pattern": "GROUP BY",
        "key_terms": ["技术部", "市场部"],
        "difficulty": "medium"
    },
    {
        "question": "查询最近 7 天的活跃用户",
        "expected_sql_pattern": "status = 'active'",
        "key_terms": ["活跃", "最近7天"],
        "difficulty": "medium"
    },
    {
        "question": "查询购买了外设产品的订单数量",
        "expected_sql_pattern": "category = '外设'",
        "key_terms": ["外设"],
        "difficulty": "medium"
    },
    {
        "question": "查询 2023 年 Q4 的 GMV",
        "expected_sql_pattern": "SUM(quantity * price)",
        "key_terms": ["GMV", "2023年", "Q4"],
        "difficulty": "hard"
    },
    {
        "question": "查询消费额最高的前 3 个客户",
        "expected_sql_pattern": "ORDER BY ... LIMIT 3",
        "key_terms": ["Top 3", "消费额"],
        "difficulty": "medium"
    },
    {
        "question": "查询销售额最高的10个铁粉",
        "expected_sql_pattern": "ORDER BY total_spent DESC",
        "key_terms": ["铁粉", "销售额", "Top 10"],
        "difficulty": "hard"
    },
    {
        "question": "查询铁粉的消费总额和订单数量",
        "expected_sql_pattern": "COUNT(o.order_id)",
        "key_terms": ["铁粉", "消费总额", "订单数量"],
        "difficulty": "hard"
    },
    {
        "question": "查询核心用户列表",
        "expected_sql_pattern": "total_spent >",
        "key_terms": ["核心用户", "活跃"],
        "difficulty": "medium"
    },
    {
        "question": "统计铁粉的复购率",
        "expected_sql_pattern": "COUNT(CASE WHEN",
        "key_terms": ["铁粉", "复购率"],
        "difficulty": "hard"
    },
]
