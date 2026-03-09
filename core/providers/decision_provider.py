"""
Real Decision Provider
真实决策提供者

包装现有 vision/decision 能力
"""

from typing import Optional
from core.interfaces import DecisionProvider
from core.context import RuntimeContext


class RealDecisionProvider(DecisionProvider):
    """
    真实决策提供者
    
    使用 modules.vision.decision.VisionDecisionEngine
    """
    
    def __init__(self):
        from modules.vision import get_vision_engine, MockVisionDecider
        
        self.engine = get_vision_engine()
        self.engine.enable()
        
        # 使用 mock 决策器（可以替换为真实 API）
        self.engine.set_decider(MockVisionDecider())
        
        # 默认配置
        self._mode = "auto"
    
    def is_ready(self) -> bool:
        return self.engine.is_enabled()
    
    def set_mode(self, mode: str):
        """设置 AI 模式"""
        self._mode = mode
    
    def decide(self, context: RuntimeContext) -> Optional[dict]:
        """
        做出决策
        
        Args:
            context: RuntimeContext
            
        Returns:
            {"action": "...", "reason": "...", "confidence": 0.0-1.0, "source": "..."}
        """
        try:
            # 构建决策请求
            from modules.vision import DecisionRequest
            
            request = DecisionRequest(
                screenshot_base64=context.screenshot_base64,
                state_summary=context.state_summary,
                action_history=[
                    {"action": r.action, "reason": r.reason}
                    for r in context.action_history[-5:]
                ],
                chat_context=context.chat_context,
                ai_mode=context.active_mode.get("mode", self._mode),
                frame_number=context.frame_number,
            )
            
            # 获取决策
            decision = self.engine.get_decision(request)
            
            if decision is None:
                return None
            
            return {
                "action": decision.action,
                "reason": decision.reason,
                "confidence": decision.confidence,
                "source": getattr(decision, 'source', 'ai'),
            }
            
        except Exception as e:
            print(f"[DecisionProvider] Error: {e}")
            return None


# 全局实例
_decision_provider = RealDecisionProvider()


def get_decision_provider() -> RealDecisionProvider:
    return _decision_provider
