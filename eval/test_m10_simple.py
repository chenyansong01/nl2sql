"""
M10 简单测试 - 快速验证评测框架核心功能
"""
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from eval.runner import EvaluationRunner, EvaluationMetrics
from eval.report_generator import ReportGenerator


def test_load_cases():
    """测试用例加载"""
    print("\n=== 测试用例加载 ===")
    runner = EvaluationRunner()
    cases = runner.load_cases(limit=5)
    
    assert len(cases) == 5, f"Expected 5 cases, got {len(cases)}"
    assert 'question' in cases[0], "Case missing question field"
    assert 'expected_sql' in cases[0], "Case missing expected_sql field"
    
    print(f"✅ 成功加载 {len(cases)} 个测试用例")
    return True


def test_sql_normalization():
    """SQL 规范化"""
    print("\n=== SQL 规范化测试 ===")
    runner = EvaluationRunner()
    
    sql1 = "SELECT COUNT(*) FROM users"
    sql2 = "select count(*) from users"
    
    normalized1 = runner.normalize_sql(sql1)
    normalized2 = runner.normalize_sql(sql2)
    
    print(f"SQL1: {sql1} -> {normalized1}")
    print(f"SQL2: {sql2} -> {normalized2}")
    
    assert normalized1 == normalized2, "SQL normalization failed"
    print("✅ SQL 规范化正确")
    return True


def test_table_extraction():
    """表名提取"""
    print("\n=== 表名提取测试 ===")
    runner = EvaluationRunner()
    
    sql = "SELECT * FROM orders o JOIN customers c ON o.customer_id = c.id"
    tables = runner.extract_tables(sql)
    
    print(f"SQL: {sql}")
    print(f"提取的表名：{tables}")
    
    assert 'orders' in tables, "Missing table: orders"
    assert 'customers' in tables, "Missing table: customers"
    print("✅ 表名提取正确")
    return True


def test_limited_evaluation():
    """有限评测执行"""
    print("\n=== 有限评测执行测试 ===")
    runner = EvaluationRunner(quiet=True)
    
    report = runner.run_evaluation(limit=3)
    
    assert 'metrics' in report, "Report missing metrics"
    assert 'total_cases' in report, "Report missing total_cases"
    assert report['total_cases'] == 3, f"Expected 3 cases, got {report['total_cases']}"
    
    metrics = report['metrics']
    print(f"\n评测指标:")
    print(f"  SQL Exact Match: {metrics.get('sql_exact_match', 0):.1%}")
    print(f"  Execution Accuracy: {metrics.get('execution_accuracy', 0):.1%}")
    print(f"  Total Cases: {report['total_cases']}")
    
    print("✅ 评测执行成功")
    return True


def test_report_generation():
    """报告生成"""
    print("\n=== 报告生成测试 ===")
    
    # 先运行一个小型评测
    runner = EvaluationRunner(quiet=True)
    report = runner.run_evaluation(limit=2)
    
    # 保存评测结果
    results_file = Path(__file__).parent / "test_results.json"
    with open(results_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    # 生成 HTML 报告
    generator = ReportGenerator(results_file=str(results_file))
    generator.load_results()
    
    html_file = Path(__file__).parent / "test_report.html"
    output_path = generator.generate_html_report(output_file=str(html_file))
    
    assert Path(output_path).exists(), f"HTML report not generated: {output_path}"
    print(f"✅ HTML 报告生成成功：{output_path}")
    
    # 清理测试文件
    try:
        results_file.unlink()
        html_file.unlink()
    except:
        pass
    
    return True


def main():
    """运行所有测试"""
    print("="*70)
    print("M10 - 简单功能测试")
    print("="*70)
    
    tests = [
        ("测试用例加载", test_load_cases),
        ("SQL 规范化", test_sql_normalization),
        ("表名提取", test_table_extraction),
        ("有限评测执行", test_limited_evaluation),
        ("报告生成", test_report_generation)
    ]
    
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
    
    meets_acceptance = passed >= 4
    print(f"\n是否达到验收标准：{'✅ 是' if meets_acceptance else '❌ 否'}")
    
    return meets_acceptance


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
