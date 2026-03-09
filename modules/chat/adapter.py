"""
Chat Adapter - 标准化接口

提供统一的弹幕处理接口
支持 Mock 和 Live 两种模式
"""

import time
import queue
import threading
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional, Callable
from enum import Enum


class ChatSource(Enum):
    """弹幕来源"""
    MOCK = "mock"
    TWITCH = "twitch"
    BILIBILI = "bilibili"
    YOUTUBE = "youtube"


@dataclass
class ChatMessage:
    """标准化弹幕消息"""
    id: str
    username: str
    message: str
    timestamp: float = field(default_factory=time.time)
    source: ChatSource = ChatSource.MOCK
    
    # 解析结果
    is_command: bool = False
    command: Optional[str] = None
    sentiment: str = "neutral"  # positive, negative, neutral


class ChatAdapter(ABC):
    """
    Chat Adapter 抽象基类
    
    提供标准接口：
    - connect/disconnect
    - get_message
    - parse_command
    - 事件回调
    """
    
    def __init__(self, source: ChatSource = ChatSource.MOCK):
        self.source = source
        self._connected = False
        self._message_queue: queue.Queue = queue.Queue()
        self._callbacks: list[Callable] = []
    
    @abstractmethod
    def connect(self) -> bool:
        """连接弹幕源"""
        pass
    
    @abstractmethod
    def disconnect(self):
        """断开连接"""
        pass
    
    def is_connected(self) -> bool:
        return self._connected
    
    def add_callback(self, callback: Callable[[ChatMessage], None]):
        """添加消息回调"""
        self._callbacks.append(callback)
    
    def _dispatch(self, msg: ChatMessage):
        """分发消息到回调"""
        for cb in self._callbacks:
            try:
                cb(msg)
            except Exception as e:
                print(f"[Chat] Callback error: {e}")
    
    def get_message(self, timeout: float = 0.1) -> Optional[ChatMessage]:
        """获取消息（阻塞）"""
        try:
            return self._message_queue.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def put_message(self, msg: ChatMessage):
        """放入消息队列"""
        self._message_queue.put(msg)
        self._dispatch(msg)
    
    @staticmethod
    def parse_command(message: str) -> Optional[str]:
        """
        解析命令
        
        格式：
        - !up, !down, !left, !right
        - !a, !b
        - !catch, !run
        - !help
        """
        if not message.startswith("!"):
            return None
        
        cmd = message[1:].strip().lower()
        
        valid_cmds = {
            "up", "down", "left", "right",
            "a", "b",
            "catch", "run",
            "attack", "fight",
            "menu", "back",
            "start", "select",
        }
        
        if cmd in valid_cmds:
            return cmd
        
        # 别名映射
        aliases = {
            "u": "up", "d": "down", "l": "left", "r": "right",
            "c": "catch", "x": "catch",
            "f": "fight", "att": "attack",
        }
        
        return aliases.get(cmd)


class MockChatAdapter(ChatAdapter):
    """
    Mock 弹幕适配器
    
    用于测试和开发
    生成模拟弹幕流
    """
    
    def __init__(self):
        super().__init__(ChatSource.MOCK)
        self._mock_thread: Optional[threading.Thread] = None
        self._running = False
        
        # 预设弹幕
        self._presets = [
            ("viewer1", "加油!"),
            ("viewer2", "打它!"),
            ("viewer3", "!catch"),
            ("viewer4", "好厉害"),
            ("viewer5", "!up"),
            ("viewer6", "好帅"),
            ("viewer7", "!a"),
            ("viewer8", "快跑!"),
            ("viewer9", "小心!"),
            ("viewer10", "!down"),
        ]
    
    def connect(self) -> bool:
        self._connected = True
        return True
    
    def disconnect(self):
        self._connected = False
        self.stop_mock_stream()
    
    def start_mock_stream(self, interval: float = 2.0):
        """启动模拟弹幕流"""
        if self._running:
            return
        
        self._running = True
        
        def run():
            import random
            i = 0
            while self._running:
                username, msg = random.choice(self._presets)
                chat_msg = ChatMessage(
                    id=f"mock_{i}",
                    username=username,
                    message=msg,
                    source=ChatSource.MOCK,
                )
                chat_msg.is_command = bool(self.parse_command(msg))
                chat_msg.command = self.parse_command(msg)
                
                self.put_message(chat_msg)
                time.sleep(interval)
                i += 1
        
        self._mock_thread = threading.Thread(target=run, daemon=True)
        self._mock_thread.start()
    
    def stop_mock_stream(self):
        """停止模拟弹幕"""
        self._running = False


# 全局实例
_mock_chat = MockChatAdapter()


def get_mock_chat() -> MockChatAdapter:
    """获取 Mock Chat 实例"""
    return _mock_chat


def create_chat_adapter(source: ChatSource, **config) -> ChatAdapter:
    """创建弹幕适配器工厂"""
    if source == ChatSource.MOCK:
        return MockChatAdapter()
    elif source == ChatSource.TWITCH:
        return TwitchChatAdapter(**config)
    elif source == ChatSource.BILIBILI:
        return BilibiliChatAdapter(**config)
    elif source == ChatSource.YOUTUBE:
        return YouTubeChatAdapter(**config)
    else:
        raise ValueError(f"Unknown chat source: {source}")


# ============ Live Adapters (框架) ============

class TwitchChatAdapter(ChatAdapter):
    """Twitch 弹幕适配器"""
    
    def __init__(self, channel: str, token: str = ""):
        super().__init__(ChatSource.TWITCH)
        self.channel = channel
        self.token = token
    
    def connect(self) -> bool:
        # TODO: 实现 Twitch IRC 连接
        print("[Chat] Twitch adapter not implemented yet")
        return False
    
    def disconnect(self):
        pass


class BilibiliChatAdapter(ChatAdapter):
    """Bilibili 弹幕适配器"""
    
    def __init__(self, room_id: str):
        super().__init__(ChatSource.BILIBILI)
        self.room_id = room_id
    
    def connect(self) -> bool:
        # TODO: 实现 Bilibili WebSocket 连接
        print("[Chat] Bilibili adapter not implemented yet")
        return False
    
    def disconnect(self):
        pass


class YouTubeChatAdapter(ChatAdapter):
    """YouTube 弹幕适配器"""
    
    def __init__(self, live_chat_id: str, api_key: str = ""):
        super().__init__(ChatSource.YOUTUBE)
        self.live_chat_id = live_chat_id
        self.api_key = api_key
    
    def connect(self) -> bool:
        # TODO: 实现 YouTube Live Chat API
        print("[Chat] YouTube adapter not implemented yet")
        return False
    
    def disconnect(self):
        pass
