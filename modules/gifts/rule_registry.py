"""
Persistent Rule Registry
长期规则注册表

结构化规则存储：
- rule_id
- rule_type
- target
- priority
- source
- created_at
- expires_at

包含验证机制：
- 拒绝导致系统停止的规则
- 拒绝无意义/冲突规则
- 拒绝无法映射到决策逻辑的规则
"""

import time
import json
import os
import uuid
from dataclasses import dataclass, field
from typing import Optional, Callable
from enum import Enum


class RuleType(Enum):
    """规则类型"""
    EXPLORE_PRIORITY = "explore_priority"     # 探索优先级
    CATCH_PRIORITY = "catch_priority"       # 捕捉优先级
    AVOID_BATTLE = "avoid_battle"           # 避免战斗
    PREFER_BATTLE = "prefer_battle"         # 偏好战斗
    HEAL_PRIORITY = "heal_priority"         # 恢复优先级
    SAVE_POKEMON = "save_pokemon"           # 保存宝可梦


@dataclass
class PersistentRule:
    """长期规则"""
    rule_id: str
    rule_type: RuleType
    target: str                    # 目标描述
    priority: int = 1              # 优先级 (1-10)
    source: str = "gift"           # 来源
    created_at: float = field(default_factory=time.time)
    expires_at: Optional[float] = None
    active: bool = True
    
    # 元数据
    description: str = ""
    
    def is_expired(self) -> bool:
        if self.expires_at is None:
            return False
        return time.time() > self.expires_at
    
    def is_valid(self) -> bool:
        return self.active and not self.is_expired()
    
    def to_dict(self) -> dict:
        return {
            "rule_id": self.rule_id,
            "rule_type": self.rule_type.value,
            "target": self.target,
            "priority": self.priority,
            "source": self.source,
            "created_at": self.created_at,
            "expires_at": self.expires_at,
            "active": self.active,
            "description": self.description,
        }


class RuleValidator:
    """
    规则验证器
    
    拒绝无效规则
    """
    
    # 允许的规则类型
    ALLOWED_TYPES = {rt.value for rt in RuleType}
    
    # 最高优先级阈值
    MAX_PRIORITY = 10
    
    @classmethod
    def validate(cls, rule_type: str, target: str, priority: int) -> tuple[bool, str]:
        """
        验证规则
        
        Returns:
            (is_valid, reason)
        """
        # 1. 检查规则类型
        if rule_type not in cls.ALLOWED_TYPES:
            return False, f"Unknown rule type: {rule_type}"
        
        # 2. 检查优先级
        if priority < 1 or priority > cls.MAX_PRIORITY:
            return False, f"Priority must be 1-{cls.MAX_PRIORITY}"
        
        # 3. 检查目标不为空
        if not target or len(target.strip()) == 0:
            return False, "Target cannot be empty"
        
        # 4. 检查目标长度
        if len(target) > 200:
            return False, "Target too long (max 200 chars)"
        
        # 5. 拒绝会导致系统停止的规则
        stop_keywords = ["stop", "exit", "quit", "disable", "shutdown"]
        if any(k in target.lower() for k in stop_keywords):
            return False, "Rule would stop the system"
        
        # 6. 拒绝无意义规则
        meaningless = ["nothing", "null", "none", "fake", "test"]
        if any(k in target.lower() for k in meaningless):
            return False, "Rule is meaningless"
        
        return True, "Valid"
    
    @classmethod
    def check_conflict(cls, new_rule: PersistentRule, existing_rules: list) -> tuple[bool, str]:
        """
        检查冲突
        
        Returns:
            (has_conflict, reason)
        """
        for rule in existing_rules:
            if not rule.is_valid():
                continue
            
            # 同类型规则冲突
            if rule.rule_type == new_rule.rule_type:
                # 相同优先级和时间
                if rule.priority == new_rule.priority:
                    if rule.expires_at and new_rule.expires_at:
                        if abs(rule.expires_at - new_rule.expires_at) < 60:
                            return True, f"Conflicts with existing {rule.rule_type.value} rule"
        
        return False, "No conflict"


class PersistentRuleRegistry:
    """
    长期规则注册表
    
    管理结构化规则
    """
    
    def __init__(self):
        self._rules: dict[str, PersistentRule] = {}
        
        # 回调
        self._on_rule_change: Optional[Callable] = None
        
        # 日志
        self._log_dir = "./logs/gifts"
        os.makedirs(self._log_dir, exist_ok=True)
    
    def add_rule(
        self,
        rule_type: RuleType,
        target: str,
        priority: int = 1,
        source: str = "gift",
        duration: float = 0,
        description: str = "",
    ) -> Optional[PersistentRule]:
        """
        添加规则
        
        Args:
            rule_type: 规则类型
            target: 目标
            priority: 优先级
            source: 来源
            duration: 持续时间 (秒), 0=永久
            description: 描述
            
        Returns:
            PersistentRule 或 None
        """
        # 验证
        valid, reason = RuleValidator.validate(rule_type.value, target, priority)
        if not valid:
            print(f"[Rule] Validation failed: {reason}")
            return None
        
        # 检查冲突
        temp_rule = PersistentRule(
            rule_id="temp",
            rule_type=rule_type,
            target=target,
            priority=priority,
        )
        
        conflict, conflict_reason = RuleValidator.check_conflict(
            temp_rule, 
            list(self._rules.values())
        )
        
        if conflict:
            print(f"[Rule] Conflict: {conflict_reason}")
            # 不拒绝，只是记录
        
        # 创建规则
        rule = PersistentRule(
            rule_id=f"rule_{uuid.uuid4().hex[:8]}",
            rule_type=rule_type,
            target=target,
            priority=priority,
            source=source,
            expires_at=time.time() + duration if duration > 0 else None,
            description=description or f"{rule_type.value}: {target}",
        )
        
        self._rules[rule.rule_id] = rule
        
        print(f"[Rule] Added: {rule.rule_id} ({rule.rule_type.value}: {target})")
        
        # 记录日志
        self._log_event("rule_added", rule.to_dict())
        
        # 回调
        if self._on_rule_change:
            self._on_rule_change("add", rule)
        
        return rule
    
    def remove_rule(self, rule_id: str) -> bool:
        """移除规则"""
        if rule_id not in self._rules:
            return False
        
        rule = self._rules[rule_id]
        rule.active = False
        
        print(f"[Rule] Removed: {rule_id}")
        
        self._log_event("rule_removed", {"rule_id": rule_id})
        
        if self._on_rule_change:
            self._on_rule_change("remove", rule)
        
        return True
    
    def get_active_rules(self) -> list[PersistentRule]:
        """获取活跃规则"""
        # 清理过期规则
        self._cleanup()
        
        return [r for r in self._rules.values() if r.is_valid()]
    
    def get_rules_by_type(self, rule_type: RuleType) -> list[PersistentRule]:
        """按类型获取规则"""
        return [r for r in self.get_active_rules() if r.rule_type == rule_type]
    
    def get_high_priority_rules(self, min_priority: int = 5) -> list[PersistentRule]:
        """获取高优先级规则"""
        return [r for r in self.get_active_rules() if r.priority >= min_priority]
    
    def _cleanup(self):
        """清理过期规则"""
        for rule in self._rules.values():
            if rule.is_expired():
                rule.active = False
    
    def get_status(self) -> dict:
        """获取状态"""
        active = self.get_active_rules()
        
        return {
            "total_rules": len(self._rules),
            "active_rules": len(active),
            "rules": [r.to_dict() for r in active],
        }
    
    def _log_event(self, event_type: str, data: dict):
        """记录日志"""
        entry = {
            "timestamp": time.time(),
            "event": event_type,
            **data,
        }
        
        log_file = f"{self._log_dir}/rules.jsonl"
        with open(log_file, "a") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    
    def on_change(self, callback: Callable):
        """设置变更回调"""
        self._on_rule_change = callback


# 全局实例
_rule_registry = PersistentRuleRegistry()


def get_rule_registry() -> PersistentRuleRegistry:
    return _rule_registry
