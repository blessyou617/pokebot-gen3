"""
Vote Candidate Generator
候选项生成器

根据当前场景生成有限的投票候选项
"""

from typing import Optional
from .detector import CriticalContext, CriticalTriggerType


class CandidateGenerator:
    """
    候选项生成器
    
    根据场景生成投票选项
    """
    
    # 场景 -> 选项映射
    SCENE_OPTIONS = {
        "overworld": [
            ("1", "↑ 上", "MOVE_UP"),
            ("2", "↓ 下", "MOVE_DOWN"),
            ("3", "← 左", "MOVE_LEFT"),
            ("4", "→ 右", "MOVE_RIGHT"),
        ],
        "battle": [
            ("1", "⚔️ 攻击", "PRESS_A"),
            ("2", "🏃 逃跑", "PRESS_B"),
        ],
        "catch": [
            ("1", "🎯 捕捉", "PRESS_A"),
            ("2", "🏃 逃跑", "PRESS_B"),
        ],
        "menu": [
            ("1", "✓ 确认", "PRESS_A"),
            ("2", "✕ 取消", "PRESS_B"),
        ],
        "shop": [
            ("1", "✓ 购买", "PRESS_A"),
            ("2", "✕ 离开", "PRESS_B"),
        ],
        "pc": [
            ("1", "✓ 确认", "PRESS_A"),
            ("2", "✕ 取消", "PRESS_B"),
        ],
    }
    
    @classmethod
    def generate_options(cls, context: CriticalContext) -> list:
        """
        根据关键决策上下文生成投票选项
        
        Args:
            context: CriticalContext
            
        Returns:
            [(id, label, action), ...]
        """
        trigger = context.trigger_type
        scene = context.scene
        
        # 根据触发类型选择场景
        if trigger == CriticalTriggerType.OVERWORLD_MULTI_DIR:
            return cls.SCENE_OPTIONS.get("overworld", cls._default_options())
        
        elif trigger == CriticalTriggerType.CATCH_DECISION:
            options = cls.SCENE_OPTIONS.get("catch", cls._default_options())
            # 添加宝可梦信息
            if context.pokemon:
                pokemon = context.pokemon
                options = [
                    (f"{opt[0]}", f"{opt[1]} {pokemon}", opt[2])
                    for opt in options
                ]
            return options
        
        elif trigger == CriticalTriggerType.SKILL_REPLACE:
            # 技能替换场景
            return [
                ("1", "✓ 学习新技能", "PRESS_A"),
                ("2", "✕ 不学习", "PRESS_B"),
            ]
        
        elif trigger == CriticalTriggerType.LOW_CONFIDENCE:
            # 置信度低，根据场景决定
            return cls.SCENE_OPTIONS.get(scene, cls._default_options())
        
        elif trigger == CriticalTriggerType.CHAT_SPLIT:
            # 弹幕分散，根据场景决定
            return cls.SCENE_OPTIONS.get(scene, cls._default_options())
        
        # 默认
        return cls._default_options()
    
    @classmethod
    def generate_vote_title(cls, context: CriticalContext) -> str:
        """生成投票标题"""
        trigger = context.trigger_type
        
        if trigger == CriticalTriggerType.OVERWORLD_MULTI_DIR:
            return "🌲 前面有分岔路，该往哪走？"
        
        elif trigger == CriticalTriggerType.CATCH_DECISION:
            pokemon = context.pokemon or "野生宝可梦"
            return f"🎯 要捕捉 {pokemon} 吗？"
        
        elif trigger == CriticalTriggerType.SKILL_REPLACE:
            return "⚡ 要学习新技能吗？"
        
        elif trigger == CriticalTriggerType.LOW_CONFIDENCE:
            return "🤔 AI 不确定，该怎么办？"
        
        elif trigger == CriticalTriggerType.CHAT_SPLIT:
            return "💬 大家意见不一致，快来投票！"
        
        return "🤔 做出你的选择！"
    
    @classmethod
    def _default_options(cls) -> list:
        """默认选项"""
        return [
            ("1", "✓ 确认", "PRESS_A"),
            ("2", "✕ 取消", "PRESS_B"),
        ]


# 投票选项类
from dataclasses import dataclass


@dataclass
class VoteCandidate:
    """投票候选人"""
    id: str
    label: str
    action: str
    description: str = ""


def create_vote_options(context: CriticalContext) -> list:
    """
    创建投票选项列表
    
    Returns:
        [VoteCandidate, ...]
    """
    options_data = CandidateGenerator.generate_options(context)
    
    candidates = []
    for opt_id, label, action in options_data:
        candidates.append(VoteCandidate(
            id=opt_id,
            label=label,
            action=action,
        ))
    
    return candidates
