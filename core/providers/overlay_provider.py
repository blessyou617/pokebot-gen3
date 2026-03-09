"""
Minimal Overlay Provider
最小状态输出提供者

输出 JSON 状态文件，供外部读取
"""

import os
import json
import time
from typing import Optional
from core.interfaces import OverlayProvider
from core.context import RuntimeContext


class MinimalOverlayProvider(OverlayProvider):
    """
    最小 Overlay 提供者
    
    输出 JSON 状态文件：
    - status.json (当前状态)
    - vote.json (投票状态)
    - errors.json (错误状态)
    """
    
    def __init__(self, output_dir: str = "./logs/overlay"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        self._status_file = os.path.join(output_dir, "status.json")
        self._vote_file = os.path.join(output_dir, "vote.json")
        self._errors_file = os.path.join(output_dir, "errors.json")
        
        # 错误历史
        self._errors = []
        self._max_errors = 10
    
    def is_ready(self) -> bool:
        return True
    
    def update(self, context: RuntimeContext):
        """
        更新状态
        
        Args:
            context: RuntimeContext
        """
        # 构建状态
        status = {
            "timestamp": time.time(),
            "frame": context.frame_number,
            
            # 游戏状态
            "scene": context.state_summary.get("scene", "unknown"),
            "game_state": context.state_summary.get("game_state", "unknown"),
            "is_battle": context.state_summary.get("is_battle", False),
            "is_overworld": context.state_summary.get("is_overworld", False),
            
            # 动作
            "last_action": context.last_decision_action,
            "last_reason": context.last_decision_reason,
            "confidence": context.last_decision_confidence,
            
            # 模式
            "mode": context.active_mode.get("mode", "auto"),
            
            # 弹幕
            "chat_activity": context.get_chat_activity(),
            "chat_messages": len(context.recent_messages),
            
            # 规则/任务
            "active_rules": len(context.active_rules),
            "active_tasks": len(context.active_tasks),
        }
        
        # 写入文件
        self._write_json(self._status_file, status)
    
    def show_vote(self, vote_data: dict):
        """
        显示投票
        
        Args:
            vote_data: 投票数据
        """
        self._write_json(self._vote_file, {
            "timestamp": time.time(),
            "active": vote_data.get("voting_active", False),
            "title": vote_data.get("vote_title", ""),
            "options": vote_data.get("vote_options", []),
            "counts": vote_data.get("vote_counts", {}),
            "deadline": vote_data.get("vote_deadline", 0),
        })
    
    def show_message(self, message: str):
        """显示消息（记录到状态）"""
        # 简化处理：写入消息文件
        msg_file = os.path.join(self.output_dir, "messages.jsonl")
        with open(msg_file, "a") as f:
            f.write(json.dumps({
                "timestamp": time.time(),
                "message": message,
            }) + "\n")
    
    def show_error(self, error: str):
        """
        显示错误
        
        Args:
            error: 错误信息
        """
        self._errors.append({
            "timestamp": time.time(),
            "error": error,
        })
        
        # 限制长度
        if len(self._errors) > self._max_errors:
            self._errors = self._errors[-self._max_errors:]
        
        # 写入文件
        self._write_json(self._errors_file, {
            "timestamp": time.time(),
            "errors": self._errors,
        })
    
    def get_status(self) -> dict:
        """获取当前状态"""
        try:
            if os.path.exists(self._status_file):
                with open(self._status_file) as f:
                    return json.load(f)
        except:
            pass
        return {}
    
    def _write_json(self, path: str, data: dict):
        """写入 JSON 文件"""
        try:
            with open(path, "w") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"[Overlay] Write error: {e}")


# 全局实例
_overlay_provider = MinimalOverlayProvider()


def get_overlay_provider() -> MinimalOverlayProvider:
    return _overlay_provider
