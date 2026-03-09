"""
Runtime Context
统一运行时上下文

整合所有状态：
- state_summary: 游戏状态
- screenshot: 截图数据
- action_history: 动作历史
- chat_context: 弹幕上下文
- vote_state: 投票状态
- gift_context: 礼物上下文
- active模式
- active_mode: 当前_rules: 活跃规则
- active_tasks: 活跃任务
- runtime_flags: 运行时标志
"""

import time
from dataclasses import dataclass, field
from typing import Optional, Any


@dataclass
class RuntimeFlags:
    """运行时标志"""
    debug_mode: bool = False
    dry_run: bool = False
    recording_enabled: bool = True
    auto_recovery: bool = True


@dataclass
class ActionRecord:
    """动作记录"""
    action: str
    reason: str
    source: str  # ai, local, chat, vote
    confidence: float = 1.0
    timestamp: float = field(default_factory=time.time)
    frame: int = 0


@dataclass
class RuntimeContext:
    """
    统一运行时上下文
    
    这是所有模块交互的核心数据结构
    """
    # 基础信息
    session_id: str = ""
    frame_number: int = 0
    timestamp: float = field(default_factory=time.time)
    
    # 游戏状态 (from StateProvider)
    state_summary: dict = field(default_factory=dict)
    
    # 截图 (from ScreenshotProvider)
    screenshot_base64: str = ""
    screenshot_hash: str = ""
    
    # 动作历史
    action_history: list[ActionRecord] = field(default_factory=list)
    last_action: Optional[ActionRecord] = None
    
    # 弹幕上下文 (from ChatProvider)
    chat_context: dict = field(default_factory=dict)
    recent_messages: list = field(default_factory=list)
    
    # 投票状态 (from VoteProvider)
    vote_active: bool = False
    vote_title: str = ""
    vote_options: list = field(default_factory=list)
    vote_counts: dict = field(default_factory=dict)
    vote_deadline: float = 0
    
    # 礼物上下文 (from GiftProvider)
    gift_context: dict = field(default_factory=dict)
    
    # AI 模式与规则
    active_mode: dict = field(default_factory=dict)
    active_rules: list = field(default_factory=list)
    active_tasks: list = field(default_factory=list)
    
    # 运行时标志
    flags: RuntimeFlags = field(default_factory=RuntimeFlags)
    
    # 上一帧决策结果
    last_decision_action: str = ""
    last_decision_reason: str = ""
    last_decision_confidence: float = 0.0
    
    # 扩展字段
    extra: dict = field(default_factory=dict)
    
    # ============ 便捷方法 ============
    
    def get_last_actions(self, count: int = 5) -> list[ActionRecord]:
        """获取最近 N 个动作"""
        return self.action_history[-count:] if self.action_history else []
    
    def get_game_state(self) -> str:
        """获取游戏状态"""
        return self.state_summary.get("game_state", "unknown")
    
    def is_battle(self) -> bool:
        """是否在战斗"""
        return self.state_summary.get("is_battle", False)
    
    def is_menu(self) -> bool:
        """是否在菜单"""
        return self.state_summary.get("is_menu", False)
    
    def is_overworld(self) -> bool:
        """是否在户外"""
        return self.state_summary.get("is_overworld", False)
    
    def get_chat_activity(self) -> float:
        """获取弹幕活跃度"""
        return self.chat_context.get("activity_level", 0.0)
    
    def has_clear_command(self) -> bool:
        """是否有明确命令"""
        return self.chat_context.get("has_clear_command", False)
    
    def to_dict(self) -> dict:
        """转换为字典 (用于日志)"""
        return {
            "session_id": self.session_id,
            "frame_number": self.frame_number,
            "timestamp": self.timestamp,
            "state_summary": self.state_summary,
            "screenshot_hash": self.screenshot_hash,
            "last_action": {
                "action": self.last_action.action,
                "reason": self.last_action.reason,
                "source": self.last_action.source,
            } if self.last_action else None,
            "vote_active": self.vote_active,
            "vote_title": self.vote_title,
            "vote_counts": self.vote_counts,
            "active_mode": self.active_mode,
            "active_rules": self.active_rules,
            "active_tasks": self.active_tasks,
            "last_decision": {
                "action": self.last_decision_action,
                "reason": self.last_decision_reason,
                "confidence": self.last_decision_confidence,
            },
        }


class AgentContext:
    """
    Agent 上下文
    
    比 RuntimeContext 更高层的抽象，用于 AI 决策
    """
    
    def __init__(self, runtime: RuntimeContext):
        self.runtime = runtime
    
    @property
    def mode(self) -> str:
        return self.runtime.active_mode.get("mode", "auto")
    
    @property
    def chat_weight(self) -> float:
        return self.runtime.active_mode.get("chat_weight", 0.4)
    
    @property
    def vote_frequency(self) -> float:
        return self.runtime.active_mode.get("vote_frequency", 0.5)
    
    @property
    def aggression(self) -> float:
        return self.runtime.active_mode.get("aggression", 0.5)
    
    @property
    def risk_tolerance(self) -> float:
        return self.runtime.active_mode.get("risk_tolerance", 0.5)
    
    def should_listen_to_chat(self) -> bool:
        """是否应该听取弹幕"""
        if self.mode == "chat_listen":
            return True
        if self.mode == "aggressive":
            return False
        # auto 模式根据活跃度
        return self.runtime.has_clear_command() and self.runtime.get_chat_activity() > 0.2
    
    def should_trigger_vote(self) -> bool:
        """是否应该触发投票"""
        base_threshold = 0.5
        adjusted = base_threshold * (1 - self.vote_frequency)
        return self.runtime.get_chat_activity() > adjusted
    
    def get_task_priority(self, task_type: str) -> float:
        """获取任务优先级"""
        for task in self.runtime.active_tasks:
            if task.get("name") == task_type:
                return task.get("priority", 5) / 10.0
        return 0.0
    
    def has_rule(self, rule_type: str) -> bool:
        """是否有特定规则"""
        return any(r.get("rule_type") == rule_type for r in self.runtime.active_rules)
