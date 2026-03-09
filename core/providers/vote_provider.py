"""
Real Vote Provider
真实投票提供者

使用现有 voting 模块
"""

import time
from typing import Optional
from core.interfaces import VoteProvider
from core.context import RuntimeContext


class RealVoteProvider(VoteProvider):
    """
    真实投票提供者
    
    使用 modules.voting 模块
    """
    
    def __init__(self):
        from modules.voting import get_voting_integration
        
        self.integration = get_voting_integration()
        self.integration.enable()
        
        # 绑定弹幕投票处理
        self._last_username = ""
    
    def is_ready(self) -> bool:
        return self.integration.enabled
    
    def check_and_start_vote(self, context: RuntimeContext) -> bool:
        """
        检查并发起投票
        
        基于：
        - AI 置信度低
        - 弹幕活跃且分散
        - 进入关键场景
        """
        try:
            # 获取 AI 置信度
            confidence = context.last_decision_confidence
            
            # 检查是否需要发起投票
            return self.integration.check_and_start_vote(
                state_summary=context.state_summary,
                chat_context=context.chat_context,
                ai_confidence=confidence,
                last_action=context.last_decision_action,
            )
        except Exception as e:
            print(f"[VoteProvider] Check vote error: {e}")
            return False
    
    def process_vote(self, username: str, message: str) -> bool:
        """处理投票"""
        try:
            return self.integration.process_chat_vote(username, message)
        except Exception as e:
            print(f"[VoteProvider] Process vote error: {e}")
            return False
    
    def get_status(self) -> dict:
        """获取投票状态"""
        try:
            return self.integration.get_vote_status()
        except Exception as e:
            print(f"[VoteProvider] Status error: {e}")
            return {"voting_active": False}
    
    def get_result(self) -> Optional[dict]:
        """获取投票结果"""
        try:
            action, reason = self.integration.get_vote_result_action()
            if action:
                return {"action": action, "reason": reason}
            return None
        except:
            return None


# 全局实例
_vote_provider = RealVoteProvider()


def get_vote_provider() -> RealVoteProvider:
    return _vote_provider
