"""
Mock Chat Adapter
模拟直播弹幕输入，用于测试 AI 决策系统

功能：
- 模拟观众发送弹幕
- 弹幕可以提供简单建议
- 建议会进入 AI 决策系统
"""

import queue
import threading
import time
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional


class ChatSource(Enum):
    """弹幕来源"""
    MOCK = "mock"
    TWITCH = "twitch"
    BILIBILI = "bilibili"
    YOUTUBE = "youtube"


@dataclass
class ChatMessage:
    """弹幕消息"""
    id: str
    source: ChatSource
    username: str
    message: str
    timestamp: float
    is_gift: bool = False
    gift_name: str = ""
    gift_value: int = 0


class MockChatAdapter:
    """
    模拟弹幕适配器
    
    功能：
    1. 模拟弹幕输入
    2. 简单的弹幕建议映射
    3. 消息队列
    """
    
    # 简单的弹幕到动作的映射
    COMMAND_MAP = {
        # 移动
        "上": "UP",
        "下": "DOWN", 
        "左": "LEFT",
        "右": "RIGHT",
        "up": "UP",
        "down": "DOWN",
        "left": "LEFT",
        "right": "RIGHT",
        
        # 动作
        "抓": "CATCH",
        "catch": "CATCH",
        "战斗": "FIGHT",
        "fight": "FIGHT",
        "逃跑": "RUN",
        "run": "RUN",
        "背包": "BAG",
        "bag": "BAG",
        "宝可梦": "POKEMON",
        "pokemon": "POKEMON",
        
        # 确认/取消
        "确定": "A",
        "ok": "A",
        "取消": "B",
        "cancel": "B",
        
        # 技能选择
        "技能1": "ATTACK_1",
        "技能2": "ATTACK_2",
        "技能3": "ATTACK_3",
        "技能4": "ATTACK_4",
    }
    
    def __init__(self):
        self.message_queue: queue.Queue[ChatMessage] = queue.Queue()
        self.listeners: list[Callable[[ChatMessage], None]] = []
        self._running = False
        self._mock_thread: Optional[threading.Thread] = None
        
    def start_mock_stream(self, interval: float = 5.0):
        """
        启动模拟弹幕流
        
        Args:
            interval: 发送弹幕间隔(秒)
        """
        if self._running:
            return
            
        self._running = True
        self._mock_thread = threading.Thread(
            target=self._mock_loop,
            args=(interval,),
            daemon=True
        )
        self._mock_thread.start()
        
    def stop_mock_stream(self):
        """停止模拟弹幕流"""
        self._running = False
        if self._mock_thread:
            self._mock_thread.join(timeout=2)
            
    def _mock_loop(self, interval: float):
        """模拟弹幕循环"""
        import random
        
        mock_messages = [
            "抓它抓它！",
            "catch catch",
            "用技能1",
            "打打打",
            "右右右",
            "run away!",
            "左边左边",
            "down down",
            "打boss",
            "技能2技能2",
        ]
        
        mock_users = [
            "弹幕玩家1",
            "宝可梦大师",
            "训练师小李",
            "网友A",
            "观众B",
        ]
        
        while self._running:
            msg = random.choice(mock_messages)
            user = random.choice(mock_users)
            
            chat_msg = ChatMessage(
                id=f"mock_{int(time.time()*1000)}",
                source=ChatSource.MOCK,
                username=user,
                message=msg,
                timestamp=time.time()
            )
            
            self.add_message(chat_msg)
            
            time.sleep(interval)
    
    def add_message(self, message: ChatMessage):
        """
        添加消息到队列
        
        Args:
            message: 弹幕消息
        """
        self.message_queue.put(message)
        
        # 通知监听器
        for listener in self.listeners:
            try:
                listener(message)
            except Exception as e:
                print(f"Chat listener error: {e}")
    
    def get_message(self, timeout: float = 0.1) -> Optional[ChatMessage]:
        """
        获取下一条弹幕
        
        Args:
            timeout: 超时时间
            
        Returns:
            ChatMessage 或 None
        """
        try:
            return self.message_queue.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def get_recent_messages(self, count: int = 10) -> list[ChatMessage]:
        """
        获取最近的弹幕
        
        Args:
            count: 数量
            
        Returns:
            最近的弹幕列表
        """
        messages = []
        while len(messages) < count:
            msg = self.get_message(timeout=0.01)
            if msg is None:
                break
            messages.append(msg)
        return messages
    
    def parse_command(self, message: str) -> Optional[str]:
        """
        解析弹幕为动作指令
        
        Args:
            message: 弹幕内容
            
        Returns:
            动作指令 或 None
        """
        message_lower = message.lower().strip()
        
        # 精确匹配
        if message_lower in self.COMMAND_MAP:
            return self.COMMAND_MAP[message_lower]
        
        # 包含匹配
        for cmd, action in self.COMMAND_MAP.items():
            if cmd in message_lower:
                return action
                
        return None
    
    def add_listener(self, callback: Callable[[ChatMessage], None]):
        """
        添加消息监听器
        
        Args:
            callback: 回调函数
        """
        self.listeners.append(callback)
        
    def remove_listener(self, callback: Callable[[ChatMessage], None]):
        """
        移除消息监听器
        
        Args:
            callback: 回调函数
        """
        if callback in self.listeners:
            self.listeners.remove(callback)


# 全局实例
mock_chat = MockChatAdapter()


def get_mock_chat() -> MockChatAdapter:
    """获取模拟弹幕实例"""
    return mock_chat
