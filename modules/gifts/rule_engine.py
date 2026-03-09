"""
Gift Rule Engine
礼物规则引擎

接收礼物事件并转换为标准化影响：
1. 临时模式切换
2. 长期规则追加
3. 未来任务追加

NOT: 直接输出底层按键
"""

import time
import uuid
from dataclasses import dataclass, field
from typing import Optional, Callable
from enum import Enum


class GiftEffectType(Enum):
    """礼物效果类型"""
    MODE_SWITCH = "mode_switch"       # 临时模式切换
    RULE_ADD = "rule_add"            # 长期规则追加
    TASK_ADD = "task_add"            # 未来任务追加


@dataclass
class GiftEvent:
    """礼物事件"""
    gift_id: str
    gift_name: str           # 礼物名称
    gift_type: str           # 礼物类型 (star, coin, etc.)
    sender: str              # 送礼人
    value: int              # 礼物价值
    timestamp: float = field(default_factory=time.time)
    
    # 平台信息 (可选)
    platform: str = "unknown"


@dataclass
class GiftEffect:
    """礼物效果"""
    effect_type: GiftEffectType
    target: str             # 目标 (mode name, rule type, task type)
    value: any              # 效果值
    duration: float = 0     # 持续时间 (秒), 0=永久
    priority: int = 0       # 优先级
    reason: str = ""        # 原因描述
    
    # 元数据
    source_gift: str = ""   # 来源礼物
    created_at: float = field(default_factory=time.time)
    expires_at: Optional[float] = None
    
    def __post_init__(self):
        if self.duration > 0 and self.expires_at is None:
            self.expires_at = self.created_at + self.duration


class GiftRuleEngine:
    """
    礼物规则引擎
    
    将礼物事件转换为标准化影响
    """
    
    # 默认礼物规则配置
    DEFAULT_RULES = {
        # 礼物名 -> (效果类型, 目标, 持续时间, 优先级)
        "star": (GiftEffectType.MODE_SWITCH, "aggressive", 60, 10),
        "heart": (GiftEffectType.MODE_SWITCH, "conservative", 60, 5),
        "fire": (GiftEffectType.MODE_SWITCH, "chaotic", 30, 15),
        
        # 礼物价值 (coin) -> 规则/任务
        "coin_100": (GiftEffectType.RULE_ADD, "explore_priority", 300, 1),
        "coin_500": (GiftEffectType.RULE_ADD, "catch_priority", 600, 2),
        "coin_1000": (GiftEffectType.TASK_ADD, "catch_rare", 0, 5),
    }
    
    def __init__(self):
        self._rules = {}  # gift_name -> rule config
        
        # 回调
        self._on_effect: Optional[Callable] = None
        
        # 加载默认规则
        self._load_default_rules()
    
    def _load_default_rules(self):
        """加载默认规则"""
        # 基础模式切换
        self.register_rule("star", GiftEffectType.MODE_SWITCH, "aggressive", 60, 10, "攻击模式")
        self.register_rule("heart", GiftEffectType.MODE_SWITCH, "conservative", 60, 5, "保守模式")
        self.register_rule("fire", GiftEffectType.MODE_SWITCH, "chaotic", 30, 15, "混乱模式")
        
        # 价值礼物
        self.register_rule("gift_10", GiftEffectType.TASK_ADD, "explore_next", 120, 1, "探索任务")
        self.register_rule("gift_50", GiftEffectType.TASK_ADD, "catch_any", 300, 2, "捕捉任务")
        self.register_rule("gift_100", GiftEffectType.TASK_ADD, "catch_rare", 0, 5, "稀有捕捉")
    
    def register_rule(
        self,
        gift_name: str,
        effect_type: GiftEffectType,
        target: str,
        duration: float,
        priority: int,
        reason: str = "",
    ):
        """注册礼物规则"""
        self._rules[gift_name] = {
            "effect_type": effect_type,
            "target": target,
            "duration": duration,
            "priority": priority,
            "reason": reason,
        }
    
    def process_gift(self, event: GiftEvent) -> Optional[GiftEffect]:
        """
        处理礼物事件
        
        Args:
            event: 礼物事件
            
        Returns:
            GiftEffect 或 None
        """
        # 查找规则
        gift_name = event.gift_name.lower()
        
        # 精确匹配
        if gift_name in self._rules:
            rule = self._rules[gift_name]
        else:
            # 按前缀匹配
            rule = None
            for name, r in self._rules.items():
                if gift_name.startswith(name):
                    rule = r
                    break
            
            if not rule:
                print(f"[Gift] No rule for: {gift_name}")
                return None
        
        # 创建效果
        effect = GiftEffect(
            effect_type=rule["effect_type"],
            target=rule["target"],
            value=event.value,
            duration=rule["duration"],
            priority=rule["priority"],
            reason=rule.get("reason", f"{event.gift_name} from {event.sender}"),
            source_gift=event.gift_name,
        )
        
        print(f"[Gift] Processed: {event.gift_name} -> {effect.effect_type.value}:{effect.target}")
        
        # 触发回调
        if self._on_effect:
            self._on_effect(effect)
        
        return effect
    
    def on_effect(self, callback: Callable[[GiftEffect], None]):
        """设置效果回调"""
        self._on_effect = callback


# 全局实例
_gift_engine = GiftRuleEngine()


def get_gift_engine() -> GiftRuleEngine:
    return _gift_engine
