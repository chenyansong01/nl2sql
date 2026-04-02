"""
NL2SQL Report Generator

评测报告生成器，负责生成可视化的 HTML 评测报告。
"""
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional


class ReportGenerator:
    """评测报告生成器"""
    
    def __init__(self, results_file: str = None):
        """
        初始化报告生成器
        
        Args:
            results_file: 评测结果文件路径
        """
        self.results_file = results_file
        self.report_data = None
        
    def load_results(self, results_file: str = None) -> Dict[str, Any]:
        """
        加载评测结果
        
        Args:
            results_file: 评测结果文件路径
            
        Returns:
            评测结果字典
        """
        file_path = results_file or self.results_file
        
        if not file_path:
            raise ValueError("No results file specified")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            self.report_data = json.load(f)
        
        return self.report_data
    
    def generate_html_report(self, output_file: str = None) -> str:
        """
        生成 HTML 报告
        
        Args:
            output_file: 输出文件路径
            
        Returns:
            HTML 报告内容
        """
        if not self.report_data:
            raise ValueError("No report data loaded")
        
        html = self._build_html_report()
        
        if output_file:
            output_path = Path(output_file)
        else:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_path = Path(self.results_file).parent / f"report_{timestamp}.html"
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html)
        
        return str(output_path)
    
    def _build_html_report(self) -> str:
        """构建 HTML 报告内容"""
        metrics = self.report_data.get('metrics', {})
        stage_success = self.report_data.get('stage_success', {})
        category_stats = self.report_data.get('category_stats', {})
        difficulty_stats = self.report_data.get('difficulty_stats', {})
        total_cases = self.report_data.get('total_cases', 0)
        timestamp = self.report_data.get('timestamp', '')
        
        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>NL2SQL 评测报告</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; background: #f5f5f5; color: #333; line-height: 1.6; }}
        .container {{ max-width: 1200px; margin: 0 auto; padding: 20px; }}
        .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 40px 20px; border-radius: 10px; margin-bottom: 30px; text-align: center; }}
        .header h1 {{ font-size: 2.5em; margin-bottom: 10px; }}
        .header p {{ opacity: 0.9; }}
        .metrics-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px; margin-bottom: 30px; }}
        .metric-card {{ background: white; padding: 25px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        .metric-card h3 {{ color: #667eea; font-size: 0.9em; text-transform: uppercase; margin-bottom: 10px; }}
        .metric-value {{ font-size: 2.5em; font-weight: bold; color: #333; }}
        .metric-label {{ color: #666; font-size: 0.9em; margin-top: 5px; }}
        .section {{ background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); margin-bottom: 30px; }}
        .section h2 {{ color: #667eea; margin-bottom: 20px; padding-bottom: 10px; border-bottom: 2px solid #667eea; }}
        .bar-chart {{ margin: 20px 0; }}
        .bar {{ background: linear-gradient(90deg, #667eea, #764ba2); height: 30px; border-radius: 5px; margin-bottom: 10px; display: flex; align-items: center; justify-content: flex-end; padding-right: 10px; color: white; font-weight: bold; transition: width 0.5s ease; }}
        .bar-label {{ display: flex; justify-content: space-between; margin-bottom: 5px; font-size: 0.9em; }}
        .stage-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; }}
        .stage-item {{ padding: 15px; background: #f8f9fa; border-radius: 8px; }}
        .stage-name {{ font-weight: bold; margin-bottom: 5px; }}
        .stage-bar {{ background: #e9ecef; height: 20px; border-radius: 10px; overflow: hidden; }}
        .stage-fill {{ height: 100%; background: linear-gradient(90deg, #28a745, #20c997); transition: width 0.5s ease; }}
        .category-table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
        .category-table th, .category-table td {{ padding: 12px; text-align: left; border-bottom: 1px solid #e9ecef; }}
        .category-table th {{ background: #f8f9fa; font-weight: 600; color: #667eea; }}
        .category-table tr:hover {{ background: #f8f9fa; }}
        .badge {{ display: inline-block; padding: 4px 12px; border-radius: 20px; font-size: 0.85em; font-weight: 600; }}
        .badge-easy {{ background: #d4edda; color: #155724; }}
        .badge-medium {{ background: #fff3cd; color: #856404; }}
        .badge-hard {{ background: #f8d7da; color: #721c24; }}
        .suggestion-box {{ background: #fff3cd; border-left: 4px solid #ffc107; padding: 20px; margin-top: 20px; border-radius: 5px; }}
        .suggestion-box h4 {{ color: #856404; margin-bottom: 10px; }}
        .suggestion-box ul {{ margin-left: 20px; color: #856404; }}
        .footer {{ text-align: center; padding: 20px; color: #666; font-size: 0.9em; }}
        @media (max-width: 768px) {{ .metrics-grid {{ grid-template-columns: 1fr; }} }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 NL2SQL 评测报告</h1>
            <p>生成时间：{timestamp}</p>
            <p>测试用例总数：{total_cases}</p>
        </div>
        
        <div class="metrics-grid">
            <div class="metric-card">
                <h3>SQL 精确匹配率</h3>
                <div class="metric-value">{metrics.get('sql_exact_match', 0):.1%}</div>
                <div class="metric-label">生成的 SQL 与期望 SQL 完全匹配的比例</div>
            </div>
            <div class="metric-card">
                <h3>执行准确率</h3>
                <div class="metric-value">{metrics.get('execution_accuracy', 0):.1%}</div>
                <div class="metric-label">SQL 成功执行的比例</div>
            </div>
            <div class="metric-card">
                <h3>结果准确率</h3>
                <div class="metric-value">{metrics.get('result_accuracy', 0):.1%}</div>
                <div class="metric-label">执行结果与期望结果的一致性</div>
            </div>
            <div class="metric-card">
                <h3>表匹配准确率</h3>
                <div class="metric-value">{metrics.get('table_accuracy', 0):.1%}</div>
                <div class="metric-label">使用的表名与期望表名的匹配率</div>
            </div>
            <div class="metric-card">
                <h3>平均执行时间</h3>
                <div class="metric-value">{metrics.get('avg_execution_time', 0):.2f}s</div>
                <div class="metric-label">每个查询的平均处理时间</div>
            </div>
        </div>
        
        <div class="section">
            <h2>📈 阶段成功率</h2>
            <div class="stage-grid">
"""
        
        # 添加阶段成功率
        stage_names = {
            'schema_ingested': 'Schema 感知',
            'rag_enriched': 'RAG 增强',
            'dialog_clarified': '对话澄清',
            'join_optimized': 'JOIN 优化',
            'sql_validated': 'SQL 验证',
            'security_passed': '安全检查',
            'sql_executed': 'SQL 执行',
            'answer_generated': '答案生成'
        }
        
        for stage, success_rate in stage_success.items():
            stage_name = stage_names.get(stage, stage)
            fill_percent = min(100, success_rate * 100)
            html += f"""
                <div class="stage-item">
                    <div class="stage-name">{stage_name}</div>
                    <div class="stage-bar">
                        <div class="stage-fill" style="width: {fill_percent:.1f}%"></div>
                    </div>
                    <div style="text-align: right; margin-top: 5px; font-size: 0.9em; color: #666;">{success_rate:.1%}</div>
                </div>
"""
        
        html += """
            </div>
        </div>
        
        <div class="section">
            <h2>📊 分类性能分析</h2>
            <table class="category-table">
                <thead>
                    <tr>
                        <th>查询类别</th>
                        <th>测试用例数</th>
                        <th>成功数</th>
                        <th>成功率</th>
                    </tr>
                </thead>
                <tbody>
"""
        
        # 添加分类统计
        category_names = {
            'simple_select': '简单查询',
            'aggregation': '聚合查询',
            'group_aggregation': '分组聚合',
            'join': '表连接',
            'complex_join': '复杂连接',
            'left_join': '左连接',
            'having_clause': 'HAVING 子句',
            'date_filter': '日期过滤',
            'date_filter_aggregation': '日期聚合',
            'ordering_limit': '排序限制',
            'text_filter': '文本过滤',
            'subquery': '子查询',
            'join_aggregation': '连接聚合'
        }
        
        for category, stats in category_stats.items():
            category_name = category_names.get(category, category)
            success_rate = stats['success'] / stats['total'] if stats['total'] > 0 else 0
            html += f"""
                    <tr>
                        <td>{category_name}</td>
                        <td>{stats['total']}</td>
                        <td>{stats['success']}</td>
                        <td>
                            <div class="bar" style="width: {min(100, success_rate * 100):.1f}%; background: linear-gradient(90deg, {'#28a745' if success_rate >= 0.8 else '#ffc107' if success_rate >= 0.6 else '#dc3545'});">
                                {success_rate:.1%}
                            </div>
                        </td>
                    </tr>
"""
        
        html += """
                </tbody>
            </table>
        </div>
        
        <div class="section">
            <h2>🎯 难度分析</h2>
            <div class="bar-chart">
"""
        
        # 添加难度分析
        difficulty_names = {
            'easy': '简单',
            'medium': '中等',
            'hard': '困难'
        }
        
        for difficulty, stats in difficulty_stats.items():
            diff_name = difficulty_names.get(difficulty, difficulty)
            success_rate = stats.get('success_rate', 0)
            avg_time = stats.get('avg_time', 0)
            badge_class = f"badge-{difficulty}"
            
            html += f"""
                <div class="bar-label">
                    <span><span class="badge {badge_class}">{diff_name}</span></span>
                    <span>成功率：{success_rate:.1%} | 平均时间：{avg_time:.2f}s</span>
                </div>
                <div class="bar" style="width: {min(100, success_rate * 100):.1f}%;">
                    {success_rate:.1%}
                </div>
"""
        
        # 生成改进建议
        suggestions = self._generate_suggestions(stage_success, category_stats, difficulty_stats)
        
        if suggestions:
            html += """
            </div>
        </div>
        
        <div class="section">
            <h2>💡 改进建议</h2>
            <div class="suggestion-box">
                <h4>基于评测结果的分析建议：</h4>
                <ul>
"""
            for suggestion in suggestions:
                html += f"<li>{suggestion}</li>\n"
            
            html += """
                </ul>
            </div>
"""
        
        html += f"""
        </div>
        
        <div class="footer">
            <p>NL2SQL 评测系统 | 生成于 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
    </div>
</body>
</html>
"""
        
        return html
    
    def _generate_suggestions(self, stage_success: Dict[str, float], 
                             category_stats: Dict[str, Dict], 
                             difficulty_stats: Dict[str, Dict]) -> list:
        """
        生成改进建议
        
        Args:
            stage_success: 阶段成功率
            category_stats: 分类统计
            difficulty_stats: 难度统计
            
        Returns:
            建议列表
        """
        suggestions = []
        
        # 阶段改进建议
        stage_names = {
            'schema_ingested': 'Schema 感知',
            'rag_enriched': 'RAG 增强',
            'sql_validated': 'SQL 验证',
            'sql_executed': 'SQL 执行',
            'answer_generated': '答案生成'
        }
        
        for stage, success_rate in stage_success.items():
            if success_rate < 0.8:
                stage_name = stage_names.get(stage, stage)
                priority = "高优先级" if success_rate < 0.6 else "中优先级"
                suggestion = self._get_stage_suggestion(stage, success_rate)
                suggestions.append(f"{stage_name} ({success_rate:.1%}, {priority}): {suggestion}")
        
        # 分类改进建议
        category_names = {
            'complex_join': '复杂 JOIN 查询',
            'having_clause': 'HAVING 子句',
            'subquery': '子查询',
            'join_aggregation': 'JOIN 聚合查询'
        }
        
        for category, stats in category_stats.items():
            success_rate = stats['success'] / stats['total'] if stats['total'] > 0 else 0
            if success_rate < 0.7 and category in category_names:
                category_name = category_names.get(category)
                suggestions.append(f"{category_name} 成功率较低 ({success_rate:.1%})，建议增加相关训练数据或优化提示词模板")
        
        # 难度改进建议
        for difficulty, stats in difficulty_stats.items():
            success_rate = stats.get('success_rate', 0)
            if success_rate < 0.7:
                diff_name = {'easy': '简单', 'medium': '中等', 'hard': '困难'}.get(difficulty, difficulty)
                suggestions.append(f"{diff_name}难度题目需要加强 (成功率 {success_rate:.1%})")
        
        return suggestions
    
    def _get_stage_suggestion(self, stage: str, success_rate: float) -> str:
        """
        获取特定阶段的改进建议
        
        Args:
            stage: 阶段名称
            success_rate: 成功率
            
        Returns:
            改进建议
        """
        suggestions = {
            'schema_ingested': '检查 Schema 抽取逻辑，确保所有表结构信息都被正确加载',
            'rag_enriched': '优化 RAG 检索策略，提高相关术语和模板的召回率',
            'dialog_clarified': '改进模糊问题识别，增加澄清问题的针对性',
            'join_optimized': '增强多表 JOIN 路径规划，优化联结顺序',
            'sql_validated': '加强 SQL 校验规则，提高语法和语义检查的准确性',
            'security_passed': '审查安全策略，确保合法查询不被误拦截',
            'sql_executed': '优化 SQL 执行逻辑，处理边界情况和异常',
            'answer_generated': '提升答案生成质量，增强自然语言解释的可读性'
        }
        
        return suggestions.get(stage, '需要进一步分析该阶段的问题')


def main():
    """命令行入口"""
    import argparse
    
    parser = argparse.ArgumentParser(description='NL2SQL Report Generator')
    parser.add_argument('--input', type=str, required=True, help='评测结果文件路径')
    parser.add_argument('--output', type=str, default=None, help='HTML 报告输出路径')
    
    args = parser.parse_args()
    
    generator = ReportGenerator(results_file=args.input)
    generator.load_results()
    
    output_path = generator.generate_html_report(output_file=args.output)
    
    print(f"HTML report generated: {output_path}")


if __name__ == "__main__":
    main()
