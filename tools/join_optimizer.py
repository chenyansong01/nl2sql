"""
智能 JOIN 优化模块 - M8 多表联结
"""
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional, Set
import re

project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))


class JoinOptimizer:
    """
    智能 JOIN 优化器，实现多表需求检测和优化
    """
    
    # 多表查询关键词
    MULTI_TABLE_KEYWORDS = [
        '每个', '各', '所有', '全部', '清单', '列表', '汇总', '统计',
        '订单', '产品', '客户', '用户', '员工', '供应商', '类别',
        '销售', '购买', '消费', '金额', '数量', '价格', '日期'
    ]
    
    # 业务实体关键词
    ENTITY_KEYWORDS = {
        'customer': ['客户', '顾客', '用户', '买家', '消费者'],
        'order': ['订单', '交易', '购买', '销售', '订单号'],
        'product': ['产品', '商品', '货物', '物品', '商品名'],
        'employee': ['员工', '职员', '工作人员', '销售代表'],
        'category': ['类别', '分类', '类型', '种类', '部门']
    }
    
    # 表与实体的映射
    ENTITY_TABLE_MAP = {
        'customer': ['customers', 'users'],
        'order': ['orders', 'transactions'],
        'product': ['products', 'items'],
        'employee': ['employees', 'staff'],
        'category': ['categories', 'departments']
    }
    
    @staticmethod
    def detect_multi_table_need(question: str) -> bool:
        """
        检测是否需要多表联接
        
        Args:
            question: 用户问题
            
        Returns:
            是否需要多表联接
        """
        question_lower = question.lower()
        
        # 明确的单表查询模式
        single_table_patterns = [
            r'^查询.*列表$',
            r'^查询.*详情$',
            r'^查询.*信息$',
            r'^查询.*数据$',
            r'^查询.*记录$',
            r'^查询.*所有.*$',
            r'^查询.*全部.*$'
        ]
        
        # 首先检查是否是明确的单表查询
        if any(re.search(pattern, question_lower) for pattern in single_table_patterns):
            # 检查是否包含多表关键词（表示关系的词，不包含表名）
            multi_table_keywords = ['每个', '各', '统计', '汇总', '销售']
            if not any(keyword in question_lower for keyword in multi_table_keywords):
                return False
        
        # 检查具体的多表查询模式
        multi_table_patterns = [
            r'每个.*[订单|产品|客户]',
            r'[订单|产品|客户].*每个',
            r'[订单|产品|客户].*[订单|产品|客户]',
            r'销售.*产品',
            r'客户.*订单',
            r'产品.*订单',
            r'员工.*订单'
        ]
        
        pattern_match = any(re.search(pattern, question_lower) for pattern in multi_table_patterns)
        
        # 检查实体组合
        entities = JoinOptimizer.extract_entities(question)
        entity_count = len(entities)
        
        # 检查具体的多表关键词组合
        multi_table_keyword_pairs = [
            ('客户', '订单'),
            ('订单', '产品'),
            ('客户', '产品'),
            ('员工', '订单'),
            ('产品', '类别')
        ]
        
        keyword_pair_match = any(
            (pair[0] in question_lower and pair[1] in question_lower)
            for pair in multi_table_keyword_pairs
        )
        
        # 综合判断
        if pattern_match or entity_count >= 2 or keyword_pair_match:
            return True
        
        return False
    
    @staticmethod
    def extract_entities(question: str) -> Set[str]:
        """
        从问题中提取相关的业务实体
        
        Args:
            question: 用户问题
            
        Returns:
            提取的实体集合
        """
        entities = set()
        question_lower = question.lower()
        
        for entity, keywords in JoinOptimizer.ENTITY_KEYWORDS.items():
            for keyword in keywords:
                if keyword in question_lower:
                    entities.add(entity)
                    break
        
        return entities
    
    @staticmethod
    def suggest_tables(question: str, available_tables: List[str]) -> List[str]:
        """
        基于问题和可用表推荐相关表
        
        Args:
            question: 用户问题
            available_tables: 可用的表列表
            
        Returns:
            推荐的表列表
        """
        # 提取实体
        entities = JoinOptimizer.extract_entities(question)
        
        # 基于实体推荐表
        suggested_tables = []
        for entity in entities:
            for table in JoinOptimizer.ENTITY_TABLE_MAP.get(entity, []):
                if table in available_tables and table not in suggested_tables:
                    suggested_tables.append(table)
        
        # 如果没有推荐表，返回所有表
        if not suggested_tables:
            suggested_tables = available_tables
        
        return suggested_tables
    
    @staticmethod
    def build_join_plan(
        question: str,
        tables: List[str],
        relations: List[Dict[str, Any]],
        join_path_info: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        生成详细的 JOIN 执行计划
        
        Args:
            question: 用户问题
            tables: 涉及的表列表
            relations: 表间关系列表
            join_path_info: JOIN 路径信息
            
        Returns:
            JOIN 执行计划
        """
        # 分析问题需求
        analysis = JoinOptimizer._analyze_question(question)
        
        # 构建执行计划
        join_plan = {
            'question': question,
            'tables': tables,
            'main_table': join_path_info.get('main_table'),
            'join_order': join_path_info.get('optimized_order', []),
            'join_statements': join_path_info.get('join_statements', []),
            'table_aliases': join_path_info.get('table_aliases', {}),
            'analysis': analysis,
            'estimated_complexity': JoinOptimizer._estimate_complexity(tables, relations),
            'recommendations': JoinOptimizer._generate_recommendations(analysis, tables, relations)
        }
        
        return join_plan
    
    @staticmethod
    def _analyze_question(question: str) -> Dict[str, Any]:
        """
        分析问题需求
        
        Args:
            question: 用户问题
            
        Returns:
            问题分析结果
        """
        question_lower = question.lower()
        
        # 检测聚合需求
        aggregation_keywords = ['总数', '总和', '平均', '最大', '最小', '统计', '汇总']
        has_aggregation = any(keyword in question_lower for keyword in aggregation_keywords)
        
        # 检测排序需求
        order_keywords = ['排序', '顺序', '降序', '升序', '最高', '最低']
        has_order = any(keyword in question_lower for keyword in order_keywords)
        
        # 检测分组需求
        group_keywords = ['每个', '各', '按', '分组']
        has_group = any(keyword in question_lower for keyword in group_keywords)
        
        # 检测筛选需求
        filter_keywords = ['大于', '小于', '等于', '不等于', '在', '不在', '包含', '不包含']
        has_filter = any(keyword in question_lower for keyword in filter_keywords)
        
        return {
            'has_aggregation': has_aggregation,
            'has_order': has_order,
            'has_group': has_group,
            'has_filter': has_filter,
            'entities': JoinOptimizer.extract_entities(question)
        }
    
    @staticmethod
    def _estimate_complexity(tables: List[str], relations: List[Dict[str, Any]]) -> str:
        """
        估计查询复杂度
        
        Args:
            tables: 涉及的表列表
            relations: 表间关系列表
            
        Returns:
            复杂度级别: 'easy', 'medium', 'hard'
        """
        table_count = len(tables)
        relation_count = len(relations)
        
        if table_count <= 1:
            return 'easy'
        elif table_count == 2:
            return 'medium'
        else:
            return 'hard'
    
    @staticmethod
    def _generate_recommendations(
        analysis: Dict[str, Any],
        tables: List[str],
        relations: List[Dict[str, Any]]
    ) -> List[str]:
        """
        生成优化建议
        
        Args:
            analysis: 问题分析结果
            tables: 涉及的表列表
            relations: 表间关系列表
            
        Returns:
            优化建议列表
        """
        recommendations = []
        
        if analysis['has_aggregation'] and analysis['has_group']:
            recommendations.append("使用 GROUP BY 和聚合函数进行统计")
        
        if analysis['has_order']:
            recommendations.append("使用 ORDER BY 对结果进行排序")
        
        if analysis['has_filter']:
            recommendations.append("使用 WHERE 子句进行筛选")
        
        if len(tables) > 2:
            recommendations.append("考虑使用表别名简化查询")
            recommendations.append("优化表的联结顺序以提高性能")
        
        if len(relations) > len(tables):
            recommendations.append("检查是否所有关系都需要使用")
        
        return recommendations
    
    @staticmethod
    def optimize_sql(sql: str, join_plan: Dict[str, Any]) -> str:
        """
        优化 SQL 查询
        
        Args:
            sql: 原始 SQL
            join_plan: JOIN 执行计划
            
        Returns:
            优化后的 SQL
        """
        # 这里可以添加 SQL 优化逻辑
        # 例如：添加表别名、优化 JOIN 顺序、添加索引提示等
        
        # 简单示例：添加表别名
        optimized_sql = sql
        table_aliases = join_plan.get('table_aliases', {})
        
        for table, alias in table_aliases.items():
            # 替换 FROM 子句中的表名
            optimized_sql = re.sub(
                r'\bFROM\s+' + re.escape(table) + r'\b',
                f'FROM {table} AS {alias}',
                optimized_sql
            )
            # 替换 JOIN 子句中的表名
            optimized_sql = re.sub(
                r'\bJOIN\s+' + re.escape(table) + r'\b',
                f'JOIN {table} AS {alias}',
                optimized_sql
            )
        
        return optimized_sql

def detect_multi_table_need(question: str) -> bool:
    """
    检测是否需要多表联接
    
    Args:
        question: 用户问题
        
    Returns:
        是否需要多表联接
    """
    return JoinOptimizer.detect_multi_table_need(question)

def suggest_tables(question: str, available_tables: List[str]) -> List[str]:
    """
    基于问题和可用表推荐相关表
    
    Args:
        question: 用户问题
        available_tables: 可用的表列表
        
    Returns:
        推荐的表列表
    """
    return JoinOptimizer.suggest_tables(question, available_tables)

def build_join_plan(
    question: str,
    tables: List[str],
    relations: List[Dict[str, Any]],
    join_path_info: Dict[str, Any]
) -> Dict[str, Any]:
    """
    生成详细的 JOIN 执行计划
    
    Args:
        question: 用户问题
        tables: 涉及的表列表
        relations: 表间关系列表
        join_path_info: JOIN 路径信息
        
    Returns:
        JOIN 执行计划
    """
    return JoinOptimizer.build_join_plan(question, tables, relations, join_path_info)

def optimize_sql(sql: str, join_plan: Dict[str, Any]) -> str:
    """
    优化 SQL 查询
    
    Args:
        sql: 原始 SQL
        join_plan: JOIN 执行计划
        
    Returns:
        优化后的 SQL
    """
    return JoinOptimizer.optimize_sql(sql, join_plan)


if __name__ == "__main__":
    """
    测试智能 JOIN 优化模块
    """
    print("=" * 70)
    print("M8 - 智能 JOIN 优化模块测试")
    print("=" * 70)
    
    # 测试多表需求检测
    print("\n=== 多表需求检测测试 ===")
    test_questions = [
        "查询每个客户的订单总金额",
        "查询产品列表",
        "查询订单详情",
        "查询客户信息",
        "查询每个产品的销售数量"
    ]
    
    for question in test_questions:
        result = JoinOptimizer.detect_multi_table_need(question)
        print(f"'{question}': {'需要多表' if result else '单表即可'}")
    
    # 测试实体提取
    print("\n=== 实体提取测试 ===")
    test_question = "查询每个客户的订单总金额"
    entities = JoinOptimizer.extract_entities(test_question)
    print(f"问题: '{test_question}'")
    print(f"提取的实体: {entities}")
    
    # 测试表建议
    print("\n=== 表建议测试 ===")
    available_tables = ["customers", "orders", "products", "order_items", "employees"]
    suggested_tables = JoinOptimizer.suggest_tables(test_question, available_tables)
    print(f"推荐的表: {suggested_tables}")
    
    # 测试 JOIN 计划构建
    print("\n=== JOIN 计划构建测试 ===")
    test_relations = [
        {
            'source_table': 'orders',
            'source_column': 'customer_id',
            'target_table': 'customers',
            'target_column': 'customer_id',
            'relation_type': 'one_to_many'
        }
    ]
    
    test_join_path_info = {
        'main_table': 'customers',
        'optimized_order': ['customers', 'orders'],
        'join_statements': [
            'customers AS c',
            'INNER JOIN orders AS o ON c.customer_id = o.customer_id'
        ],
        'table_aliases': {
            'customers': 'c',
            'orders': 'o'
        }
    }
    
    join_plan = JoinOptimizer.build_join_plan(
        test_question,
        ['customers', 'orders'],
        test_relations,
        test_join_path_info
    )
    
    print(f"主表: {join_plan['main_table']}")
    print(f"JOIN 顺序: {join_plan['join_order']}")
    print(f"复杂度: {join_plan['estimated_complexity']}")
    print(f"建议: {join_plan['recommendations']}")
    
    # 测试 SQL 优化
    print("\n=== SQL 优化测试 ===")
    test_sql = """
    SELECT customers.customer_id, customers.name, SUM(orders.total_amount) AS total_order_amount
    FROM customers
    INNER JOIN orders ON customers.customer_id = orders.customer_id
    GROUP BY customers.customer_id, customers.name
    ORDER BY total_order_amount DESC
    """
    
    optimized_sql = JoinOptimizer.optimize_sql(test_sql, join_plan)
    print("优化前:")
    print(test_sql)
    print("优化后:")
    print(optimized_sql)
    
    print("\n" + "=" * 70)
    print("测试完成!")
    print("=" * 70)
