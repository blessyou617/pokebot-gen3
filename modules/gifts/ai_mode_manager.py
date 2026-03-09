"""
AI Mode Manager
AI 模式管理器

支持模式：
- conservative: 保守模式，优先安全
- aggressive: 攻击模式，优先战斗
- chaotic: 混乱模式，随机决策
- chat_listen: 听从弹幕
- auto: 自动模式 (默认)

特性：
- 持续时间
- 优先级
- 过期恢复
- 日志记录
"""

import time
import json
import os
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class AIMode(Enum):
    """AI 模式"""
    CONSERVATIVE = "conservative"   # 保守
    AGGRESSIVE = "aggressive"       # 攻击
    CHAOTIC = "chaotic"            # 混乱
    CHAT_LISTEN = "chat_listen"    # 听从弹幕
    AUTO = "auto"                  # 自动 (默认)


@dataclass
class ModeState:
    """模式状态"""
    mode: AIMode
    priority: int          # 优先级 (数值越大越高)
    source: str            # 来源 (gift/vote/manual/default)
    created_at: float
    expires_at: Optional[float] = None
    
    def is_expired(self) -> bool:
        if self.expires_at is None:
            return False
        return time.time() > self.expires_at
    
    def to_dict(self) -> dict:
        return {
            "mode": self.mode.value,
            "priority": self.priority,
            "source": self.source,
            "created_at": self.created_at,
            "expires_at": self.expires_at,
        }


class AIModeManager:
    """
    AI 模式管理器
    
    管理 AI 决策模式，支持临时切换和优先级
    """
    
    # 默认模式
    DEFAULT_MODE = AIMode.AUTO
    DEFAULT_PRIORITY = 0
    
    def __init__(self):
        # 当前模式栈
        self._mode_stack: list[ModeState] = []
        
        # 日志
        self._log_dir = "./logs/gifts"
        os.makedirs(self._log_dir, exist_ok=True)
        
        # 初始化默认模式
        self._push_mode(AIMode.AUTO, 0, "default")
    
    @property
    def current_mode(self) -> AIMode:
        """获取当前模式"""
        # 清理过期模式
        self._cleanup()
        
        if not self._mode_stack:
            return self.DEFAULT_MODE
        
        # 返回最高优先级
        return self._mode_stack[-1].mode
    
    @property
    def current_priority(self) -> int:
        """获取当前优先级"""
        self._cleanup()
        if not self._mode_stack:
            return self.DEFAULT_PRIORITY
        return self._mode_stack[-1].priority
    
    @property
    def current_source(self) -> str:
        """获取当前模式来源"""
        self._cleanup()
        if not self._mode_stack:
            return "default"
        return self._mode_stack[-1].source
    
    def set_mode(
        self,
        mode: AIMode,
        priority: int = 5,
        duration: float = 0,
        source: str = "manual",
    ) -> bool:
        """
        设置模式
        
        Args:
            mode: AI 模式
            priority: 优先级
            duration: 持续时间 (秒), 0=永久
            source: 来源
            
        Returns:
            是否成功
        """
        # 验证模式
        if isinstance(mode, str):
            try:
                mode = AIMode(mode)
            except ValueError:
                print(f"[Mode] Invalid mode: {mode}")
                return False
        
        # 创建状态
        state = ModeState(
            mode=mode,
            priority=priority,
            source=source,
            created_at=time.time(),
            expires_at=time.time() + duration if duration > 0 else None,
        )
        
        # 压入栈
        self._mode_stack.append(state)
        
        print(f"[Mode] Set: {mode.value} (priority={priority}, duration={duration}s, source={source})")
        
        # 记录日志
        self._log_event("mode_set", state.to_dict())
        
        return True
    
    def _push_mode(self, mode: AIMode, priority: int, source: str):
        """内部：压入模式"""
        state = ModeState(
            mode=mode,
            priority=priority,
            source=source,
            created_at=time.time(),
        )
        self._mode_stack.append(state)
    
    def clear_mode(self, source: str = "manual") -> bool:
        """
        清除当前模式，恢复默认
        
        Returns:
            是否成功清除
        """
        if len(self._mode_stack) <= 1:
            return False
        
        # 移除最高优先级模式
        removed = self._mode_stack.pop()
        
        print(f"[Mode] Cleared: {removed.mode.value} (was from {removed.source})")
        
        self._log_event("mode_cleared", {
            "removed_mode": removed.mode.value,
            "removed_source": removed.source,
            "current_mode": self.current_mode.value,
        })
        
        return True
    
    def force_mode(self, mode: AIMode, source: str = "gift"):
        """
        强制设置模式（清除所有临时模式）
        
        Args:
            mode: 目标模式
            source: 来源
        """
        # 保留默认模式
        self._mode_stack = [self._mode_stack[0]]
        
        # 设置新模式
        self.set_mode(mode, priority=10, source=source)
    
    def _cleanup(self):
        """清理过期模式"""
        before = len(self._mode_stack)
        
        self._mode_stack = [
            s for s in self._mode_stack
            if not s.is_expired()
        ]
        
        if len(self._mode_stack) == 0:
            # 恢复默认
            self._push_mode(self.DEFAULT_MODE, 0, "default")
        
        if len(self._mode_stack) != before:
            print(f"[Mode] Cleaned up {before - len(self._mode_stack)} expired modes")
    
    def get_status(self) -> dict:
        """获取模式状态"""
        self._cleanup()
        
        return {
            "current_mode": self.current_mode.value,
            "current_priority": self.current_priority,
            "current_source": self.current_source,
            "mode_stack": [s.to_dict() for s in self._mode_stack],
        }
    
    def get_mode_config(self) -> dict:
        """
        获取模式配置 (供决策层使用)
        
        返回标准化的模式配置
        """
        mode = self.current_mode
        
        # 模式 -> 配置映射
        configs = {
            AIMode.CONSERVATIVE: {
                "chat_weight": 0.3,
                "vote_frequency": 0.5,  # 更高投票频率
                "aggression": 0.2,
                "risk_tolerance": 0.2,
            },
            AIMode.AGGRESSIVE: {
                "chat_weight": 0.2,
                "vote_frequency": 0.8,
                "aggression": 0.9,
                "risk_tolerance": 0.8,
            },
            AIMode.CHAOTIC: {
                "chat_weight": 0.5,
                "vote_frequency": 0.3,
                "aggression": 0.5,
                "risk_tolerance": 0.9,
            },
            AIMode.CHAT_LISTEN: {
                "chat_weight": 0.9,
                "vote_frequency": 1.0,
                "aggression": 0.5,
                "risk_tolerance": 0.5,
            },
            AIMode.AUTO: {
                "chat_weight": 0.4,
                "vote_frequency": 0.5,
                "aggression": 0.5,
                "risk_tolerance": 0.5,
            },
        }
        
        return {
            "mode": mode.value,
            "source": self.current_source,
            "priority": self.current_priority,
            **configs.get(mode, configs[AIMode.AUTO])
        }
    
    def _log_event(self, event_type: str, data: dict):
        """记录日志"""
        entry = {
            "timestamp": time.time(),
            "event": event_type,
            **data,
        }
        
        log_file = f"{self._log_dir}/mode_changes.jsonl"
        with open(log_file, "a") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")


# 全局实例
_mode_manager = AIModeManager()


def get_ai_mode_manager() -> AIModeManager:
    return _mode_manager
