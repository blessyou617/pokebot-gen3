"""
Unified Logging System
统一日志系统

目录结构：
logs/sessions/{session_id}/
├── decisions.jsonl      # 决策日志
├── screenshots/         # 截图
├── votes.jsonl          # 投票日志
├── chat.jsonl           # 弹幕日志
├── gifts.jsonl          # 礼物日志
├── errors.jsonl         # 错误日志
├── state.jsonl          # 状态日志
└── summary.json         # 会话摘要
"""

import os
import json
import time
import uuid
from datetime import datetime
from typing import Any, Optional


class SessionLogger:
    """会话日志器"""
    
    def __init__(self, session_id: str, base_dir: str = "./logs/sessions"):
        self.session_id = session_id
        self.base_dir = base_dir
        self.session_dir = os.path.join(base_dir, session_id)
        
        # 创建目录
        self.screenshot_dir = os.path.join(self.session_dir, "screenshots")
        os.makedirs(self.session_dir, exist_ok=True)
        os.makedirs(self.screenshot_dir, exist_ok=True)
        
        # 文件句柄
        self._handles = {}
        
    def _get_handle(self, name: str):
        """获取文件句柄"""
        if name not in self._handles:
            path = os.path.join(self.session_dir, f"{name}.jsonl")
            self._handles[name] = open(path, "a")
        return self._handles[name]
    
    def log(self, name: str, data: dict):
        """写入日志"""
        entry = {
            "timestamp": time.time(),
            "frame": data.pop("frame", 0),
            **data
        }
        handle = self._get_handle(name)
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        handle.flush()
    
    def log_decision(self, context, decision: dict):
        """记录决策"""
        self.log("decisions", {
            "action": decision.get("action"),
            "reason": decision.get("reason"),
            "confidence": decision.get("confidence"),
            "source": decision.get("source", "ai"),
            "state": context.state_summary.get("scene"),
            "vote_active": context.vote_active,
            "chat_activity": context.get_chat_activity(),
            "mode": context.active_mode.get("mode"),
            
            # Gift influence
            "gift_influence": len(context.active_rules) > 0 or len(context.active_tasks) > 0,
            "active_rules": len(context.active_rules),
            "active_tasks": len(context.active_tasks),
        })
    
    def log_chat(self, username: str, message: str, is_command: bool = False):
        """记录弹幕"""
        self.log("chat", {
            "username": username,
            "message": message,
            "is_command": is_command,
        })
    
    def log_vote(self, event: str, data: dict):
        """记录投票"""
        self.log("votes", {
            "event": event,
            **data
        })
    
    def log_gift(self, gift_name: str, sender: str, value: int):
        """记录礼物"""
        self.log("gifts", {
            "gift_name": gift_name,
            "sender": sender,
            "value": value,
        })
    
    def log_error(self, error: str, context: dict = None):
        """记录错误"""
        self.log("errors", {
            "error": error,
            "context": context or {},
        })
    
    def log_state(self, state: dict):
        """记录状态"""
        self.log("state", state)
    
    def save_screenshot(self, frame: int, data: bytes) -> str:
        """保存截图"""
        filename = f"frame_{frame:06d}.png"
        path = os.path.join(self.screenshot_dir, filename)
        with open(path, "wb") as f:
            f.write(data)
        return filename
    
    def save_summary(self, summary: dict):
        """保存会话摘要"""
        path = os.path.join(self.session_dir, "summary.json")
        with open(path, "w") as f:
            json.dump({
                "session_id": self.session_id,
                "started_at": summary.get("started_at"),
                "ended_at": time.time(),
                "total_frames": summary.get("total_frames", 0),
                "total_decisions": summary.get("total_decisions", 0),
                "total_votes": summary.get("total_votes", 0),
                "total_errors": summary.get("total_errors", 0),
            }, f, indent=2)
    
    def close(self):
        """关闭所有文件"""
        for handle in self._handles.values():
            handle.close()
        self._handles.clear()


class LoggerManager:
    """日志管理器"""
    
    _current_session: Optional[SessionLogger] = None
    _session_counter = 0
    
    @classmethod
    def start_session(cls, profile: str = "default") -> str:
        """开始新会话"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        session_id = f"{profile}_{timestamp}_{uuid.uuid4().hex[:6]}"
        
        cls._current_session = SessionLogger(session_id)
        cls._session_counter += 1
        
        print(f"[Logger] Session started: {session_id}")
        return session_id
    
    @classmethod
    def get_logger(cls) -> Optional[SessionLogger]:
        """获取当前日志器"""
        return cls._current_session
    
    @classmethod
    def end_session(cls, summary: dict = None):
        """结束会话"""
        if cls._current_session:
            if summary:
                cls._current_session.save_summary(summary)
            cls._current_session.close()
            print(f"[Logger] Session ended: {cls._current_session.session_id}")
            cls._current_session = None


# 全局日志访问
def get_logger() -> Optional[SessionLogger]:
    return LoggerManager.get_logger()


def start_session(profile: str = "default") -> str:
    return LoggerManager.start_session(profile)


def end_session(summary: dict = None):
    LoggerManager.end_session(summary)
