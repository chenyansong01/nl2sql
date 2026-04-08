"""
JOIN 路径生成节点 - M8 多表联结
"""
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional, Set, Tuple
from collections import deque, defaultdict

project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

try:
    from graphs.state import NL2SQLState
except ImportError:
    from state import NL2SQLState


class JoinPathGenerator:
    """
    JOIN 路径生成器，生成表间的连接路径
    """
    
    @staticmethod
    def find_shortest_path(graph: Dict[str, List[str]], start: str, end: str) -> Optional[List[str]]:
        """
        使用 BFS 算法找到表间最短连接路径
        
        Args:
            graph: 邻接表表示的关系图谱
            start: 起始表
            end: 目标表
            
        Returns:
            最短路径列表，如 [table1, table2, table3]
        """
        if start == end:
            return [start]
        
        visited = set()
        queue = deque([(start, [start])])
        
        while queue:
            current, path = queue.popleft()
            
            if current in visited:
                continue
            
            visited.add(current)
            
            for neighbor in graph.get(current, []):
                if neighbor == end:
                    return path + [neighbor]
                if neighbor not in visited:
                    queue.append((neighbor, path + [neighbor]))
        
        return None
    
    @staticmethod
    def identify_main_table(question: str, tables: Dict[str, Dict[str, Any]]) -> str:
        """
        基于问题内容智能确定查询的主表
        
        Args:
            question: 用户问题
            tables: 表结构字典
            
        Returns:
            主表名称
        """
        # 主表优先级映射
        table_priority = {
            'customers': 10,
            'users': 9,
            'orders': 8,
            'products': 7,
            'employees': 6,
            'order_items': 5
        }
        
        # 关键词映射
        keyword_map = {
            'customer': 'customers',
            'user': 'users',
            'order': 'orders',
            'product': 'products',
            'employee': 'employees',
            'item': 'order_items'
        }
        
        # 基于问题中的关键词识别主表
        for keyword, table_name in keyword_map.items():
            if keyword in question.lower() and table_name in tables:
                return table_name
        
        # 如果没有识别到，返回优先级最高的表
        available_tables = list(tables.keys())
        if not available_tables:
            return None
        
        # 按优先级排序
        available_tables.sort(key=lambda t: table_priority.get(t, 0), reverse=True)
        return available_tables[0]
    
    @staticmethod
    def optimize_join_order(tables: List[str], relations: List[Dict[str, Any]]) -> List[str]:
        """
        按照逻辑关系优化表的联结顺序
        
        Args:
            tables: 需要联结的表列表
            relations: 表间关系列表
            
        Returns:
            优化后的表联结顺序
        """
        if len(tables) <= 1:
            return tables
        
        # 构建关系映射
        relation_map = defaultdict(list)
        for rel in relations:
            relation_map[rel['source_table']].append(rel['target_table'])
            relation_map[rel['target_table']].append(rel['source_table'])
        
        # 计算每个表的度数（连接的表数量）
        degree = {table: len(relation_map.get(table, [])) for table in tables}
        
        # 优先选择度数高的表作为起点
        ordered_tables = []
        remaining = set(tables)
        
        # 选择第一个表（度数最高）
        if remaining:
            first_table = max(remaining, key=lambda t: degree.get(t, 0))
            ordered_tables.append(first_table)
            remaining.remove(first_table)
        
        # 依次选择与已选表有直接关系的表
        while remaining:
            best_table = None
            max_score = -1
            
            for table in remaining:
                # 计算与已选表的连接数
                score = sum(1 for t in ordered_tables if table in relation_map.get(t, []))
                if score > max_score:
                    max_score = score
                    best_table = table
            
            if best_table:
                ordered_tables.append(best_table)
                remaining.remove(best_table)
            else:
                # 如果没有直接连接，随便选一个
                ordered_tables.extend(remaining)
                break
        
        return ordered_tables
    
    @staticmethod
    def validate_path(path: List[str], relations: List[Dict[str, Any]]) -> bool:
        """
        验证路径是否有效
        
        Args:
            path: 表路径列表
            relations: 表间关系列表
            
        Returns:
            是否有效
        """
        if len(path) <= 1:
            return True
        
        # 构建关系集合
        relation_set = set()
        for rel in relations:
            relation_set.add((rel['source_table'], rel['target_table']))
            relation_set.add((rel['target_table'], rel['source_table']))
        
        # 检查路径中的每一步是否有关系
        for i in range(len(path) - 1):
            if (path[i], path[i+1]) not in relation_set:
                return False
        
        return True
    
    @staticmethod
    def generate_join_paths(
        needed_tables: List[str],
        relations: List[Dict[str, Any]],
        relation_graph: Dict[str, List[str]],
        main_table: str
    ) -> Dict[str, Any]:
        """
        生成完整的 JOIN 路径
        
        Args:
            needed_tables: 需要的表列表
            relations: 表间关系列表
            relation_graph: 关系图谱
            main_table: 主表
            
        Returns:
            JOIN 路径信息
        """
        # 优化表顺序
        optimized_order = JoinPathGenerator.optimize_join_order(needed_tables, relations)
        
        # 生成连接路径
        join_paths = []
        used_tables = set()
        
        if main_table and main_table in optimized_order:
            # 从主表开始
            current_table = main_table
            used_tables.add(current_table)
            
            # 为每个表生成连接路径
            for table in optimized_order:
                if table == current_table:
                    continue
                
                # 找到最短路径
                path = JoinPathGenerator.find_shortest_path(relation_graph, current_table, table)
                if path:
                    join_paths.append({
                        'path': path,
                        'length': len(path) - 1,
                        'tables': path
                    })
                    used_tables.update(path)
                    current_table = table
        
        # 生成 JOIN 语句模板
        join_statements = []
        table_aliases = {}
        
        # 为每个表生成别名
        for i, table in enumerate(optimized_order):
            alias = f't{i+1}'
            table_aliases[table] = alias
        
        # 生成 JOIN 语句
        if optimized_order:
            # 主表
            join_statements.append(f"{optimized_order[0]} AS {table_aliases[optimized_order[0]]}")
            
            # 其他表
            for i in range(1, len(optimized_order)):
                current_table = optimized_order[i]
                previous_table = optimized_order[i-1]
                
                # 找到连接关系
                join_condition = JoinPathGenerator._find_join_condition(
                    previous_table, current_table, relations
                )
                
                if join_condition:
                    join_statements.append(
                        f"INNER JOIN {current_table} AS {table_aliases[current_table]} "
                        f"ON {table_aliases[previous_table]}.{join_condition['source_column']} = "
                        f"{table_aliases[current_table]}.{join_condition['target_column']}"
                    )
        
        return {
            'main_table': main_table,
            'optimized_order': optimized_order,
            'join_paths': join_paths,
            'join_statements': join_statements,
            'table_aliases': table_aliases,
            'all_tables_connected': len(used_tables) == len(needed_tables)
        }
    
    @staticmethod
    def _find_join_condition(
        table1: str, table2: str, relations: List[Dict[str, Any]]
    ) -> Optional[Dict[str, str]]:
        """
        找到两个表之间的连接条件
        
        Args:
            table1: 第一个表
            table2: 第二个表
            relations: 表间关系列表
            
        Returns:
            连接条件
        """
        for rel in relations:
            if (rel['source_table'] == table1 and rel['target_table'] == table2):
                return {
                    'source_column': rel['source_column'],
                    'target_column': rel['target_column']
                }
            if (rel['source_table'] == table2 and rel['target_table'] == table1):
                return {
                    'source_column': rel['target_column'],
                    'target_column': rel['source_column']
                }
        return None

def generate_join_path_node(state: NL2SQLState) -> NL2SQLState:
    """
    JOIN 路径生成节点 - 生成表间的连接路径
    
    M8: 使用 BFS 算法找到表间最短连接路径，基于问题内容智能确定查询的主表，
    按照逻辑关系优化表的联结顺序，确保所有需要的表都能被连接。
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态，包含 JOIN 路径信息
    """
    print(f"\n=== Generate Join Path Node ===")
    
    question = state.get("question", "")
    table_analysis = state.get("table_analysis", {})
    relations = state.get("relations", [])
    relation_graph = state.get("relation_graph", {})
    
    if not table_analysis:
        print("No table analysis available, skipping join path generation")
        return {
            **state,
            "join_path": None,
            "table_aliases": None
        }
    
    tables = table_analysis.get("tables", {})
    needed_tables = table_analysis.get("needed_tables", [])
    
    if len(needed_tables) <= 1:
        print(f"Only {len(needed_tables)} table needed, skipping join path generation")
        return {
            **state,
            "join_path": None,
            "table_aliases": None
        }
    
    print(f"Generating join path for tables: {needed_tables}")
    
    # 1. 识别主表
    main_table = JoinPathGenerator.identify_main_table(question, tables)
    print(f"Identified main table: {main_table}")
    
    # 2. 生成 JOIN 路径
    join_path_info = JoinPathGenerator.generate_join_paths(
        needed_tables, relations, relation_graph, main_table
    )
    
    print(f"Optimized join order: {join_path_info['optimized_order']}")
    print(f"Join statements: {len(join_path_info['join_statements'])} statements")
    
    # 3. 验证路径
    is_valid = all(JoinPathGenerator.validate_path(
        path['path'], relations
    ) for path in join_path_info['join_paths'])
    
    print(f"Join path validation: {'VALID' if is_valid else 'INVALID'}")
    
    return {
        **state,
        "join_path": join_path_info,
        "table_aliases": join_path_info['table_aliases'],
        "join_statements": join_path_info['join_statements']
    }


if __name__ == "__main__":
    """测试 JOIN 路径生成节点"""
    from datetime import datetime
    
    test_question = "查询每个客户的订单总金额"
    
    test_relations = [
        {
            'source_table': 'orders',
            'source_column': 'customer_id',
            'target_table': 'customers',
            'target_column': 'customer_id',
            'relation_type': 'one_to_many'
        },
        {
            'source_table': 'order_items',
            'source_column': 'order_id',
            'target_table': 'orders',
            'target_column': 'order_id',
            'relation_type': 'one_to_many'
        },
        {
            'source_table': 'order_items',
            'source_column': 'product_id',
            'target_table': 'products',
            'target_column': 'product_id',
            'relation_type': 'many_to_many'
        }
    ]
    
    test_relation_graph = {
        'customers': ['orders'],
        'orders': ['customers', 'order_items'],
        'order_items': ['orders', 'products'],
        'products': ['order_items']
    }
    
    test_tables = {
        'customers': {
            'name': 'customers',
            'fields': [{'name': 'customer_id'}, {'name': 'name'}],
            'primary_key': 'customer_id',
            'foreign_keys': [],
            'all_columns': ['customer_id', 'name']
        },
        'orders': {
            'name': 'orders',
            'fields': [{'name': 'order_id'}, {'name': 'customer_id'}],
            'primary_key': 'order_id',
            'foreign_keys': [{'column': 'customer_id', 'references': {'table': 'customers', 'column': 'customer_id'}}],
            'all_columns': ['order_id', 'customer_id']
        },
        'order_items': {
            'name': 'order_items',
            'fields': [{'name': 'order_item_id'}, {'name': 'order_id'}, {'name': 'product_id'}],
            'primary_key': 'order_item_id',
            'foreign_keys': [
                {'column': 'order_id', 'references': {'table': 'orders', 'column': 'order_id'}},
                {'column': 'product_id', 'references': {'table': 'products', 'column': 'product_id'}}
            ],
            'all_columns': ['order_item_id', 'order_id', 'product_id']
        },
        'products': {
            'name': 'products',
            'fields': [{'name': 'product_id'}, {'name': 'product_name'}],
            'primary_key': 'product_id',
            'foreign_keys': [],
            'all_columns': ['product_id', 'product_name']
        }
    }
    
    state: NL2SQLState = {
        "question": test_question,
        "session_id": "test-1",
        "timestamp": datetime.now().isoformat(),
        "schema": "",
        "intent": None,
        "candidate_sql": None,
        "execution": None,
        "validation": None,
        "retry_count": 0,
        "execution_log": None,
        "rag_evidence": None,
        "ambiguity_detection": None,
        "question_classification": None,
        "needs_clarification": False,
        "clarification_question": None,
        "clarification_type": None,
        "clarification_response": None,
        "normalized_question": None,
        "extracted_intent": None,
        "dialog_manager": None,
        "dialog_round": 0,
        "table_analysis": {
            "tables": test_tables,
            "relations": test_relations,
            "relation_graph": test_relation_graph,
            "needed_tables": ['customers', 'orders']
        },
        "relations": test_relations,
        "relation_graph": test_relation_graph
    }
    
    result = generate_join_path_node(state)
    
    print("\n=== Join Path Result ===")
    print(f"Main table: {result['join_path']['main_table']}")
    print(f"Optimized order: {result['join_path']['optimized_order']}")
    print(f"Table aliases: {result['join_path']['table_aliases']}")
    print(f"All tables connected: {result['join_path']['all_tables_connected']}")
    
    print("\n=== Join Statements ===")
    for stmt in result['join_path']['join_statements']:
        print(f"  {stmt}")
    
    print("\n=== Join Paths ===")
    for i, path in enumerate(result['join_path']['join_paths'], 1):
        print(f"  Path {i}: {' -> '.join(path['path'])} (length: {path['length']})")
