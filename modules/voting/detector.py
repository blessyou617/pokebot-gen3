"""
Critical Decision Detector
关键节点检测器

检测何时需要发起投票：
- Overworld 多方向选择
- 是否捕捉宝可梦
- 学习技能替换
- AI 置信度低
- Chat 活跃度高且意见分散
"""

from dataclasses import dataclass
from typing import Optional


class CriticalTriggerType:
    """触发类型"""
    OVERWORLD_MULTI_DIR = "overworld_multi_dir"      # 多方向探索
    CATCH_DECISION = "catch_decision"                # 捕捉决策
    SKILL_REPLACE = "skill_replace"                  # 技能替换
    LOW_CONFIDENCE = "low_confidence"                # 置信度低
    CHAT_SPLIT = "chat_split"                        # 弹幕意见分散


@dataclass
class CriticalContext:
    """关键决策上下文"""
    trigger_type: str
    scene: str
    
    # 额外信息
    directions: Optional[list] = None          # 可选方向
    pokemon: Optional[str] = None              # 宝可梦信息
    confidence: float = 1.0                    # AI 置信度
    chat_suggestions: Optional[dict] = None    # 弹幕建议分布
    
    def to_dict(self) -> dict:
        return {
            "trigger_type": self.trigger_type,
            "scene": self.scene,
            "directions": self.directions,
            "pokemon": self.pokemon,
            "confidence": self.confidence,
            "chat_suggestions": self.chat_suggestions,
        }


class CriticalDecisionDetector:
    """
    关键决策检测器
    
    检测是否需要进行投票
    """
    
    def __init__(self):
        # 配置
        self.confidence_threshold = 0.5    # 置信度阈值
        self.chat_split_threshold = 0.4    # 弹幕分散阈值
        
        # 状态
        self._last_trigger_time = 0
        self._cooldown = 30.0               # 触发冷却 (秒)
    
    def should_trigger_vote(
        self,
        state_summary: dict,
        chat_context: dict,
        ai_confidence: float = 1.0,
        last_action: str = "",
    ) -> Optional[CriticalContext]:
        """
        判断是否应该触发投票
        
        Returns:
            CriticalContext 或 None
        """
        import time
        
        # 冷却检查
        if time.time() - self._last_trigger_time < self._cooldown:
            return None
        
        # 1. 检查 Overworld 多方向
        ctx = self._check_overworld_multi_dir(state_summary, chat_context)
        if ctx:
            self._last_trigger_time = time.time()
            return ctx
        
        # 2. 检查捕捉决策
        ctx = self._check_catch_decision(state_summary)
        if ctx:
            self._last_trigger_time = time.time()
            return ctx
        
        # 3. 检查技能替换 (预留)
        ctx = self._check_skill_replace(state_summary)
        if ctx:
            self._last_trigger_time = time.time()
            return ctx
        
        # 4. 检查 AI 置信度低
        ctx = self._check_low_confidence(state_summary, ai_confidence)
        if ctx:
            self._last_trigger_time = time.time()
            return ctx
        
        # 5. 检查弹幕分散
        ctx = self._check_chat_split(chat_context)
        if ctx:
            self._last_trigger_time = time.time()
            return ctx
        
        return None
    
    def _check_overworld_multi_dir(self, state: dict, chat: dict) -> Optional[CriticalContext]:
        """检查 Overworld 多方向选择"""
        if not state.get("is_overworld"):
            return None
        
        # 检测到路口/选择点
        if state.get("at_crossroad"):
            return CriticalContext(
                trigger_type=CriticalTriggerType.OVERWORLD_MULTI_DIR,
                scene="overworld",
                directions=["UP", "DOWN", "LEFT", "RIGHT"],
            )
        
        # 弹幕建议分散
        suggestions = chat.get("main_directions", [])
        if len(suggestions) >= 2:
            return CriticalContext(
                trigger_type=CriticalTriggerType.OVERWORLD_MULTI_DIR,
                scene="overworld",
                directions=["UP", "DOWN", "LEFT", "RIGHT"],
                chat_suggestions=suggestions,
            )
        
        return None
    
    def _check_catch_decision(self, state: dict) -> Optional[CriticalContext]:
        """检查捕捉决策"""
        if state.get("is_catch_scene"):
            pokemon = state.get("target_pokemon", "Unknown")
            return CriticalContext(
                trigger_type=CriticalTriggerType.CATCH_DECISION,
                scene="catch",
                pokemon=pokemon,
            )
        return None
    
    def _check_skill_replace(self, state: dict) -> Optional[CriticalContext]:
        """检查技能替换 (预留接口)"""
        if state.get("is_skill_replace"):
            return CriticalContext(
                trigger_type=CriticalTriggerType.SKILL_REPLACE,
                scene="skill_menu",
            )
        return None
    
    def _check_low_confidence(self, state: dict, confidence: float) -> Optional[CriticalContext]:
        """检查 AI 置信度低"""
        if confidence < self.confidence_threshold:
            return CriticalContext(
                trigger_type=CriticalTriggerType.LOW_CONFIDENCE,
                scene=state.get("game_state", "unknown"),
                confidence=confidence,
            )
        return None
    
    def _check_chat_split(self, chat: dict) -> Optional[CriticalContext]:
        """检查弹幕分散"""
        if not chat:
            return None
        
        suggestions = chat.get("frequent_suggestions", [])
        if len(suggestions) >= 2:
            # 计算分散度
            counts = [s[1] for s in suggestions]
            total = sum(counts)
            if total > 0:
                # 简单分散度：最大占比 < 60%
                max_ratio = max(counts) / total
                if max_ratio < (1 - self.chat_split_threshold):
                    return CriticalContext(
                        trigger_type=CriticalTriggerType.CHAT_SPLIT,
                        scene=chat.get("current_scene", "unknown"),
                        chat_suggestions=dict(suggestions),
                    )
        return None


# 全局实例
_critical_detector = CriticalDecisionDetector()


def get_critical_detector() -> CriticalDecisionDetector:
    return _critical_detector
