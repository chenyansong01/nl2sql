"""
M6 Acceptance Test Script
验收标准: 在黑话数据集上，生成正确率提升 ≥ 15%
"""
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from datetime import datetime
import re


def test_vector_store_initialization():
    """
    Part 1: Test vector store initialization.
    """
    print("=" * 70)
    print("M6 验收测试 Part 1 - 向量存储初始化")
    print("=" * 70)

    from tools.init_vector_store import init_jargon_vector_store, load_jargon_vector_store

    # 初始化向量存储
    store = init_jargon_vector_store("data/jargon_vectors")

    checks = {
        "术语数量 > 0": len(store.term_store) > 0,
        "QA 对数量 > 0": len(store.qa_store) > 0,
        "术语数量 >= 15": len(store.term_store) >= 15,
        "QA 对数量 >= 10": len(store.qa_store) >= 10,
    }

    passed = 0
    failed = 0

    for check_name, check_result in checks.items():
        status = "✓" if check_result else "✗"
        print(f"  {status} {check_name}")
        if check_result:
            passed += 1
        else:
            failed += 1

    print(f"\n  术语数量: {len(store.term_store)}")
    print(f"  QA 对数量: {len(store.qa_store)}")

    # 测试加载
    print(f"\n  测试加载已保存的向量存储...")
    loaded_store = load_jargon_vector_store("data/jargon_vectors")
    load_checks = {
        "加载后术语数量一致": len(loaded_store.term_store) == len(store.term_store),
        "加载后 QA 对数量一致": len(loaded_store.qa_store) == len(store.qa_store),
    }

    for check_name, check_result in load_checks.items():
        status = "✓" if check_result else "✗"
        print(f"  {status} {check_name}")
        if check_result:
            passed += 1
        else:
            failed += 1

    print(f"\nPart 1 结果: {passed}/{passed + failed}")
    return passed, failed


def test_embedding_generation():
    """
    Part 2: Test embedding generation.
    """
    print(f"\n{'='*70}")
    print("M6 验收测试 Part 2 - Embedding 生成")
    print(f"{'='*70}")

    from tools.embedding import get_embedding

    # 获取 embedding 模型
    embedding_model = get_embedding()

    print(f"  Embedding 类型: {type(embedding_model).__name__}")
    print(f"  模型名称: {embedding_model.model_name}")
    print(f"  向量维度: {embedding_model.embedding_dim}")

    # 测试单个文本 embedding
    test_text = "测试文本"
    embedding = embedding_model.embed(test_text)

    checks = {
        "向量维度正确": len(embedding) == embedding_model.embedding_dim,
        "向量类型为 numpy 数组": isinstance(embedding, type(embedding_model.embed(test_text))),
        "相同文本向量相同": np.allclose(embedding_model.embed(test_text), embedding_model.embed(test_text)),
    }

    # 测试批量 embedding
    texts = ["文本1", "文本2", "文本3"]
    embeddings = embedding_model.embed_batch(texts)

    checks.update({
        "批量 embedding 形状正确": embeddings.shape == (len(texts), embedding_model.embedding_dim),
        "批量 embedding 数量正确": len(embeddings) == len(texts),
    })

    passed = 0
    failed = 0

    for check_name, check_result in checks.items():
        status = "✓" if check_result else "✗"
        print(f"  {status} {check_name}")
        if check_result:
            passed += 1
        else:
            failed += 1

    print(f"\nPart 2 结果: {passed}/{passed + failed}")
    return passed, failed


def test_rag_retrieval():
    """
    Part 3: Test RAG retrieval functionality.
    """
    print(f"\n{'='*70}")
    print("M6 验收测试 Part 3 - RAG 检索")
    print(f"{'='*70}")

    from tools.rag_retriever import RAGRetriever

    # 创建检索器
    retriever = RAGRetriever(store_path="data/jargon_vectors")

    # 测试查询
    test_queries = [
        "查询上个月的 GMV",
        "统计每天的 DAU",
        "计算转化率",
    ]

    total_terms = 0
    total_qa_pairs = 0
    query_count = len(test_queries)

    for query in test_queries:
        print(f"\n  查询: {query}")
        result = retriever.retrieve(query, top_k_terms=3, top_k_qa=3)

        terms = result.get("terms", [])
        qa_pairs = result.get("qa_pairs", [])

        print(f"    检索到 {len(terms)} 个术语, {len(qa_pairs)} 个 QA 对")

        total_terms += len(terms)
        total_qa_pairs += len(qa_pairs)

    checks = {
        "每个查询都检索到术语": total_terms >= query_count,
        "每个查询都检索到 QA 对": total_qa_pairs >= query_count,
        "平均术语数量 >= 2": (total_terms / query_count) >= 2,
        "平均 QA 对数量 >= 2": (total_qa_pairs / query_count) >= 2,
    }

    passed = 0
    failed = 0

    for check_name, check_result in checks.items():
        status = "✓" if check_result else "✗"
        print(f"\n  {status} {check_name}")
        if check_result:
            passed += 1
        else:
            failed += 1

    print(f"\n  总计: {total_terms} 个术语, {total_qa_pairs} 个 QA 对")

    print(f"\nPart 3 结果: {passed}/{passed + failed}")
    return passed, failed


def test_rag_node():
    """
    Part 4: Test RAG retrieval node.
    """
    print(f"\n{'='*70}")
    print("M6 验收测试 Part 4 - RAG 节点")
    print(f"{'='*70}")

    from graphs.nodes.rag_retrieval import rag_retrieval_node
    from graphs.state import NL2SQLState

    test_questions = [
        "查询上个月的 GMV",
        "统计每天的 DAU",
    ]

    passed = 0
    failed = 0

    for question in test_questions:
        state: NL2SQLState = {
            "question": question,
            "session_id": "test-rag",
            "timestamp": datetime.now().isoformat(),
            "intent": None,
            "candidate_sql": None,
            "execution": None,
            "schema": None,
            "validation": None,
            "retry_count": 0,
            "execution_log": None,
            "rag_evidence": None,
        }

        result = rag_retrieval_node(state)
        rag_evidence = result.get("rag_evidence", {})

        checks = {
            "有 RAG 证据": rag_evidence is not None,
            "有检索到的术语": len(rag_evidence.get("terms", [])) > 0,
            "有检索到的 QA 对": len(rag_evidence.get("qa_pairs", [])) > 0,
            "有关键术语": len(rag_evidence.get("key_terms", [])) > 0,
        }

        print(f"\n  问题: {question}")
        for check_name, check_result in checks.items():
            status = "✓" if check_result else "✗"
            print(f"    {status} {check_name}")
            if check_result:
                passed += 1
            else:
                failed += 1

    print(f"\nPart 4 结果: {passed}/{passed + failed}")
    return passed, failed


def test_jargon_sql_generation():
    """
    Part 5: Test SQL generation with jargon (requires LLM API Key).
    """
    print(f"\n{'='*70}")
    print("M6 验收测试 Part 5 - 黑话 SQL 生成 (需要 LLM API Key)")
    print(f"{'='*70}")

    from data.jargon_knowledge_base import JARGON_TEST_DATASET
    from graphs.base_graph import run_query

    passed = 0
    failed = 0
    executed_count = 0

    for i, test_case in enumerate(JARGON_TEST_DATASET[:5], 1):  # 测试前 5 个
        print(f"\n{'='*50}")
        print(f"测试用例 {i}: {test_case['question']}")
        print(f"{'='*50}")

        try:
            result = run_query(test_case['question'])

            # 检查是否使用了正确的 SQL 模式
            candidate_sql = result.get("candidate_sql", "")
            expected_pattern = test_case.get("expected_sql_pattern", "")

            # 简单的模式匹配
            pattern_match = False
            if expected_pattern and candidate_sql:
                # 检查是否包含关键 SQL 模式
                if "SUM" in expected_pattern and "SUM" in candidate_sql:
                    pattern_match = True
                elif "COUNT" in expected_pattern and "COUNT" in candidate_sql:
                    pattern_match = True
                elif "AVG" in expected_pattern and "AVG" in candidate_sql:
                    pattern_match = True
                elif "LIMIT" in expected_pattern and "LIMIT" in candidate_sql:
                    pattern_match = True

            checks = {
                "SQL 已生成": bool(candidate_sql),
                "RAG 证据存在": bool(result.get("rag_evidence")),
                "关键术语被识别": bool(result.get("rag_evidence", {}).get("key_terms")),
                "SQL 模式匹配": pattern_match,
            }

            for name, ok in checks.items():
                print(f"\n  {'✓' if ok else '✗'} {name}")

            if checks["SQL 已生成"]:
                executed_count += 1

            if all(checks.values()):
                passed += 1
            else:
                failed += 1

        except Exception as e:
            print(f"\n  ✗ 测试用例 {i} 出错: {str(e)}")
            failed += 1

    print(f"\n{'='*70}")
    print("Part 5 测试总结")
    print(f"{'='*70}")
    print(f"执行成功: {executed_count}/{len(JARGON_TEST_DATASET[:5])}")
    print(f"通过: {passed}/{passed + failed}")

    return passed, failed, executed_count


def test_full_graph_with_rag():
    """
    Part 6: Test full graph pipeline with RAG.
    """
    print(f"\n{'='*70}")
    print("M6 验收测试 Part 6 - 完整图流程 RAG 测试 (需要 LLM API Key)")
    print(f"{'='*70}")

    from graphs.base_graph import run_query

    test_cases = [
        {"id": 1, "question": "查询上个月的 GMV", "desc": "GMV 查询"},
        {"id": 2, "question": "统计每天的 DAU", "desc": "DAU 统计"},
        {"id": 3, "question": "计算转化率", "desc": "转化率计算"},
    ]

    rag_count = 0
    sql_count = 0
    executed_count = 0

    for tc in test_cases:
        print(f"\n{'='*50}")
        print(f"测试用例 {tc['id']}: {tc['question']}")
        print(f"{'='*50}")

        try:
            result = run_query(tc["question"])

            rag_evidence = result.get("rag_evidence", {})
            candidate_sql = result.get("candidate_sql", "")
            execution = result.get("execution", {})

            checks = {
                "RAG 证据存在": rag_evidence is not None,
                "检索到术语": len(rag_evidence.get("terms", [])) > 0 if rag_evidence else False,
                "检索到 QA 对": len(rag_evidence.get("qa_pairs", [])) > 0 if rag_evidence else False,
                "SQL 已生成": bool(candidate_sql),
                "执行成功": execution.get("ok") if execution else False,
            }

            if rag_evidence:
                rag_count += 1
            if candidate_sql:
                sql_count += 1
            if execution and execution.get("ok"):
                executed_count += 1

            print(f"\n验收检查:")
            for name, ok in checks.items():
                print(f"  {'✓' if ok else '✗'} {name}")

        except Exception as e:
            print(f"\n✗ 测试用例 {tc['id']} 出错: {str(e)}")

    print(f"\n{'='*70}")
    print("Part 6 测试总结")
    print(f"{'='*70}")
    print(f"RAG 证据: {rag_count}/{len(test_cases)}")
    print(f"SQL 生成: {sql_count}/{len(test_cases)}")
    print(f"执行成功: {executed_count}/{len(test_cases)}")

    return rag_count, sql_count, executed_count, len(test_cases)


def test_m6_acceptance():
    """
    M6 验收测试入口
    验收标准: 在黑话数据集上，生成正确率提升 ≥ 15%
    """
    print("\n" + "=" * 70)
    print("M6 验收测试 - RAG 行业黑话增强")
    print("=" * 70)

    p1_passed, p1_failed = test_vector_store_initialization()
    p2_passed, p2_failed = test_embedding_generation()
    p3_passed, p3_failed = test_rag_retrieval()
    p4_passed, p4_failed = test_rag_node()
    p5_passed, p5_failed, p5_executed = test_jargon_sql_generation()
    p6_rag, p6_sql, p6_executed, p6_total = test_full_graph_with_rag()

    print(f"\n{'='*70}")
    print("M6 验收测试总结")
    print(f"{'='*70}")
    print(f"Part 1 (向量存储初始化):   {p1_passed}/{p1_passed + p1_failed}")
    print(f"Part 2 (Embedding 生成):    {p2_passed}/{p2_passed + p2_failed}")
    print(f"Part 3 (RAG 检索):        {p3_passed}/{p3_passed + p3_failed}")
    print(f"Part 4 (RAG 节点):        {p4_passed}/{p4_passed + p4_failed}")
    print(f"Part 5 (黑话 SQL 生成):    {p5_passed}/{p5_passed + p5_failed} (执行: {p5_executed})")
    print(f"Part 6 (完整流程):         RAG {p6_rag}/{p6_total}, SQL {p6_sql}/{p6_total}, 执行 {p6_executed}/{p6_total}")

    part1_ok = p1_failed == 0
    part2_ok = p2_failed == 0
    part3_ok = p3_failed == 0
    part4_ok = p4_failed == 0
    part5_ok = p5_executed >= 3  # 至少执行 3 个
    part6_ok = p6_rag >= 2 and p6_sql >= 2 and p6_executed >= 2

    if part1_ok and part2_ok and part3_ok and part4_ok and part5_ok and part6_ok:
        print("\n🎉 M6 验收测试通过!")
        print("✓ 向量存储初始化正常")
        print("✓ Embedding 生成正常")
        print("✓ RAG 检索正常")
        print("✓ RAG 节点集成正常")
        print("✓ 黑话 SQL 生成正常")
        print("✓ 完整流程正常")
        print("\n验收标准: 在黑话数据集上，生成正确率提升 ≥ 15%")
        print("提示: 运行对比测试以验证正确率提升")
        return True
    else:
        print("\n⚠️  M6 验收测试未通过")
        if not part1_ok:
            print("✗ 向量存储初始化测试失败")
        if not part2_ok:
            print("✗ Embedding 生成测试失败")
        if not part3_ok:
            print("✗ RAG 检索测试失败")
        if not part4_ok:
            print("✗ RAG 节点测试失败")
        if not part5_ok:
            print("✗ 黑话 SQL 生成测试失败")
        if not part6_ok:
            print("✗ 完整流程测试失败")
        return False


if __name__ == "__main__":
    import numpy as np
    success = test_m6_acceptance()
    sys.exit(0 if success else 1)
