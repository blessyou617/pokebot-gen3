"""
Real Chat Provider
真实弹幕提供者

支持 Mock 和 Bilibili 直播
"""

from typing import Optional
from core.interfaces import ChatProvider


class RealChatProvider(ChatProvider):
    """
    真实弹幕提供者
    
    支持模式：
    - mock: 使用 MockChatAdapter
    - bilibili: 使用 BilibiliLiveAdapter
    """
    
    def __init__(self, mode: str = "mock", room_id: str = ""):
        from modules.chat import get_mock_chat, get_chat_aggregator
        
        self.mode = mode
        self.room_id = room_id
        
        if mode == "bilibili":
            # Bilibili 模式
            from modules.chat.bilibili_adapter import create_bilibili_adapter
            self.adapter = create_bilibili_adapter(room_id)
        else:
            # Mock 模式
            self.adapter = get_mock_chat()
        
        self.aggregator = get_chat_aggregator()
        self._connected = False
    
    def connect(self) -> bool:
        """连接弹幕源"""
        try:
            result = self.adapter.connect()
            if result:
                # 启动 mock 流 (如果是 mock 模式)
                if self.mode == "mock":
                    self.adapter.start_mock_stream(interval=2.0)
                self._connected = True
            return result
        except Exception as e:
            print(f"[ChatProvider] 连接错误: {e}")
            return False
    
    def disconnect(self):
        """断开连接"""
        try:
            if self.mode == "mock":
                self.adapter.stop_mock_stream()
            self.adapter.disconnect()
            self._connected = False
        except:
            pass
    
    def is_ready(self) -> bool:
        return self._connected
    
    def get_message(self, timeout: float = 0.1) -> Optional[dict]:
        """
        获取消息
        
        Returns:
            {"username": "...", "message": "...", "timestamp": ..., "is_command": bool, "msg_type": ...}
        """
        try:
            msg = self.adapter.get_message(timeout=timeout)
            
            if msg is None:
                return None
            
            # 解析命令
            is_command = False
            command = None
            
            msg_text = msg.get("message", "")
            if msg_text.startswith("!"):
                command = msg_text[1:].strip().lower()
                is_command = bool(command)
            
            return {
                "username": msg.get("username", "unknown"),
                "message": msg_text,
                "timestamp": msg.get("timestamp", 0),
                "is_command": is_command,
                "command": command,
                "msg_type": msg.get("msg_type", "danmaku"),
            }
        except:
            return None
    
    def get_context(self) -> dict:
        """获取聚合后的弹幕上下文"""
        try:
            ctx = self.aggregator.get_context()
            return ctx.to_dict()
        except Exception as e:
            print(f"[ChatProvider] Context 错误: {e}")
            return {}
    
    # ============ 模拟方法 (测试用) ============
    
    def simulate_danmaku(self, username: str, message: str):
        """模拟弹幕"""
        if hasattr(self.adapter, 'simulate_danmaku'):
            self.adapter.simulate_danmaku(username, message)
        else:
            # 直接放入队列
            self._message_queue.put({
                "username": username,
                "message": message,
                "timestamp": 0,
                "msg_type": "danmaku",
            })
    
    def simulate_gift(self, username: str, gift_name: str, value: int):
        """模拟礼物"""
        if hasattr(self.adapter, 'simulate_gift'):
            self.adapter.simulate_gift(username, gift_name, value)
    
    @property
    def _message_queue(self):
        """获取消息队列"""
        if hasattr(self.adapter, '_message_queue'):
            return self.adapter._message_queue
        return None


# 全局实例
_chat_provider = None


def get_chat_provider(mode: str = "mock", room_id: str = "") -> 'RealChatProvider':
    global _chat_provider
    if _chat_provider is None or _chat_provider.mode != mode:
        _chat_provider = RealChatProvider(mode, room_id)
    return _chat_provider
