"""
数据库关系分析节点 - M8 多表联结
"""
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional, Set, Tuple
import re
from collections import defaultdict

project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

try:
    from graphs.state import NL2SQLState
except ImportError:
    from state import NL2SQLState


class TableAnalyzer:
    """
    表结构分析器，解析表结构并提取关系信息
    """
    
    @staticmethod
    def parse_schema(schema: str) -> Dict[str, Dict[str, Any]]:
        """
        解析数据库 schema，提取表结构信息
        
        Args:
            schema: 数据库 schema 字符串
            
        Returns:
            表结构字典，包含表名、字段、主键、外键等信息
        """
        tables = {}
        
        # 打印 schema 前 500 个字符以调试
        print(f"DEBUG: Schema preview: {schema[:500]}...")
        
        # 分割 schema 为多个表
        table_sections = re.split(r'###\s*(\w+)\s+表', schema)
        print(f"DEBUG: Table sections length: {len(table_sections)}")
        print(f"DEBUG: Table sections: {table_sections[:5]}")
        
        # 确保分割结果是偶数长度（表名和表内容交替）
        if len(table_sections) > 1:
            # 移除第一个元素（可能是空字符串）
            table_sections = table_sections[1:]
            
            for i in range(0, len(table_sections), 2):
                if i + 1 < len(table_sections):
                    table_name = table_sections[i].strip()
                    table_content = table_sections[i + 1].strip()
                    print(f"DEBUG: Processing table: {table_name}")
                    
                    # 提取字段信息
                    fields = []
                    # 匹配表格行，处理包含 | 的字段描述
                    field_lines = []
                    lines = table_content.strip().split('\n')
                    for line in lines:
                        line = line.strip()
                        if line.startswith('|') and line.endswith('|'):
                            # 移除首尾的 |
                            line = line[1:-1].strip()
                            # 分割字段，只分割前两个 |
                            parts = line.split('|', 2)
                            if len(parts) >= 2:
                                field_name = parts[0].strip()
                                field_desc = '|'.join(parts[1:]).strip()
                                field_lines.append((field_name, field_desc))
                    
                    primary_key = None
                    foreign_keys = []
                    
                    for field_name, field_desc in field_lines:
                        field_info = {
                            'name': field_name,
                            'description': field_desc.strip(),
                            'is_primary_key': False,
                            'is_foreign_key': False,
                            'references': None
                        }
                        
                        # 检测主键
                        if '主键' in field_desc or 'PRIMARY KEY' in field_desc:
                            field_info['is_primary_key'] = True
                            primary_key = field_name
                        
                        # 检测外键
                        # 尝试匹配外键格式："INTEGER | 外键，关联 表名.列名"
                        foreign_key_match = re.search(r'外键.*?关联\s*([\w_]+)\.([\w_]+)', field_desc)
                        if foreign_key_match:
                            field_info['is_foreign_key'] = True
                            field_info['references'] = {
                                'table': foreign_key_match.group(1),
                                'column': foreign_key_match.group(2)
                            }
                            foreign_keys.append({
                                'column': field_name,
                                'references': field_info['references']
                            })
                            print(f"DEBUG: Found foreign key: {field_name} -> {foreign_key_match.group(1)}.{foreign_key_match.group(2)}")
                        else:
                            # 尝试匹配外键格式："INTEGER | 外键，关联 表名"
                            foreign_key_match2 = re.search(r'外键.*?关联\s*([\w_]+)', field_desc)
                            if foreign_key_match2:
                                referenced_table = foreign_key_match2.group(1)
                                # 假设外键列名与引用表的主键列名相同
                                field_info['is_foreign_key'] = True
                                field_info['references'] = {
                                    'table': referenced_table,
                                    'column': referenced_table.split('_')[0] + '_id'
                                }
                                foreign_keys.append({
                                    'column': field_name,
                                    'references': field_info['references']
                                })
                                print(f"DEBUG: Found foreign key: {field_name} -> {referenced_table}.{referenced_table.split('_')[0] + '_id'}")
                            else:
                                # 尝试匹配更宽松的外键格式
                                if '外键' in field_desc:
                                    # 提取表名（假设格式为 "外键，关联 表名.列名" 或 "外键，关联 表名"）
                                    parts = field_desc.split('关联')
                                    if len(parts) > 1:
                                        ref_part = parts[1].strip()
                                        if '.' in ref_part:
                                            # 格式：表名.列名
                                            ref_table, ref_column = ref_part.split('.')
                                            field_info['is_foreign_key'] = True
                                            field_info['references'] = {
                                                'table': ref_table.strip(),
                                                'column': ref_column.strip()
                                            }
                                            foreign_keys.append({
                                                'column': field_name,
                                                'references': field_info['references']
                                            })
                                            print(f"DEBUG: Found foreign key: {field_name} -> {ref_table.strip()}.{ref_column.strip()}")
                                        else:
                                            # 格式：表名
                                            ref_table = ref_part.strip()
                                            field_info['is_foreign_key'] = True
                                            field_info['references'] = {
                                                'table': ref_table,
                                                'column': ref_table.split('_')[0] + '_id'
                                            }
                                            foreign_keys.append({
                                                'column': field_name,
                                                'references': field_info['references']
                                            })
                                            print(f"DEBUG: Found foreign key: {field_name} -> {ref_table}.{ref_table.split('_')[0] + '_id'}")
                        
                        fields.append(field_info)
                    
                    tables[table_name] = {
                        'name': table_name,
                        'fields': fields,
                        'primary_key': primary_key,
                        'foreign_keys': foreign_keys,
                        'all_columns': [field['name'] for field in fields]
                    }
                    print(f"DEBUG: Table {table_name} processed with {len(foreign_keys)} foreign keys")
        
        print(f"DEBUG: Final tables: {list(tables.keys())}")
        return tables
    
    @staticmethod
    def extract_relations(tables: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        从表结构中提取关系
        
        Args:
            tables: 表结构字典
            
        Returns:
            关系列表
        """
        relations = []
        
        for table_name, table_info in tables.items():
            for fk in table_info['foreign_keys']:
                referenced_table = fk['references']['table']
                if referenced_table in tables:
                    # 确定关系类型
                    relation_type = TableAnalyzer._determine_relation_type(
                        table_name, fk['column'],
                        referenced_table, fk['references']['column'],
                        tables
                    )
                    
                    relation = {
                        'source_table': table_name,
                        'source_column': fk['column'],
                        'target_table': referenced_table,
                        'target_column': fk['references']['column'],
                        'relation_type': relation_type
                    }
                    relations.append(relation)
        
        # 去重
        unique_relations = []
        seen = set()
        for rel in relations:
            key = (rel['source_table'], rel['target_table'], rel['source_column'])
            if key not in seen:
                seen.add(key)
                unique_relations.append(rel)
        
        return unique_relations
    
    @staticmethod
    def _determine_relation_type(
        source_table: str, source_column: str,
        target_table: str, target_column: str,
        tables: Dict[str, Dict[str, Any]]
    ) -> str:
        """
        确定表间关系类型
        
        Args:
            source_table: 源表
            source_column: 源列
            target_table: 目标表
            target_column: 目标列
            tables: 表结构字典
            
        Returns:
            关系类型: 'one_to_one', 'one_to_many', 'many_to_many'
        """
        # 检查目标列是否是主键
        target_table_info = tables.get(target_table, {})
        if target_table_info.get('primary_key') == target_column:
            # 如果目标列是主键，且源列是唯一的，则是一对一
            # 否则是一对多
            return 'one_to_many'  # 默认为一对多
        
        # 检查是否存在中间表
        # 这里简化处理，实际需要更复杂的逻辑
        return 'many_to_many' if 'join' in source_table.lower() else 'one_to_many'
    
    @staticmethod
    def build_relation_graph(relations: List[Dict[str, Any]]) -> Dict[str, List[str]]:
        """
        构建表间关系图谱
        
        Args:
            relations: 关系列表
            
        Returns:
            邻接表表示的关系图谱
        """
        graph = defaultdict(list)
        
        for rel in relations:
            graph[rel['source_table']].append(rel['target_table'])
            graph[rel['target_table']].append(rel['source_table'])
        
        return graph
    
    @staticmethod
    def _identify_needed_tables(question: str, tables: Dict[str, Dict[str, Any]]) -> List[str]:
        """
        识别问题中需要的表
        
        Args:
            question: 用户问题
            tables: 表结构字典
            
        Returns:
            需要的表列表
        """
        needed_tables = []
        
        # 表名关键词映射
        table_keywords = {
            'customer': 'customers',
            'user': 'users',
            'order': 'orders',
            'product': 'products',
            'employee': 'employees',
            'item': 'order_items'
        }
        
        # 检查问题中包含的表名关键词
        for keyword, table_name in table_keywords.items():
            if keyword in question.lower() and table_name in tables:
                needed_tables.append(table_name)
        
        # 如果没有识别到表，返回所有表
        if not needed_tables:
            needed_tables = list(tables.keys())
        
        return needed_tables


def analyze_relations_node(state: NL2SQLState) -> NL2SQLState:
    """
    数据库关系分析节点 - 解析表结构并提取关系信息
    
    M8: 解析每个表的字段、主键、外键信息，基于外键自动检测表间关系，
    识别一对一、一对多、多对多关系，构建表间的关系图谱。
    
    Args:
        state: 当前状态
        
    Returns:
        更新后的状态，包含表结构和关系信息
    """
    print(f"\n=== Analyze Relations Node ===")
    
    schema = state.get("schema", "")
    question = state.get("question", "")
    
    if not schema:
        print("No schema available, skipping relation analysis")
        return {
            **state,
            "table_analysis": None,
            "relations": None,
            "relation_graph": None
        }
    
    print(f"Analyzing relations for question: {question}")
    
    # 1. 解析表结构
    tables = TableAnalyzer.parse_schema(schema)
    print(f"Found {len(tables)} tables: {list(tables.keys())}")
    
    # 2. 提取关系
    relations = TableAnalyzer.extract_relations(tables)
    print(f"Found {len(relations)} relations")
    
    # 3. 构建关系图谱
    relation_graph = TableAnalyzer.build_relation_graph(relations)
    
    # 4. 识别需要的表
    needed_tables = TableAnalyzer._identify_needed_tables(question, tables)
    print(f"Identified {len(needed_tables)} needed tables: {needed_tables}")
    
    analysis_result = {
        "tables": tables,
        "relations": relations,
        "relation_graph": relation_graph,
        "needed_tables": needed_tables
    }
    
    return {
        **state,
        "table_analysis": analysis_result,
        "relations": relations,
        "relation_graph": relation_graph
    }


if __name__ == "__main__":
    """测试数据库关系分析节点"""
    from datetime import datetime
    
    test_schema = """
    ### customers 表
    | 列名 | 说明 |
    |------|------|
    | customer_id | INTEGER | 主键 |
    | name | TEXT | 客户姓名 |
    | email | TEXT | 邮箱 |
    | phone | TEXT | 电话 |
    | total_spent | REAL | 消费总额 |
    | status | TEXT | 状态 |
    
    ### orders 表
    | 列名 | 说明 |
    |------|------|
    | order_id | INTEGER | 主键 |
    | customer_id | INTEGER | 外键，关联 customers.customer_id |
    | order_date | DATE | 订单日期 |
    | total_amount | REAL | 订单金额 |
    | status | TEXT | 订单状态 |
    
    ### products 表
    | 列名 | 说明 |
    |------|------|
    | product_id | INTEGER | 主键 |
    | product_name | TEXT | 产品名称 |
    | category | TEXT | 类别 |
    | price | REAL | 价格 |
    | stock | INTEGER | 库存 |
    
    ### order_items 表
    | 列名 | 说明 |
    |------|------|
    | order_item_id | INTEGER | 主键 |
    | order_id | INTEGER | 外键，关联 orders.order_id |
    | product_id | INTEGER | 外键，关联 products.product_id |
    | quantity | INTEGER | 数量 |
    | price | REAL | 单价 |
    """
    
    test_question = "查询每个客户的订单总金额"
    
    state: NL2SQLState = {
        "question": test_question,
        "session_id": "test-1",
        "timestamp": datetime.now().isoformat(),
        "schema": test_schema,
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
        "dialog_round": 0
    }
    
    result = analyze_relations_node(state)
    
    print("\n=== Analysis Result ===")
    print(f"Tables: {list(result['table_analysis']['tables'].keys())}")
    print(f"Relations: {len(result['table_analysis']['relations'])}")
    print(f"Needed tables: {result['table_analysis']['needed_tables']}")
    
    print("\n=== Relations Detail ===")
    for rel in result['table_analysis']['relations']:
        print(f"{rel['source_table']}.{rel['source_column']} -> {rel['target_table']}.{rel['target_column']} ({rel['relation_type']})")
    
    print("\n=== Relation Graph ===")
    for table, connected_tables in result['table_analysis']['relation_graph'].items():
        print(f"{table}: {', '.join(connected_tables)}")
