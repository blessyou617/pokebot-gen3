"""
Chat Context Aggregator
弹幕上下文聚合器

功能：
- 汇总最近 N 秒的弹幕
- 生成标准化摘要
- 计算活跃度
- 提取高频建议
"""

import time
from dataclasses import dataclass, field
from typing import Optional
from collections import Counter, defaultdict

from modules.chat.adapter import ChatMessage, ChatSource


@dataclass
class ChatContext:
    """
    弹幕上下文摘要
    
    这是输入到 AI/Vision 决策层的标准格式
    """
    # 聚合信息
    total_messages: int = 0           # 总消息数
    unique_users: int = 0             # 独立用户数
    activity_level: float = 0.0       # 活跃度 0-1
    
    # 解析结果
    frequent_suggestions: list[tuple[str, int]] = field(default_factory=list)
    """高频建议 [(command, count)]"""
    
    main_directions: list[str] = field(default_factory=list)
    """主流方向 [up, down, left, right]"""
    
    catch_requests: int = 0           # 捕捉请求数量
    run_requests: int = 0            # 逃跑请求数量
    
    # 命令
    explicit_commands: list[str] = field(default_factory=list)
    """明确命令列表"""
    
    has_clear_command: bool = False   # 是否有明确命令
    
    # 情感
    sentiment: str = "neutral"        # 整体情感 positive/negative/neutral
    
    # 原始
    raw_messages: list[str] = field(default_factory=list)
    """原始消息样本"""
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "total_messages": self.total_messages,
            "unique_users": self.unique_users,
            "activity_level": self.activity_level,
            "frequent_suggestions": self.frequent_suggestions,
            "main_directions": self.main_directions,
            "catch_requests": self.catch_requests,
            "run_requests": self.run_requests,
            "explicit_commands": self.explicit_commands,
            "has_clear_command": self.has_clear_command,
            "sentiment": self.sentiment,
        }
    
    def get_weight(self) -> float:
        """
        获取上下文权重
        
        活跃度越高，权重越大
        """
        if self.has_clear_command:
            return 1.0
        if self.activity_level > 0.5:
            return 0.7
        if self.activity_level > 0.2:
            return 0.4
        return 0.1  # 默认低权重


class ChatContextAggregator:
    """
    弹幕上下文聚合器
    
    使用方法：
    1. 定期调用 add_message() 添加弹幕
    2. 调用 get_context() 获取当前上下文
    """
    
    def __init__(self, window_seconds: float = 10.0):
        self.window_seconds = window_seconds
        
        # 消息缓存
        self._messages: list[ChatMessage] = []
        
        # 统计
        self._last_aggregate_time = 0
        self._cached_context: Optional[ChatContext] = None
    
    def add_message(self, msg: ChatMessage):
        """添加弹幕消息"""
        self._messages.append(msg)
        self._cached_context = None  # invalidate cache
        
        # 清理过期消息
        self._cleanup()
    
    def _cleanup(self):
        """清理过期消息"""
        now = time.time()
        cutoff = now - self.window_seconds
        
        self._messages = [
            m for m in self._messages 
            if m.timestamp > cutoff
        ]
    
    def get_context(self, force: bool = False) -> ChatContext:
        """
        获取当前上下文
        
        Args:
            force: 强制重新计算
            
        Returns:
            ChatContext 摘要
        """
        # 缓存检查
        if not force and self._cached_context:
            return self._cached_context
        
        self._cached_context = self._aggregate()
        return self._cached_context
    
    def _aggregate(self) -> ChatContext:
        """聚合消息"""
        if not self._messages:
            return ChatContext()
        
        ctx = ChatContext()
        ctx.total_messages = len(self._messages)
        
        # 独立用户
        ctx.unique_users = len(set(m.username for m in self._messages))
        
        # 活跃度 (每5秒一条算 1.0)
        now = time.time()
        recent_count = sum(1 for m in self._messages if now - m.timestamp < 5)
        ctx.activity_level = min(1.0, recent_count / 5.0)
        
        # 解析命令
        commands = []
        directions = []
        positive_count = 0
        negative_count = 0
        
        for msg in self._messages:
            # 命令
            if msg.is_command and msg.command:
                commands.append(msg.command)
                
                # 方向
                if msg.command in {"up", "down", "left", "right"}:
                    directions.append(msg.command)
                
                # 捕捉/逃跑
                if msg.command == "catch":
                    ctx.catch_requests += 1
                elif msg.command == "run":
                    ctx.run_requests += 1
            
            # 情感 (简单关键词)
            positive_words = {"加油", "好", "厉害", "帅", "棒", "强", "赞", "牛"}
            negative_words = {"跑", "垃圾", "烂", "废物", "滚"}
            
            msg_lower = msg.message.lower()
            if any(w in msg_lower for w in positive_words):
                positive_count += 1
            if any(w in msg_lower for w in negative_words):
                negative_count += 1
            
            # 原始样本
            if len(ctx.raw_messages) < 5:
                ctx.raw_messages.append(f"{msg.username}: {msg.message}")
        
        # 统计
        if commands:
            ctx.frequent_suggestions = Counter(commands).most_common(3)
            ctx.explicit_commands = list(set(commands))
            ctx.has_clear_command = len(set(commands)) <= 2  # 集中度高
        
        if directions:
            ctx.main_directions = [d for d, _ in Counter(directions).most_common(2)]
        
        # 情感
        if positive_count > negative_count + 2:
            ctx.sentiment = "positive"
        elif negative_count > positive_count + 2:
            ctx.sentiment = "negative"
        else:
            ctx.sentiment = "neutral"
        
        return ctx
    
    def get_context_with_priority(self) -> tuple[ChatContext, float]:
        """
        获取上下文及优先级
        
        Returns:
            (ChatContext, priority)
        """
        ctx = self.get_context()
        
        # 计算优先级
        priority = 0.0
        
        # 有明确命令 -> 高优先级
        if ctx.has_clear_command:
            priority = 0.8
        
        # 活跃度高 -> 提高权重
        if ctx.activity_level > 0.5:
            priority += 0.2 * ctx.activity_level
        
        # 捕捉/逃跑请求
        if ctx.catch_requests > 0 or ctx.run_requests > 0:
            priority += 0.3
        
        return ctx, min(1.0, priority)
    
    def clear(self):
        """清空上下文"""
        self._messages.clear()
        self._cached_context = None


# 全局实例
_chat_aggregator = ChatContextAggregator(window_seconds=10.0)


def get_chat_aggregator() -> ChatContextAggregator:
    return _chat_aggregator
