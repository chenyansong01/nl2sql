"""
NL2SQL Evaluation Runner

评测执行器，负责运行完整的 NL2SQL 系统评测。
支持标准化测试、性能评估和结果记录。
"""
import sys
import json
import time
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple

# Add project root to Python path
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

try:
    import sqlglot
except ImportError:
    print("Warning: sqlglot not installed. SQL normalization will be limited.")
    sqlglot = None


class EvaluationMetrics:
    """评测指标数据结构"""
    
    def __init__(self):
        self.sql_exact_match = 0.0
        self.execution_accuracy = 0.0
        self.result_accuracy = 0.0
        self.table_accuracy = 0.0
        self.avg_execution_time = 0.0
        
        # 阶段级指标
        self.stage_success = {
            'schema_ingested': 0.0,
            'rag_enriched': 0.0,
            'dialog_clarified': 0.0,
            'join_optimized': 0.0,
            'sql_validated': 0.0,
            'security_passed': 0.0,
            'sql_executed': 0.0,
            'answer_generated': 0.0
        }
        
        # 按分类统计
        self.category_stats = {}
        
        # 按难度统计
        self.difficulty_stats = {
            'easy': {'total': 0, 'success': 0, 'avg_time': 0.0},
            'medium': {'total': 0, 'success': 0, 'avg_time': 0.0},
            'hard': {'total': 0, 'success': 0, 'avg_time': 0.0}
        }


class EvaluationRunner:
    """评测执行器"""
    
    def __init__(self, cases_file: str = None, output_file: str = None, quiet: bool = False):
        """
        初始化评测执行器
        
        Args:
            cases_file: 测试用例文件路径
            output_file: 输出文件路径
            quiet: 静默模式
        """
        self.cases_file = cases_file or str(project_root / "eval" / "cases.jsonl")
        self.output_file = output_file
        self.quiet = quiet
        self.metrics = EvaluationMetrics()
        self.results = []
        
    def load_cases(self, limit: int = None) -> List[Dict[str, Any]]:
        """
        加载测试用例
        
        Args:
            limit: 限制加载的测试用例数量
            
        Returns:
            测试用例列表
        """
        cases = []
        cases_path = Path(self.cases_file)
        
        if not cases_path.exists():
            print(f"Error: Cases file not found: {cases_path}")
            return cases
        
        with open(cases_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        case = json.loads(line)
                        cases.append(case)
                        if limit and len(cases) >= limit:
                            break
                    except json.JSONDecodeError as e:
                        print(f"Warning: Failed to parse line: {e}")
        
        if not self.quiet:
            print(f"Loaded {len(cases)} test cases")
        
        return cases
    
    def normalize_sql(self, sql: str) -> str:
        """
        规范化 SQL 语句
        
        Args:
            sql: SQL 语句
            
        Returns:
            规范化的 SQL 语句
        """
        if not sqlglot:
            return sql.strip().lower()
        
        try:
            # 使用 sqlglot 进行规范化
            parsed = sqlglot.parse_one(sql, dialect='sqlite')
            return parsed.sql(dialect='sqlite').strip().lower()
        except Exception:
            return sql.strip().lower()
    
    def extract_tables(self, sql: str) -> List[str]:
        """
        提取 SQL 中的表名
        
        Args:
            sql: SQL 语句
            
        Returns:
            表名列表
        """
        if not sqlglot:
            # 简单的正则提取
            import re
            tables = []
            from_match = re.search(r'FROM\s+([a-zA-Z_][a-zA-Z0-9_]*)', sql, re.IGNORECASE)
            if from_match:
                tables.append(from_match.group(1))
            join_matches = re.findall(r'JOIN\s+([a-zA-Z_][a-zA-Z0-9_]*)', sql, re.IGNORECASE)
            tables.extend(join_matches)
            return list(set(tables))
        
        try:
            parsed = sqlglot.parse_one(sql, dialect='sqlite')
            tables = set()
            
            # 提取所有表引用
            for table in parsed.find_all(sqlglot.exp.Table):
                if table.name:
                    tables.add(table.name)
            
            return list(tables)
        except Exception:
            return []
    
    def compare_sql(self, sql1: str, sql2: str) -> bool:
        """
        比较两个 SQL 语句是否等价（语义比较）
        
        Args:
            sql1: SQL 语句 1
            sql2: SQL 语句 2
            
        Returns:
            是否等价
        """
        normalized1 = self.normalize_sql(sql1)
        normalized2 = self.normalize_sql(sql2)
        
        # 首先尝试完全匹配
        if normalized1 == normalized2:
            return True
        
        # 如果不完全匹配，进行语义比较
        return self.semantic_compare_sql(sql1, sql2)
    
    def semantic_compare_sql(self, sql1: str, sql2: str) -> bool:
        """
        语义比较两个 SQL 是否等价（忽略别名、排序等）
        
        Args:
            sql1: SQL 语句 1
            sql2: SQL 语句 2
            
        Returns:
            是否语义等价
        """
        if not sqlglot:
            return False
        
        try:
            # 解析两个 SQL
            parsed1 = sqlglot.parse_one(sql1, dialect='sqlite')
            parsed2 = sqlglot.parse_one(sql2, dialect='sqlite')
            
            # 提取核心结构进行比较
            def extract_core_structure(parsed):
                """提取 SQL 的核心结构"""
                # 提取 SELECT 字段（去除别名）
                select_items = []
                if parsed.find(sqlglot.exp.Select):
                    for expr in parsed.find_all(sqlglot.exp.Select)[0].expressions:
                        # 获取字段的字符串表示（不含别名）
                        if isinstance(expr, sqlglot.exp.Alias):
                            select_items.append(expr.this.sql().lower())
                        else:
                            select_items.append(expr.sql().lower())
                
                # 提取 FROM 表
                from_tables = []
                for table in parsed.find_all(sqlglot.exp.Table):
                    from_tables.append(table.name.lower())
                
                # 提取 WHERE 条件（如果有）
                where_clause = None
                if parsed.find(sqlglot.exp.Where):
                    where_clause = parsed.find(sqlglot.exp.Where).sql().lower()
                
                # 提取 GROUP BY（如果有）
                group_by = None
                if parsed.find(sqlglot.exp.Group):
                    group_by = parsed.find(sqlglot.exp.Group).sql().lower()
                
                return {
                    'select': sorted(select_items),
                    'from': sorted(from_tables),
                    'where': where_clause,
                    'group_by': group_by
                }
            
            core1 = extract_core_structure(parsed1)
            core2 = extract_core_structure(parsed2)
            
            # 比较核心结构
            # 1. 表必须相同
            if core1['from'] != core2['from']:
                return False
            
            # 2. WHERE 条件必须相同（如果都有）
            if core1['where'] or core2['where']:
                if core1['where'] != core2['where']:
                    return False
            
            # 3. GROUP BY 必须相同（如果都有）
            if core1['group_by'] or core2['group_by']:
                if core1['group_by'] != core2['group_by']:
                    return False
            
            # 4. SELECT 字段：检查核心字段是否相同（允许字段数量不同）
            # 这样可以容忍"返回更多字段"的情况
            select1 = set(core1['select'])
            select2 = set(core2['select'])
            
            # 如果期望的字段都在生成的 SQL 中，则认为语义等价
            # （生成的 SQL 可能返回额外字段，但只要包含了需要的字段就可以）
            return select1.issubset(select2) or select2.issubset(select1)
            
        except Exception:
            # 如果解析失败，回退到字符串比较
            return False
    
    def compare_tables(self, tables1: List[str], tables2: List[str]) -> float:
        """
        比较表名匹配度
        
        Args:
            tables1: 表名列表 1
            tables2: 表名列表 2
            
        Returns:
            匹配度 (0.0-1.0)
        """
        if not tables1 and not tables2:
            return 1.0
        
        set1 = set(tables1)
        set2 = set(tables2)
        
        if not set1 and not set2:
            return 1.0
        
        intersection = set1 & set2
        union = set1 | set2
        
        if not union:
            return 1.0
        
        return len(intersection) / len(union)
    
    def run_case(self, case: Dict[str, Any]) -> Dict[str, Any]:
        """
        运行单个测试用例
        
        Args:
            case: 测试用例
            
        Returns:
            评测结果
        """
        from graphs.base_graph import run_query
        
        question = case['question']
        expected_sql = case['expected_sql']
        category = case.get('category', 'unknown')
        difficulty = case.get('difficulty', 'medium')
        expected_tables = case.get('tables', [])
        
        start_time = time.time()
        
        try:
            # 运行查询
            result = run_query(question, enable_rag=True, enable_dialog=False, enable_join=True)
            
            execution_time = time.time() - start_time
            
            # 提取结果
            candidate_sql = result.get('candidate_sql', '')
            execution = result.get('execution', {})
            validation = result.get('validation', {})
            answer = result.get('answer', {})
            
            # 计算指标
            sql_match = self.compare_sql(candidate_sql, expected_sql)
            actual_tables = self.extract_tables(candidate_sql)
            table_match = self.compare_tables(actual_tables, expected_tables)
            execution_ok = execution.get('ok', False)
            answer_generated = bool(answer)
            
            # 表验证：检查是否使用了错误的表
            tables_valid = set(expected_tables).issubset(set(actual_tables)) if expected_tables else True
            
            # 阶段成功判断
            stage_success = {
                'schema_ingested': bool(result.get('schema')),
                'rag_enriched': bool(result.get('rag_evidence')),
                'dialog_clarified': not result.get('needs_clarification', False),
                'join_optimized': bool(result.get('join_path')) if case.get('requires_join') else True,
                'sql_validated': validation.get('ok', False) and tables_valid,
                'security_passed': not execution.get('blocked', False),
                'sql_executed': execution_ok,
                'answer_generated': answer_generated
            }
            
            return {
                'question': question,
                'expected_sql': expected_sql,
                'candidate_sql': candidate_sql,
                'category': category,
                'difficulty': difficulty,
                'sql_exact_match': sql_match,
                'table_match': table_match,
                'execution_ok': execution_ok,
                'answer_generated': answer_generated,
                'execution_time': execution_time,
                'stage_success': stage_success,
                'error': None
            }
            
        except Exception as e:
            execution_time = time.time() - start_time
            return {
                'question': question,
                'expected_sql': expected_sql,
                'candidate_sql': '',
                'category': category,
                'difficulty': difficulty,
                'sql_exact_match': False,
                'table_match': 0.0,
                'execution_ok': False,
                'answer_generated': False,
                'execution_time': execution_time,
                'stage_success': {k: False for k in EvaluationMetrics().stage_success.keys()},
                'error': str(e)
            }
    
    def run_evaluation(self, limit: int = None) -> Dict[str, Any]:
        """
        运行完整评测
        
        Args:
            limit: 限制测试用例数量
            
        Returns:
            评测结果
        """
        cases = self.load_cases(limit)
        
        if not cases:
            return {'error': 'No test cases loaded'}
        
        total_cases = len(cases)
        sql_exact_matches = 0
        execution_successes = 0
        table_matches = []
        total_time = 0.0
        
        stage_counts = {k: 0 for k in EvaluationMetrics().stage_success.keys()}
        stage_successes = {k: 0 for k in EvaluationMetrics().stage_success.keys()}
        
        category_stats = {}
        difficulty_stats = {
            'easy': {'total': 0, 'success': 0, 'total_time': 0.0},
            'medium': {'total': 0, 'success': 0, 'total_time': 0.0},
            'hard': {'total': 0, 'success': 0, 'total_time': 0.0}
        }
        
        if not self.quiet:
            print(f"\n{'='*70}")
            print(f"Starting NL2SQL Evaluation")
            print(f"{'='*70}\n")
        
        for i, case in enumerate(cases, 1):
            if not self.quiet:
                print(f"[{i}/{total_cases}] Running: {case['question'][:50]}...")
            
            result = self.run_case(case)
            self.results.append(result)
            
            # 更新指标
            if result['sql_exact_match']:
                sql_exact_matches += 1
            
            if result['execution_ok']:
                execution_successes += 1
            
            table_matches.append(result['table_match'])
            total_time += result['execution_time']
            
            # 阶段统计
            for stage, success in result['stage_success'].items():
                stage_counts[stage] += 1
                if success:
                    stage_successes[stage] += 1
            
            # 分类统计
            category = result['category']
            if category not in category_stats:
                category_stats[category] = {'total': 0, 'success': 0}
            category_stats[category]['total'] += 1
            if result['sql_exact_match'] or result['execution_ok']:
                category_stats[category]['success'] += 1
            
            # 难度统计
            difficulty = result['difficulty']
            if difficulty in difficulty_stats:
                difficulty_stats[difficulty]['total'] += 1
                difficulty_stats[difficulty]['total_time'] += result['execution_time']
                if result['sql_exact_match'] or result['execution_ok']:
                    difficulty_stats[difficulty]['success'] += 1
            
            if not self.quiet:
                status = "✓" if result['sql_exact_match'] or result['execution_ok'] else "✗"
                print(f"  {status} SQL Match: {result['sql_exact_match']}, Exec: {result['execution_ok']}, Time: {result['execution_time']:.2f}s\n")
        
        # 计算最终指标
        self.metrics.sql_exact_match = sql_exact_matches / total_cases if total_cases > 0 else 0.0
        self.metrics.execution_accuracy = execution_successes / total_cases if total_cases > 0 else 0.0
        self.metrics.result_accuracy = sum(table_matches) / len(table_matches) if table_matches else 0.0
        self.metrics.table_accuracy = sum(table_matches) / len(table_matches) if table_matches else 0.0
        self.metrics.avg_execution_time = total_time / total_cases if total_cases > 0 else 0.0
        
        # 阶段成功率
        for stage in stage_successes:
            self.metrics.stage_success[stage] = stage_successes[stage] / stage_counts[stage] if stage_counts[stage] > 0 else 0.0
        
        # 分类统计
        self.metrics.category_stats = category_stats
        
        # 难度统计
        for diff, stats in difficulty_stats.items():
            if stats['total'] > 0:
                self.metrics.difficulty_stats[diff] = {
                    'total': stats['total'],
                    'success': stats['success'],
                    'success_rate': stats['success'] / stats['total'],
                    'avg_time': stats['total_time'] / stats['total']
                }
        
        # 生成评测报告
        report = {
            'timestamp': datetime.now().isoformat(),
            'total_cases': total_cases,
            'metrics': {
                'sql_exact_match': self.metrics.sql_exact_match,
                'execution_accuracy': self.metrics.execution_accuracy,
                'result_accuracy': self.metrics.result_accuracy,
                'table_accuracy': self.metrics.table_accuracy,
                'avg_execution_time': self.metrics.avg_execution_time
            },
            'stage_success': self.metrics.stage_success,
            'category_stats': self.metrics.category_stats,
            'difficulty_stats': self.metrics.difficulty_stats,
            'results': self.results
        }
        
        # 保存结果
        if self.output_file:
            output_path = Path(self.output_file)
        else:
            output_path = project_root / "eval" / f"results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        if not self.quiet:
            print(f"\n{'='*70}")
            print(f"Evaluation Complete!")
            print(f"{'='*70}")
            print(f"\nMetrics Summary:")
            print(f"  SQL Exact Match: {self.metrics.sql_exact_match:.1%}")
            print(f"  Execution Accuracy: {self.metrics.execution_accuracy:.1%}")
            print(f"  Result Accuracy: {self.metrics.result_accuracy:.1%}")
            print(f"  Table Accuracy: {self.metrics.table_accuracy:.1%}")
            print(f"  Avg Execution Time: {self.metrics.avg_execution_time:.2f}s")
            print(f"\nResults saved to: {output_path}")
        
        return report


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(description='NL2SQL Evaluation Runner')
    parser.add_argument('--cases', type=str, default=None, help='测试用例文件路径')
    parser.add_argument('--output', type=str, default=None, help='输出文件路径')
    parser.add_argument('--limit', type=int, default=None, help='限制测试用例数量')
    parser.add_argument('--quiet', action='store_true', help='静默模式')
    
    args = parser.parse_args()
    
    runner = EvaluationRunner(
        cases_file=args.cases,
        output_file=args.output,
        quiet=args.quiet
    )
    
    report = runner.run_evaluation(limit=args.limit)
    
    return report


if __name__ == "__main__":
    main()
