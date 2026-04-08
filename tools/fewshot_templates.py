"""
增强 Few-shot 模板 - M8 多表联结
"""
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional

project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))


class FewShotTemplate:
    """
    增强 Few-shot 模板，提供多表联结示例和指导
    """
    
    # 多表联结示例
    JOIN_EXAMPLES = [
        {
            "question": "查询每个客户的订单总金额",
            "sql": """
SELECT c.customer_id, c.name, SUM(o.total_amount) AS total_order_amount
FROM customers c
INNER JOIN orders o ON c.customer_id = o.customer_id
GROUP BY c.customer_id, c.name
ORDER BY total_order_amount DESC
""",
            "tables": ["customers", "orders"],
            "join_type": "INNER JOIN",
            "complexity": "medium",
            "features": ["JOIN", "GROUP BY", "SUM", "ORDER BY"]
        },
        {
            "question": "查询每个产品的销售数量和总金额",
            "sql": """
SELECT p.product_id, p.product_name, SUM(oi.quantity) AS total_quantity, 
       SUM(oi.quantity * oi.price) AS total_amount
FROM products p
INNER JOIN order_items oi ON p.product_id = oi.product_id
GROUP BY p.product_id, p.product_name
ORDER BY total_amount DESC
""",
            "tables": ["products", "order_items"],
            "join_type": "INNER JOIN",
            "complexity": "medium",
            "features": ["JOIN", "GROUP BY", "SUM", "ORDER BY"]
        },
        {
            "question": "查询每个客户购买的产品列表",
            "sql": """
SELECT c.customer_id, c.name, p.product_name, oi.quantity, oi.price
FROM customers c
INNER JOIN orders o ON c.customer_id = o.customer_id
INNER JOIN order_items oi ON o.order_id = oi.order_id
INNER JOIN products p ON oi.product_id = p.product_id
ORDER BY c.customer_id, o.order_date
""",
            "tables": ["customers", "orders", "order_items", "products"],
            "join_type": "INNER JOIN",
            "complexity": "hard",
            "features": ["MULTIPLE JOIN", "ORDER BY"]
        },
        {
            "question": "查询所有客户及其最近的订单",
            "sql": """
SELECT c.customer_id, c.name, o.order_id, o.order_date, o.total_amount
FROM customers c
LEFT JOIN orders o ON c.customer_id = o.customer_id
WHERE o.order_date = (
    SELECT MAX(order_date)
    FROM orders
    WHERE customer_id = c.customer_id
) OR o.order_id IS NULL
ORDER BY c.customer_id
""",
            "tables": ["customers", "orders"],
            "join_type": "LEFT JOIN",
            "complexity": "hard",
            "features": ["LEFT JOIN", "SUBQUERY", "MAX", "ORDER BY"]
        },
        {
            "question": "查询每个类别的产品数量和平均价格",
            "sql": """
SELECT p.category, COUNT(p.product_id) AS product_count, 
       AVG(p.price) AS average_price
FROM products p
GROUP BY p.category
ORDER BY product_count DESC
""",
            "tables": ["products"],
            "join_type": "NONE",
            "complexity": "easy",
            "features": ["GROUP BY", "COUNT", "AVG", "ORDER BY"]
        },
        {
            "question": "查询销售数量大于100的产品及其类别",
            "sql": """
SELECT p.product_id, p.product_name, p.category, 
       SUM(oi.quantity) AS total_quantity
FROM products p
INNER JOIN order_items oi ON p.product_id = oi.product_id
GROUP BY p.product_id, p.product_name, p.category
HAVING SUM(oi.quantity) > 100
ORDER BY total_quantity DESC
""",
            "tables": ["products", "order_items"],
            "join_type": "INNER JOIN",
            "complexity": "medium",
            "features": ["JOIN", "GROUP BY", "SUM", "HAVING", "ORDER BY"]
        }
    ]
    
    # 表别名规范
    TABLE_ALIASES = {
        "customers": "c",
        "users": "u",
        "orders": "o",
        "products": "p",
        "employees": "e",
        "order_items": "oi",
        "suppliers": "s",
        "categories": "cat"
    }
    
    # 联结类型指导
    JOIN_GUIDELINES = {
        "INNER JOIN": """
使用场景：
- 当需要两个表中都存在匹配记录的行时
- 当只关心两个表的交集数据时
- 当外键关系是强制性的时候

示例：
SELECT * FROM table1 t1
INNER JOIN table2 t2 ON t1.id = t2.table1_id
""",
        "LEFT JOIN": """
使用场景：
- 当需要左表的所有记录，以及右表中匹配的记录时
- 当左表是主表，右表可能没有对应记录时
- 当需要包含没有关联数据的记录时

示例：
SELECT * FROM table1 t1
LEFT JOIN table2 t2 ON t1.id = t2.table1_id
""",
        "RIGHT JOIN": """
使用场景：
- 当需要右表的所有记录，以及左表中匹配的记录时
- 当右表是主表，左表可能没有对应记录时

示例：
SELECT * FROM table1 t1
RIGHT JOIN table2 t2 ON t1.id = t2.table1_id
""",
        "FULL JOIN": """
使用场景：
- 当需要两个表的所有记录，无论是否匹配
- 当需要包含两个表的所有数据时

示例：
SELECT * FROM table1 t1
FULL JOIN table2 t2 ON t1.id = t2.table1_id
"""
    }
    
    # 复杂查询模式
    COMPLEX_PATTERNS = {
        "AGGREGATION_WITH_JOIN": """
模式：使用聚合函数对多表数据进行统计

示例：
SELECT c.category, COUNT(p.product_id) AS product_count,
       AVG(p.price) AS avg_price
FROM categories c
LEFT JOIN products p ON c.category_id = p.category_id
GROUP BY c.category
ORDER BY product_count DESC
""",
        "SUBQUERY_WITH_JOIN": """
模式：使用子查询与 JOIN 结合

示例：
SELECT c.name, o.order_date, o.total_amount
FROM customers c
JOIN (
    SELECT customer_id, MAX(order_date) AS last_order_date
    FROM orders
    GROUP BY customer_id
) AS last_orders ON c.customer_id = last_orders.customer_id
JOIN orders o ON c.customer_id = o.customer_id 
              AND o.order_date = last_orders.last_order_date
""",
        "MULTIPLE_JOIN": """
模式：多个表的连续联结

示例：
SELECT c.name, o.order_date, p.product_name, oi.quantity
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
JOIN order_items oi ON o.order_id = oi.order_id
JOIN products p ON oi.product_id = p.product_id
WHERE o.order_date >= '2023-01-01'
ORDER BY c.name, o.order_date
""",
        "JOIN_WITH_FILTER": """
模式：联结后进行筛选

示例：
SELECT c.name, COUNT(o.order_id) AS order_count
FROM customers c
LEFT JOIN orders o ON c.customer_id = o.customer_id
                  AND o.order_date BETWEEN '2023-01-01' AND '2023-12-31'
GROUP BY c.name
HAVING COUNT(o.order_id) > 5
ORDER BY order_count DESC
"""
    }
    
    @staticmethod
    def get_join_examples() -> List[Dict[str, Any]]:
        """
        获取多表联结示例
        
        Returns:
            多表联结示例列表
        """
        return FewShotTemplate.JOIN_EXAMPLES
    
    @staticmethod
    def get_table_alias(table_name: str) -> str:
        """
        获取表的标准别名
        
        Args:
            table_name: 表名
            
        Returns:
            表别名
        """
        return FewShotTemplate.TABLE_ALIASES.get(table_name, table_name[:2].lower())
    
    @staticmethod
    def get_join_guidelines(join_type: str) -> Optional[str]:
        """
        获取联结类型的使用指导
        
        Args:
            join_type: 联结类型
            
        Returns:
            联结类型指导
        """
        return FewShotTemplate.JOIN_GUIDELINES.get(join_type.upper())
    
    @staticmethod
    def get_complex_patterns() -> Dict[str, str]:
        """
        获取复杂查询模式
        
        Returns:
            复杂查询模式字典
        """
        return FewShotTemplate.COMPLEX_PATTERNS
    
    @staticmethod
    def format_templates_for_prompt() -> str:
        """
        格式化模板为提示词格式
        
        Returns:
            格式化后的模板字符串
        """
        templates = []
        
        # 添加多表联结示例
        templates.append("## 多表联结示例")
        for i, example in enumerate(FewShotTemplate.JOIN_EXAMPLES, 1):
            templates.append(f"\n### 示例 {i}: {example['question']}")
            templates.append(f"```sql")
            templates.append(example['sql'].strip())
            templates.append(f"```")
            templates.append(f"表: {', '.join(example['tables'])}")
            templates.append(f"联结类型: {example['join_type']}")
            templates.append(f"复杂度: {example['complexity']}")
        
        # 添加表别名规范
        templates.append("\n## 表别名规范")
        for table, alias in FewShotTemplate.TABLE_ALIASES.items():
            templates.append(f"- {table}: {alias}")
        
        # 添加联结类型指导
        templates.append("\n## 联结类型指导")
        for join_type, guideline in FewShotTemplate.JOIN_GUIDELINES.items():
            templates.append(f"\n### {join_type}")
            templates.append(guideline.strip())
        
        # 添加复杂查询模式
        templates.append("\n## 复杂查询模式")
        for pattern_name, pattern in FewShotTemplate.COMPLEX_PATTERNS.items():
            templates.append(f"\n### {pattern_name}")
            templates.append(pattern.strip())
        
        return "\n".join(templates)
    
    @staticmethod
    def get_relevant_examples(question: str, tables: List[str]) -> List[Dict[str, Any]]:
        """
        根据问题和表获取相关的示例
        
        Args:
            question: 用户问题
            tables: 涉及的表列表
            
        Returns:
            相关示例列表
        """
        relevant_examples = []
        
        for example in FewShotTemplate.JOIN_EXAMPLES:
            # 检查示例中的表是否与当前表相关
            example_tables = set(example['tables'])
            current_tables = set(tables)
            
            # 计算表的匹配度
            common_tables = example_tables.intersection(current_tables)
            if common_tables:
                # 计算匹配度分数
                match_score = len(common_tables) / len(current_tables)
                
                # 检查问题关键词匹配
                question_lower = question.lower()
                example_question_lower = example['question'].lower()
                
                keyword_match = any(keyword in question_lower for keyword in 
                                  ['查询', '统计', '每个', '总', '金额', '数量', '列表'])
                
                if match_score > 0 or keyword_match:
                    example['match_score'] = match_score
                    relevant_examples.append(example)
        
        # 按匹配度排序
        relevant_examples.sort(key=lambda x: x.get('match_score', 0), reverse=True)
        
        # 返回前3个最相关的示例
        return relevant_examples[:3]


def get_fewshot_templates() -> str:
    """
    获取增强 Few-shot 模板
    
    Returns:
        增强 Few-shot 模板字符串
    """
    return FewShotTemplate.format_templates_for_prompt()


def get_relevant_templates(question: str, tables: List[str]) -> str:
    """
    根据问题和表获取相关的模板
    
    Args:
        question: 用户问题
        tables: 涉及的表列表
        
    Returns:
        相关模板字符串
    """
    relevant_examples = FewShotTemplate.get_relevant_examples(question, tables)
    
    if not relevant_examples:
        return ""
    
    templates = []
    templates.append("## 相关多表查询示例")
    
    for i, example in enumerate(relevant_examples, 1):
        templates.append(f"\n### 示例 {i}: {example['question']}")
        templates.append(f"```sql")
        templates.append(example['sql'].strip())
        templates.append(f"```")
        templates.append(f"表: {', '.join(example['tables'])}")
    
    return "\n".join(templates)


if __name__ == "__main__":
    """测试增强 Few-shot 模板"""
    print("=" * 70)
    print("M8 - 增强 Few-shot 模板测试")
    print("=" * 70)
    
    # 测试获取表别名
    print("\n=== 表别名测试 ===")
    test_tables = ["customers", "orders", "products", "order_items"]
    for table in test_tables:
        print(f"{table}: {FewShotTemplate.get_table_alias(table)}")
    
    # 测试获取联结类型指导
    print("\n=== 联结类型指导测试 ===")
    print(FewShotTemplate.get_join_guidelines("INNER JOIN"))
    
    # 测试获取相关示例
    print("\n=== 相关示例测试 ===")
    test_question = "查询每个客户的订单总金额"
    test_tables = ["customers", "orders"]
    relevant_examples = FewShotTemplate.get_relevant_examples(test_question, test_tables)
    
    print(f"为问题 '{test_question}' 找到 {len(relevant_examples)} 个相关示例:")
    for i, example in enumerate(relevant_examples, 1):
        print(f"\n示例 {i}:")
        print(f"问题: {example['question']}")
        print(f"表: {', '.join(example['tables'])}")
        print(f"匹配度: {example.get('match_score', 0):.2f}")
    
    # 测试格式化模板
    print("\n=== 格式化模板测试 ===")
    templates = get_fewshot_templates()
    print(f"模板长度: {len(templates)} 字符")
    print("\n前500个字符:")
    print(templates[:500] + "...")
    
    print("\n" + "=" * 70)
    print("测试完成!")
    print("=" * 70)
