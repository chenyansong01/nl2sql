#!/usr/bin/env python
"""
对比评测结果
"""
import json
import glob
from pathlib import Path

# 找到最新的评测结果
result_files = sorted(glob.glob('/workspace/eval/results_*.json'))
if not result_files:
    print("未找到评测结果文件")
    exit(1)

# 读取最新的结果
latest_file = result_files[-1]
with open(latest_file, 'r', encoding='utf-8') as f:
    latest_results = json.load(f)

print("="*70)
print("评测结果对比分析")
print("="*70)
print(f"\n最新评测文件：{latest_file}")
print(f"评测时间：{latest_results.get('timestamp', 'N/A')}")
print(f"测试用例数：{latest_results.get('total_cases', 0)}")

print("\n" + "="*70)
print("核心指标")
print("="*70)

metrics = latest_results.get('metrics', {})
print(f"\nSQL 精确匹配率：{metrics.get('sql_exact_match', 0):.1%}")
print(f"执行准确率：{metrics.get('execution_accuracy', 0):.1%}")
print(f"结果准确率：{metrics.get('result_accuracy', 0):.1%}")
print(f"表匹配准确率：{metrics.get('table_accuracy', 0):.1%}")
print(f"平均执行时间：{metrics.get('avg_execution_time', 0):.2f}s")

print("\n" + "="*70)
print("阶段成功率")
print("="*70)

stage_success = latest_results.get('stage_success', {})
for stage, rate in stage_success.items():
    status = "✅" if rate >= 0.9 else "⚠️" if rate >= 0.7 else "❌"
    print(f"{status} {stage}: {rate:.1%}")

print("\n" + "="*70)
print("分类性能")
print("="*70)

category_stats = latest_results.get('category_stats', {})
for category, stats in category_stats.items():
    success_rate = stats['success'] / stats['total'] if stats['total'] > 0 else 0
    status = "✅" if success_rate >= 0.9 else "⚠️" if success_rate >= 0.7 else "❌"
    print(f"{status} {category}: {success_rate:.1%} ({stats['success']}/{stats['total']})")

print("\n" + "="*70)
print("难度分析")
print("="*70)

difficulty_stats = latest_results.get('difficulty_stats', {})
for difficulty, stats in difficulty_stats.items():
    success_rate = stats.get('success_rate', 0)
    avg_time = stats.get('avg_time', 0)
    status = "✅" if success_rate >= 0.9 else "⚠️" if success_rate >= 0.7 else "❌"
    print(f"{status} {difficulty}: 成功率 {success_rate:.1%}, 平均时间 {avg_time:.2f}s")

print("\n" + "="*70)
print("详细用例分析")
print("="*70)

results = latest_results.get('results', [])
for i, result in enumerate(results, 1):
    sql_match = result.get('sql_exact_match', False)
    exec_ok = result.get('execution_ok', False)
    table_match = result.get('table_match', 0)
    
    status = "✅" if sql_match and exec_ok else "⚠️" if exec_ok else "❌"
    
    print(f"\n{i}. {result.get('question', 'N/A')[:50]}...")
    print(f"   {status} SQL 匹配：{sql_match}, 执行：{exec_ok}, 表匹配：{table_match:.1%}")
    
    if not sql_match:
        print(f"   期望：{result.get('expected_sql', 'N/A')[:80]}")
        print(f"   生成：{result.get('candidate_sql', 'N/A')[:80]}")

print("\n" + "="*70)
print("改进建议")
print("="*70)

# 分析薄弱环节
weak_categories = []
for category, stats in category_stats.items():
    success_rate = stats['success'] / stats['total'] if stats['total'] > 0 else 0
    if success_rate < 0.8:
        weak_categories.append((category, success_rate))

if weak_categories:
    print("\n需要改进的查询类别:")
    for category, rate in sorted(weak_categories, key=lambda x: x[1]):
        print(f"  - {category}: {rate:.1%}")
else:
    print("\n✅ 所有查询类别表现良好!")

# 阶段薄弱环节
weak_stages = []
for stage, rate in stage_success.items():
    if rate < 0.9:
        weak_stages.append((stage, rate))

if weak_stages:
    print("\n需要改进的处理阶段:")
    for stage, rate in sorted(weak_stages, key=lambda x: x[1]):
        print(f"  - {stage}: {rate:.1%}")
else:
    print("\n✅ 所有处理阶段表现优秀!")

print("\n" + "="*70)
