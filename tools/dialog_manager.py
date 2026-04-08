"""
对话管理器 - M7 多轮对话状态管理
"""
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))


class DialogManager:
    """
    对话管理器，用于跟踪多轮对话状态
    """
    
    def __init__(self):
        self.dialog_history: List[Dict[str, Any]] = []
        self.clarification_history: List[Dict[str, Any]] = []
        self.current_round: int = 0
        self.max_rounds: int = 5
        
    def add_dialog_turn(self, user_input: str, system_response: str, clarification_type: Optional[str] = None):
        """
        添加一轮对话
        
        Args:
            user_input: 用户输入
            system_response: 系统响应
            clarification_type: 澄清类型（time/context/aggregation/filter/complex）
        """
        self.dialog_history.append({
            "round": self.current_round,
            "user_input": user_input,
            "system_response": system_response,
            "clarification_type": clarification_type,
            "timestamp": datetime.now().isoformat()
        })
        self.current_round += 1
        
    def add_clarification(self, question: str, options: List[str], clarification_type: str):
        """
        添加澄清问题
        
        Args:
            question: 澄清问题
            options: 选项列表
            clarification_type: 澄清类型
        """
        self.clarification_history.append({
            "round": self.current_round,
            "question": question,
            "options": options,
            "clarification_type": clarification_type,
            "timestamp": datetime.now().isoformat()
        })
        
    def get_context_summary(self) -> str:
        """
        获取对话上下文摘要
        
        Returns:
            对话历史的文本摘要
        """
        if not self.dialog_history:
            return ""
        
        summary_parts = []
        for turn in self.dialog_history[-3:]:  # 只取最近 3 轮
            summary_parts.append(f"用户: {turn['user_input']}")
            if turn.get('clarification_type'):
                summary_parts.append(f"系统澄清: {turn['clarification_type']}")
        
        return "\n".join(summary_parts)
        
    def should_continue_dialog(self) -> bool:
        """
        判断是否应该继续对话
        
        Returns:
            True 如果应该继续，False 如果应该结束
        """
        if self.current_round >= self.max_rounds:
            return False
        
        # 检查最后一轮是否有澄清
        if self.clarification_history:
            last_clarification = self.clarification_history[-1]
            # 如果最后一轮是澄清，但用户没有明确回应，则继续
            if self.current_round - last_clarification['round'] <= 2:
                return True
        
        return False
        
    def reset(self):
        """
        重置对话状态
        """
        self.dialog_history = []
        self.clarification_history = []
        self.current_round = 0
        
    def get_full_context(self) -> Dict[str, Any]:
        """
        获取完整的对话上下文
        
        Returns:
            包含对话历史和澄清历史的字典
        """
        return {
            "dialog_history": self.dialog_history,
            "clarification_history": self.clarification_history,
            "current_round": self.current_round,
            "context_summary": self.get_context_summary()
        }
