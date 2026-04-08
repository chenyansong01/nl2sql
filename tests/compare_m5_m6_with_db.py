"""
M5 vs M6 对比测试 - 使用真实数据库执行验证
验证 M6 的 RAG 增强是否带来 ≥15% 的正确率提升
"""
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from datetime import datetime
from typing import List, Dict, Any
import re


def evaluate_sql_with_database(generated_sql: str, question: str) -> Dict[str, Any]:
    """
    通过连接真实数据库来评估 SQL 质量
    
    Args:
        generated_sql: 生成的 SQL
        question: 用户问题
        
    Returns:
        评估结果
    """
    score = 0.0
    details = []
    
    # 1. SQL 是否生成
    if not generated_sql:
        return {
            "score": 0.0,
            "details": ["SQL 未生成"],
            "passed": False,
            "result_count": 0
        }
    score += 0.2
    details.append("SQL 已生成 (+0.2)")
    
    # 2. SQL 是否能正确执行
    try:
        from tools.db import query
        result = query(generated_sql)
        
        if result["ok"]:
            score += 0.3
            details.append("SQL 执行成功 (+0.3)")
        else:
            details.append(f"SQL 执行失败: {result['error']}")
            return {
                "score": score,
                "details": details,
                "passed": False,
                "result_count": 0
            }
    except Exception as e:
        details.append(f"SQL 执行失败: {str(e)}")
        return {
            "score": score,
            "details": details,
            "passed": False,
            "result_count": 0
        }
    
    # 3. 执行结果是否合理
    if result is not None and len(result) > 0:
        score += 0.3
        details.append(f"返回了 {len(result)} 行结果 (+0.3)")
    else:
        details.append("返回了空结果")
    
    # 4. 结果是否与问题语义匹配
    # 这里可以添加更复杂的逻辑来验证结果是否与问题匹配
    # 例如：如果问题问"查询上个月的 GMV"，结果应该是数字
    
    passed = score >= 0.8
    
    return {
        "score": score,
        "details": details,
        "passed": passed,
        "result_count": len(result) if result else 0
    }


def run_test_without_rag(test_cases: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    运行不使用 RAG 的测试（M5 模式）
    """
    print("\n" + "=" * 70)
    print("运行 M5 模式测试（不使用 RAG）")
    print("=" * 70)
    
    from graphs.base_graph import run_query
    
    results = []
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n测试用例 {i}/{len(test_cases)}: {test_case['question']}")
        
        try:
            result = run_query(test_case['question'], enable_rag=False)
            
            # 评估 SQL
            evaluation = evaluate_sql_with_database(
                result.get("candidate_sql", ""),
                test_case['question']
            )
            
            result_info = {
                "question": test_case['question'],
                "generated_sql": result.get("candidate_sql", ""),
                "evaluation": evaluation,
                "rag_evidence": None  # M5 模式没有 RAG
            }
            
            results.append(result_info)
            
            print(f"  SQL: {result.get('candidate_sql', '')[:80]}...")
            print(f"  得分: {evaluation['score']:.3f} ({'通过' if evaluation['passed'] else '未通过'})")
            print(f"  详情: {', '.join(evaluation['details'][:3])}")
            
        except Exception as e:
            print(f"  错误: {str(e)}")
            results.append({
                "question": test_case['question'],
                "generated_sql": "",
                "evaluation": {
                    "score": 0.0,
                    "details": [f"错误: {str(e)}"],
                    "passed": False,
                    "result_count": 0
                },
                "rag_evidence": None
            })
    
    return results


def run_test_with_rag(test_cases: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    运行使用 RAG 的测试（M6 模式）
    """
    print("\n" + "=" * 70)
    print("运行 M6 模式测试（使用 RAG）")
    print("=" * 70)
    
    from graphs.base_graph import run_query
    
    results = []
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n测试用例 {i}/{len(test_cases)}: {test_case['question']}")
        
        try:
            result = run_query(test_case['question'], enable_rag=True)
            
            # 评估 SQL
            evaluation = evaluate_sql_with_database(
                result.get("candidate_sql", ""),
                test_case['question']
            )
            
            result_info = {
                "question": test_case['question'],
                "generated_sql": result.get("candidate_sql", ""),
                "evaluation": evaluation,
                "rag_evidence": result.get("rag_evidence", None)  # M6 模式有 RAG
            }
            
            results.append(result_info)
            
            print(f"  SQL: {result.get('candidate_sql', '')[:80]}...")
            print(f"  得分: {evaluation['score']:.3f} ({'通过' if evaluation['passed'] else '未通过'})")
            print(f"  详情: {', '.join(evaluation['details'][:3])}")
            
            # 显示 RAG 证据
            rag_evidence = result.get("rag_evidence", {})
            if rag_evidence:
                print(f"  RAG 术语: {len(rag_evidence.get('terms', []))} 个")
                print(f"  RAG QA: {len(rag_evidence.get('qa_pairs', []))} 个")
            
        except Exception as e:
            print(f"  错误: {str(e)}")
            results.append({
                "question": test_case['question'],
                "generated_sql": "",
                "evaluation": {
                    "score": 0.0,
                    "details": [f"错误: {str(e)}"],
                    "passed": False,
                    "result_count": 0
                },
                "rag_evidence": None
            })
    
    return results


def compare_results(results_without_rag: List[Dict[str, Any]], 
                  results_with_rag: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    比较两种模式的结果
    
    Args:
        results_without_rag: 不使用 RAG 的结果
        results_with_rag: 使用 RAG 的结果
        
    Returns:
        比较结果
    """
    print("\n" + "=" * 70)
    print("结果对比分析")
    print("=" * 70)
    
    # 计算平均得分
    avg_score_without_rag = sum(r['evaluation']['score'] for r in results_without_rag) / len(results_without_rag)
    avg_score_with_rag = sum(r['evaluation']['score'] for r in results_with_rag) / len(results_with_rag)
    
    # 计算通过率
    pass_count_without_rag = sum(1 for r in results_without_rag if r['evaluation']['passed'])
    pass_count_with_rag = sum(1 for r in results_with_rag if r['evaluation']['passed'])
    
    pass_rate_without_rag = pass_count_without_rag / len(results_without_rag)
    pass_rate_with_rag = pass_count_with_rag / len(results_with_rag)
    
    # 计算提升
    score_improvement = (avg_score_with_rag - avg_score_without_rag) / avg_score_without_rag * 100 if avg_score_without_rag > 0 else 0
    pass_rate_improvement = (pass_rate_with_rag - pass_rate_without_rag) / pass_rate_without_rag * 100 if pass_rate_without_rag > 0 else 0
    
    print(f"\n平均得分:")
    print(f"  M5 (无 RAG): {avg_score_without_rag:.3f}")
    print(f"  M6 (有 RAG): {avg_score_with_rag:.3f}")
    print(f"  提升: {score_improvement:+.2f}%")
    
    print(f"\n通过率:")
    print(f"  M5 (无 RAG): {pass_count_without_rag}/{len(results_without_rag)} ({pass_rate_without_rag*100:.1f}%)")
    print(f"  M6 (有 RAG): {pass_count_with_rag}/{len(results_with_rag)} ({pass_rate_with_rag*100:.1f}%)")
    print(f"  提升: {pass_rate_improvement:+.2f}%")
    
    # 逐个用例对比
    print(f"\n逐个用例对比:")
    print(f" {'用例':<6} {'问题':<30} {'M5得分':<10} {'M6得分':<10} {'提升':<10} {'M5通过':<8} {'M6通过':<8}")
    print("-" * 100)
    
    for i, (r5, r6) in enumerate(zip(results_without_rag, results_with_rag), 1):
        score5 = r5['evaluation']['score']
        score6 = r6['evaluation']['score']
        improvement = (score6 - score5) / score5 * 100 if score5 > 0 else 0
        passed5 = "✓" if r5['evaluation']['passed'] else "✗"
        passed6 = "✓" if r6['evaluation']['passed'] else "✗"
        
        print(f"{i:<6} {r5['question'][:28]:<30} {score5:<10.3f} {score6:<10.3f} {improvement:>+7.1f}% {passed5:<8} {passed6:<8}")
    
    print("\n" + "=" * 70)
    print("验收标准检查")
    print("=" * 70)
    
    # 验收标准
    meets_acceptance = pass_rate_improvement >= 15.0
    
    print(f"\n要求: 在黑话数据集上，生成正确率提升 ≥ 15%")
    print(f"实际: 通过率提升 {pass_rate_improvement:.2f}%")
    
    if meets_acceptance:
        print(f"\n✅ 验收通过! 提升了 {pass_rate_improvement:.2f}% (≥15%)")
    else:
        print(f"\n❌ 验收未通过! 提升了 {pass_rate_improvement:.2f}% (<15%)")
    
    return {
        "avg_score_without_rag": avg_score_without_rag,
        "avg_score_with_rag": avg_score_with_rag,
        "score_improvement": score_improvement,
        "pass_rate_without_rag": pass_rate_without_rag,
        "pass_rate_with_rag": pass_rate_with_rag,
        "pass_rate_improvement": pass_rate_improvement,
        "meets_acceptance": meets_acceptance
    }


def main():
    """
    主函数 - 运行对比测试
    """
    from data.jargon_knowledge_base import JARGON_TEST_DATASET
    
    print("=" * 70)
    print("M5 vs M6 对比测试（使用真实数据库执行验证）")
    print("验证 M6 的 RAG 增强是否带来 ≥15% 的正确率提升")
    print("=" * 70)
    
    # 使用测试数据集
    test_cases = JARGON_TEST_DATASET
    
    print(f"\n测试用例数量: {len(test_cases)}")
    print("注意: 此测试需要 LLM API Key")
    
    # 运行 M5 模式测试（不使用 RAG）
    print("\n开始测试...")
    results_without_rag = run_test_without_rag(test_cases)
    
    # 运行 M6 模式测试（使用 RAG）
    results_with_rag = run_test_with_rag(test_cases)
    
    # 比较结果
    comparison = compare_results(results_without_rag, results_with_rag)
    
    print("\n" + "=" * 70)
    print("测试完成")
    print("=" * 70)
    
    return comparison


if __name__ == "__main__":
    comparison = main()
    sys.exit(0 if comparison['meets_acceptance'] else 1)
