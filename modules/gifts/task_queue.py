"""
Task Queue
任务队列

高层目标队列，不是直接动作：
- 捕捉某只非神兽宝可梦
- 接下来优先探索
- 接下来优先恢复状态

状态：
- pending
- active
- completed
- failed
"""

import time
import json
import os
import uuid
from dataclasses import dataclass, field
from typing import Optional, Callable
from enum import Enum


class TaskStatus(Enum):
    """任务状态"""
    PENDING = "pending"     # 等待中
    ACTIVE = "active"       # 执行中
    COMPLETED = "completed"  # 已完成
    FAILED = "failed"       # 已失败


class TaskPriority(Enum):
    """任务优先级"""
    LOW = 1
    NORMAL = 5
    HIGH = 8
    URGENT = 10


@dataclass
class Task:
    """任务"""
    task_id: str
    name: str               # 任务名称
    description: str        # 描述
    target: str             # 目标 (pokemon name, location, etc.)
    
    status: TaskStatus = TaskStatus.PENDING
    priority: TaskPriority = TaskPriority.NORMAL
    
    source: str = "gift"   # 来源
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    
    # 进度
    progress: float = 0.0  # 0-1
    attempts: int = 0
    
    def start(self):
        """开始任务"""
        self.status = TaskStatus.ACTIVE
        self.started_at = time.time()
        self.attempts += 1
    
    def complete(self):
        """完成任务"""
        self.status = TaskStatus.COMPLETED
        self.completed_at = time.time()
        self.progress = 1.0
    
    def fail(self, reason: str = ""):
        """任务失败"""
        self.status = TaskStatus.FAILED
        self.completed_at = time.time()
        self.fail_reason = reason
    
    def is_expired(self, max_duration: float = 600) -> bool:
        """检查是否过期"""
        if self.started_at is None:
            return False
        return (time.time() - self.started_at) > max_duration
    
    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "name": self.name,
            "description": self.description,
            "target": self.target,
            "status": self.status.value,
            "priority": self.priority.value,
            "source": self.source,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "progress": self.progress,
            "attempts": self.attempts,
        }


class TaskQueue:
    """
    任务队列
    
    管理高层目标任务
    """
    
    def __init__(self):
        self._tasks: dict[str, Task] = {}
        
        # 回调
        self._on_task_change: Optional[Callable] = None
        
        # 日志
        self._log_dir = "./logs/gifts"
        os.makedirs(self._log_dir, exist_ok=True)
    
    def add_task(
        self,
        name: str,
        target: str,
        description: str = "",
        priority: TaskPriority = TaskPriority.NORMAL,
        source: str = "gift",
    ) -> Task:
        """
        添加任务
        
        Args:
            name: 任务名称
            target: 目标
            description: 描述
            priority: 优先级
            source: 来源
            
        Returns:
            Task
        """
        task = Task(
            task_id=f"task_{uuid.uuid4().hex[:8]}",
            name=name,
            description=description or f"Task: {name}",
            target=target,
            priority=priority,
            source=source,
        )
        
        self._tasks[task.task_id] = task
        
        print(f"[Task] Added: {task.task_id} ({name}: {target})")
        
        # 记录日志
        self._log_event("task_added", task.to_dict())
        
        # 回调
        if self._on_task_change:
            self._on_task_change("add", task)
        
        return task
    
    def get_task(self, task_id: str) -> Optional[Task]:
        """获取任务"""
        return self._tasks.get(task_id)
    
    def get_pending_tasks(self) -> list[Task]:
        """获取等待中的任务"""
        return sorted(
            [t for t in self._tasks.values() if t.status == TaskStatus.PENDING],
            key=lambda x: x.priority.value,
            reverse=True,
        )
    
    def get_active_task(self) -> Optional[Task]:
        """获取当前活跃任务"""
        active = [t for t in self._tasks.values() if t.status == TaskStatus.ACTIVE]
        return active[0] if active else None
    
    def start_next_task(self) -> Optional[Task]:
        """开始下一个任务"""
        pending = self.get_pending_tasks()
        
        if not pending:
            return None
        
        task = pending[0]
        task.start()
        
        print(f"[Task] Started: {task.task_id} ({task.name})")
        
        self._log_event("task_started", task.to_dict())
        
        if self._on_task_change:
            self._on_task_change("start", task)
        
        return task
    
    def complete_task(self, task_id: str) -> bool:
        """完成任务"""
        task = self._tasks.get(task_id)
        
        if not task or task.status != TaskStatus.ACTIVE:
            return False
        
        task.complete()
        
        print(f"[Task] Completed: {task_id}")
        
        self._log_event("task_completed", task.to_dict())
        
        if self._on_task_change:
            self._on_task_change("complete", task)
        
        return True
    
    def fail_task(self, task_id: str, reason: str = "") -> bool:
        """任务失败"""
        task = self._tasks.get(task_id)
        
        if not task or task.status != TaskStatus.ACTIVE:
            return False
        
        task.fail(reason)
        
        print(f"[Task] Failed: {task_id} ({reason})")
        
        self._log_event("task_failed", task.to_dict())
        
        if self._on_task_change:
            self._on_task_change("fail", task)
        
        return True
    
    def cancel_task(self, task_id: str) -> bool:
        """取消任务"""
        task = self._tasks.get(task_id)
        
        if not task:
            return False
        
        if task.status == TaskStatus.COMPLETED or task.status == TaskStatus.FAILED:
            return False
        
        task.status = TaskStatus.FAILED
        task.completed_at = time.time()
        
        print(f"[Task] Cancelled: {task_id}")
        
        self._log_event("task_cancelled", task.to_dict())
        
        return True
    
    def get_status(self) -> dict:
        """获取状态"""
        return {
            "total": len(self._tasks),
            "pending": len([t for t in self._tasks.values() if t.status == TaskStatus.PENDING]),
            "active": len([t for t in self._tasks.values() if t.status == TaskStatus.ACTIVE]),
            "completed": len([t for t in self._tasks.values() if t.status == TaskStatus.COMPLETED]),
            "failed": len([t for t in self._tasks.values() if t.status == TaskStatus.FAILED]),
            "active_task": self.get_active_task().to_dict() if self.get_active_task() else None,
        }
    
    def _log_event(self, event_type: str, data: dict):
        """记录日志"""
        entry = {
            "timestamp": time.time(),
            "event": event_type,
            **data,
        }
        
        log_file = f"{self._log_dir}/tasks.jsonl"
        with open(log_file, "a") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    
    def on_change(self, callback: Callable):
        """设置变更回调"""
        self._on_task_change = callback


# 预设任务工厂
class TaskFactory:
    """任务工厂"""
    
    @staticmethod
    def create_explore_task(direction: str = "random") -> dict:
        """创建探索任务"""
        return {
            "name": "explore_next",
            "target": direction,
            "description": f"探索下一个区域 (方向: {direction})",
        }
    
    @staticmethod
    def create_catch_task(pokemon: str) -> dict:
        """创建捕捉任务"""
        return {
            "name": "catch_pokemon",
            "target": pokemon,
            "description": f"捕捉 {pokemon}",
        }
    
    @staticmethod
    def create_catch_rare_task() -> dict:
        """创建稀有捕捉任务"""
        return {
            "name": "catch_rare",
            "target": "any_rare",
            "description": "捕捉稀有宝可梦",
        }
    
    @staticmethod
    def create_heal_task() -> dict:
        """创建恢复任务"""
        return {
            "name": "heal_team",
            "target": "pokemon_center",
            "description": "恢复队伍HP",
        }


# 全局实例
_task_queue = TaskQueue()


def get_task_queue() -> TaskQueue:
    return _task_queue
