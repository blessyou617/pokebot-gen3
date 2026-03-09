"""
Voting System
投票系统

状态机：
- idle: 等待状态
- voting: 投票中
- closed: 投票结束
- applied: 结果已应用
"""

import time
import json
import os
from dataclasses import dataclass, field
from typing import Optional, Callable
from enum import Enum
from collections import Counter


class VoteState(Enum):
    """投票状态"""
    IDLE = "idle"
    VOTING = "voting"
    CLOSED = "closed"
    APPLIED = "applied"


@dataclass
class VoteOption:
    """投票选项"""
    id: str           # 1, 2, 3... 或方向
    label: str        # 显示名称
    action: str      # 对应动作
    description: str = ""  # 描述


@dataclass
class VoteResult:
    """投票结果"""
    option_id: str
    action: str
    votes: int
    total: int
    ratio: float


class VotingSystem:
    """
    投票系统
    
    使用方法：
    1. start_vote() - 开始投票
    2. collect_vote() - 收集投票
    3. close_vote() - 关闭投票
    4. get_result() - 获取结果
    """
    
    def __init__(self, vote_duration: float = 15.0):
        # 配置
        self.vote_duration = vote_duration  # 投票持续时间 (秒)
        
        # 状态
        self.state = VoteState.IDLE
        
        # 投票数据
        self.vote_id: Optional[str] = None
        self.title: str = ""
        self.options: list[VoteOption] = []
        self.votes: dict[str, set] = {}  # option_id -> set of usernames
        self.start_time: float = 0
        self.deadline: float = 0
        
        # 回调
        self._on_vote_start: Optional[Callable] = None
        self._on_vote_end: Optional[Callable] = None
        
        # 日志
        self._log_dir = "./logs/voting"
        os.makedirs(self._log_dir, exist_ok=True)
    
    # ============ 状态管理 ============
    
    def is_active(self) -> bool:
        """是否正在投票"""
        return self.state == VoteState.VOTING
    
    def get_status(self) -> dict:
        """获取投票状态 (供 overlay 使用)"""
        remaining = 0
        if self.state == VoteState.VOTING:
            remaining = max(0, self.deadline - time.time())
        
        return {
            "voting_active": self.state == VoteState.VOTING,
            "vote_id": self.vote_id,
            "vote_title": self.title,
            "vote_options": [
                {
                    "id": opt.id,
                    "label": opt.label,
                    "action": opt.action,
                    "count": len(self.votes.get(opt.id, set())),
                }
                for opt in self.options
            ],
            "vote_counts": {
                opt.id: len(self.votes.get(opt.id, set()))
                for opt in self.options
            },
            "vote_deadline": self.deadline,
            "vote_remaining": remaining,
            "winning_option": self._get_winning_option_id(),
        }
    
    # ============ 投票操作 ============
    
    def start_vote(
        self,
        vote_id: str,
        title: str,
        options: list[VoteOption],
    ) -> bool:
        """
        开始投票
        
        Args:
            vote_id: 投票ID
            title: 投票标题
            options: 投票选项
            
        Returns:
            是否成功
        """
        if self.state == VoteState.VOTING:
            print(f"[Vote] Already voting, cannot start new vote")
            return False
        
        self.vote_id = vote_id
        self.title = title
        self.options = options
        self.votes = {opt.id: set() for opt in options}
        self.start_time = time.time()
        self.deadline = self.start_time + self.vote_duration
        self.state = VoteState.VOTING
        
        print(f"[Vote] Started: {title}")
        print(f"[Vote] Options: {[opt.label for opt in options]}")
        
        # 回调
        if self._on_vote_start:
            self._on_vote_start(self.get_status())
        
        # 记录日志
        self._log_event("vote_started", {
            "vote_id": vote_id,
            "title": title,
            "options": [{"id": o.id, "label": o.label, "action": o.action} for o in options],
        })
        
        return True
    
    def collect_vote(self, username: str, option_id: str) -> bool:
        """
        收集投票
        
        简单去重策略：每用户最后一票生效
        
        Args:
            username: 用户名
            option_id: 选项ID
            
        Returns:
            是否成功
        """
        if self.state != VoteState.VOTING:
            return False
        
        # 检查时间
        if time.time() > self.deadline:
            self.close_vote()
            return False
        
        # 检查选项
        valid_ids = {opt.id for opt in self.options}
        if option_id not in valid_ids:
            print(f"[Vote] Invalid option: {option_id}")
            return False
        
        # 去重：移除该用户之前的投票
        for opt in self.options:
            self.votes[opt.id].discard(username)
        
        # 添加新投票
        self.votes[option_id].add(username)
        
        return True
    
    def close_vote(self) -> bool:
        """
        关闭投票
        
        Returns:
            是否成功
        """
        if self.state != VoteState.VOTING:
            return False
        
        self.state = VoteState.CLOSED
        
        result = self.get_result()
        
        print(f"[Vote] Closed: {result.option_id} won with {result.votes}/{result.total} votes")
        
        # 回调
        if self._on_vote_end:
            self._on_vote_end(self.get_status(), result)
        
        # 记录日志
        self._log_event("vote_closed", {
            "vote_id": self.vote_id,
            "result": {
                "option_id": result.option_id,
                "action": result.action,
                "votes": result.votes,
                "total": result.total,
                "ratio": result.ratio,
            }
        })
        
        return True
    
    def apply_result(self) -> Optional[VoteResult]:
        """
        应用投票结果
        
        Returns:
            VoteResult 或 None
        """
        if self.state != VoteState.CLOSED:
            return None
        
        result = self.get_result()
        self.state = VoteState.APPLIED
        
        print(f"[Vote] Applied: {result.action}")
        
        self._log_event("vote_applied", {
            "vote_id": self.vote_id,
            "action": result.action,
        })
        
        return result
    
    def reset(self):
        """重置投票系统"""
        self.state = VoteState.IDLE
        self.vote_id = None
        self.title = ""
        self.options = []
        self.votes = {}
    
    # ============ 结果查询 ============
    
    def get_result(self) -> Optional[VoteResult]:
        """获取投票结果"""
        if not self.options:
            return None
        
        # 统计
        counts = {opt.id: len(self.votes.get(opt.id, set())) for opt in self.options}
        total = sum(counts.values())
        
        if total == 0:
            # 无投票，返回默认
            first_opt = self.options[0]
            return VoteResult(
                option_id=first_opt.id,
                action=first_opt.action,
                votes=0,
                total=0,
                ratio=0.0
            )
        
        # 找出最高票
        max_votes = max(counts.values())
        winners = [opt for opt in self.options if counts[opt.id] == max_votes]
        
        # 简单处理：同票则选第一个
        winner = winners[0]
        
        return VoteResult(
            option_id=winner.id,
            action=winner.action,
            votes=max_votes,
            total=total,
            ratio=max_votes / total,
        )
    
    def _get_winning_option_id(self) -> Optional[str]:
        """获取当前领先的选项"""
        if self.state != VoteState.VOTING and self.state != VoteState.CLOSED:
            return None
        
        if not self.options:
            return None
        
        counts = {opt.id: len(self.votes.get(opt.id, set())) for opt in self.options}
        if not counts:
            return None
        
        return max(counts, key=counts.get)
    
    # ============ 回调 ============
    
    def on_vote_start(self, callback: Callable):
        """设置投票开始回调"""
        self._on_vote_start = callback
    
    def on_vote_end(self, callback: Callable):
        """设置投票结束回调"""
        self._on_vote_end = callback
    
    # ============ 日志 ============
    
    def _log_event(self, event_type: str, data: dict):
        """记录事件"""
        entry = {
            "timestamp": time.time(),
            "event": event_type,
            "vote_id": self.vote_id,
            **data,
        }
        
        log_file = f"{self._log_dir}/votes.jsonl"
        with open(log_file, "a") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")


# 全局实例
_voting_system = VotingSystem()


def get_voting_system() -> VotingSystem:
    return _voting_system
