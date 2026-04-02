"""
M10 - NL2SQL 评测框架验收测试
"""
import sys
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, '/workspace')

from eval.runner import EvaluationRunner, EvaluationMetrics
from eval.report_generator import ReportGenerator


class TestEvaluationMetrics:
    """测试评测指标"""
    
    def test_metrics_initialization(self):
        """测试指标初始化"""
        print("\n=== 测试指标初始化 ===")
        metrics = EvaluationMetrics()
        
        assert hasattr(metrics, 'sql_exact_match'), "Missing sql_exact_match"
        assert hasattr(metrics, 'execution_accuracy'), "Missing execution_accuracy"
        assert hasattr(metrics, 'result_accuracy'), "Missing result_accuracy"
        assert hasattr(metrics, 'stage_success'), "Missing stage_success"
        assert isinstance(metrics.stage_success, dict), "stage_success should be dict"
        
        print("✅ 指标初始化正确")
        return True
    
    def test_metrics_structure(self):
        """测试指标数据结构"""
        print("\n=== 测试指标数据结构 ===")
        metrics = EvaluationMetrics()
        
        # 测试阶段指标
        expected_stages = [
            'schema_ingested', 'rag_enriched', 'dialog_clarified',
            'join_optimized', 'sql_validated', 'security_passed',
            'sql_executed', 'answer_generated'
        ]
        
        for stage in expected_stages:
            assert stage in metrics.stage_success, f"Missing stage: {stage}"
        
        # 测试难度统计
        assert 'easy' in metrics.difficulty_stats, "Missing easy difficulty"
        assert 'medium' in metrics.difficulty_stats, "Missing medium difficulty"
        assert 'hard' in metrics.difficulty_stats, "Missing hard difficulty"
        
        print("✅ 指标数据结构正确")
        return True


class TestEvaluationRunner:
    """测试评测执行器"""
    
    def test_runner_initialization(self):
        """测试执行器初始化"""
        print("\n=== 测试执行器初始化 ===")
        runner = EvaluationRunner()
        
        assert hasattr(runner, 'cases_file'), "Missing cases_file"
        assert hasattr(runner, 'metrics'), "Missing metrics"
        assert hasattr(runner, 'results'), "Missing results"
        
        print("✅ 执行器初始化正确")
        return True
    
    def test_load_cases(self):
        """测试用例加载"""
        print("\n=== 测试用例加载 ===")
        runner = EvaluationRunner()
        cases = runner.load_cases(limit=5)
        
        assert len(cases) == 5, f"Expected 5 cases, got {len(cases)}"
        assert all('question' in case for case in cases), "Missing question field"
        assert all('expected_sql' in case for case in cases), "Missing expected_sql field"
        
        print(f"✅ 成功加载 {len(cases)} 个测试用例")
        return True
    
    def test_sql_normalization(self):
        """测试 SQL 规范化"""
        print("\n=== 测试 SQL 规范化 ===")
        runner = EvaluationRunner()
        
        sql1 = "SELECT COUNT(*) FROM users"
        sql2 = "select count(*) from users"
        
        normalized = runner.normalize_sql(sql1)
        assert normalized == runner.normalize_sql(sql2), "SQL normalization failed"
        
        print(f"✅ SQL 规范化正确：{normalized}")
        return True
    
    def test_table_extraction(self):
        """测试表名提取"""
        print("\n=== 测试表名提取 ===")
        runner = EvaluationRunner()
        
        sql = "SELECT * FROM orders o JOIN customers c ON o.customer_id = c.id"
        tables = runner.extract_tables(sql)
        
        assert 'orders' in tables, "Missing table: orders"
        assert 'customers' in tables, "Missing table: customers"
        
        print(f"✅ 表名提取正确：{tables}")
        return True
    
    def test_limited_evaluation(self):
        """测试有限评测"""
        print("\n=== 测试有限评测 ===")
        runner = EvaluationRunner(quiet=True)
        
        report = runner.run_evaluation(limit=3)
        
        assert 'metrics' in report, "Missing metrics in report"
        assert 'total_cases' in report, "Missing total_cases in report"
        assert report['total_cases'] == 3, f"Expected 3 cases, got {report['total_cases']}"
        
        metrics = report['metrics']
        assert 'sql_exact_match' in metrics, "Missing sql_exact_match"
        assert 'execution_accuracy' in metrics, "Missing execution_accuracy"
        
        print("✅ 有限评测执行成功")
        return True


class TestReportGenerator:
    """测试报告生成器"""
    
    def test_generator_initialization(self):
        """测试报告生成器初始化"""
        print("\n=== 测试报告生成器初始化 ===")
        generator = ReportGenerator()
        
        assert hasattr(generator, 'results_file'), "Missing results_file"
        assert hasattr(generator, 'report_data'), "Missing report_data"
        
        print("✅ 报告生成器初始化正确")
        return True
    
    def test_load_results(self):
        """测试结果加载"""
        print("\n=== 测试结果加载 ===")
        
        # 先创建测试数据
        test_data = {
            'timestamp': datetime.now().isoformat(),
            'total_cases': 5,
            'metrics': {
                'sql_exact_match': 0.8,
                'execution_accuracy': 0.9,
                'result_accuracy': 0.85,
                'table_accuracy': 0.88,
                'avg_execution_time': 2.5
            },
            'stage_success': {
                'schema_ingested': 0.95,
                'sql_executed': 0.90,
                'answer_generated': 0.85
            },
            'category_stats': {
                'simple_select': {'total': 2, 'success': 2},
                'aggregation': {'total': 2, 'success': 1}
            },
            'difficulty_stats': {
                'easy': {'total': 2, 'success': 2, 'avg_time': 1.5},
                'medium': {'total': 2, 'success': 1, 'avg_time': 2.5},
                'hard': {'total': 1, 'success': 0, 'avg_time': 3.5}
            }
        }
        
        results_file = Path('/tmp/test_m10_results.json')
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(test_data, f, indent=2, ensure_ascii=False)
        
        generator = ReportGenerator(results_file=str(results_file))
        generator.load_results()
        
        assert generator.report_data is not None, "Failed to load results"
        assert generator.report_data['total_cases'] == 5, "Wrong total_cases"
        
        print("✅ 结果加载成功")
        
        # 清理
        results_file.unlink()
        return True
    
    def test_suggestion_generation(self):
        """测试建议生成"""
        print("\n=== 测试建议生成 ===")
        generator = ReportGenerator()
        
        stage_success = {
            'schema_ingested': 0.95,
            'sql_executed': 0.70,  # 低成功率
            'answer_generated': 0.60  # 更低
        }
        
        suggestions = generator._generate_suggestions(stage_success, {}, {})
        
        assert len(suggestions) > 0, "Should generate suggestions"
        assert any('sql_executed' in s or 'SQL 执行' in s for s in suggestions), "Should suggest SQL execution improvement"
        
        print(f"✅ 建议生成成功：{len(suggestions)} 条建议")
        return True


class TestIntegration:
    """集成测试"""
    
    def test_end_to_end(self):
        """测试端到端流程"""
        print("\n=== 测试端到端流程 ===")
        
        # 1. 运行评测
        runner = EvaluationRunner(quiet=True)
        report = runner.run_evaluation(limit=2)
        
        # 2. 保存结果
        results_file = Path('/tmp/test_m10_e2e_results.json')
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        # 3. 生成报告
        generator = ReportGenerator(results_file=str(results_file))
        generator.load_results()
        
        html_file = Path('/tmp/test_m10_e2e_report.html')
        output_path = generator.generate_html_report(output_file=str(html_file))
        
        # 4. 验证
        assert Path(output_path).exists(), f"HTML report not generated"
        assert Path(output_path).stat().st_size > 0, "HTML report is empty"
        
        print(f"✅ 端到端流程成功：{output_path}")
        
        # 清理
        try:
            results_file.unlink()
            html_file.unlink()
        except:
            pass
        
        return True


def main():
    """运行所有测试"""
    print("="*70)
    print("M10 - NL2SQL 评测框架验收测试")
    print("="*70)
    
    tests = []
    
    # 指标测试
    test_metrics = TestEvaluationMetrics()
    tests.append(("指标初始化", test_metrics.test_metrics_initialization))
    tests.append(("指标数据结构", test_metrics.test_metrics_structure))
    
    # 执行器测试
    test_runner = TestEvaluationRunner()
    tests.append(("执行器初始化", test_runner.test_runner_initialization))
    tests.append(("用例加载", test_runner.test_load_cases))
    tests.append(("SQL 规范化", test_runner.test_sql_normalization))
    tests.append(("表名提取", test_runner.test_table_extraction))
    tests.append(("有限评测", test_runner.test_limited_evaluation))
    
    # 报告生成器测试
    test_generator = TestReportGenerator()
    tests.append(("生成器初始化", test_generator.test_generator_initialization))
    tests.append(("结果加载", test_generator.test_load_results))
    tests.append(("建议生成", test_generator.test_suggestion_generation))
    
    # 集成测试
    test_integration = TestIntegration()
    tests.append(("端到端流程", test_integration.test_end_to_end))
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n{'='*50}")
        print(f"测试：{test_name}")
        print(f"{'='*50}")
        
        try:
            result = test_func()
            if result:
                print(f"✅ {test_name} 通过")
                passed += 1
            else:
                print(f"❌ {test_name} 失败")
        except Exception as e:
            print(f"❌ {test_name} 异常：{e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "="*70)
    print("测试结果汇总")
    print("="*70)
    print(f"通过：{passed}/{total}")
    print(f"准确率：{(passed/total)*100:.1f}%")
    
    meets_acceptance = passed >= int(total * 0.8)  # 80% 通过率
    print(f"\n是否达到验收标准：{'✅ 是' if meets_acceptance else '❌ 否'}")
    
    return meets_acceptance


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
