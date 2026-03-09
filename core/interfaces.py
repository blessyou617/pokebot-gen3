"""
Plugin Interfaces
插件化接口

核心接口定义：
- StateProvider
- ScreenshotProvider
- DecisionProvider
- ChatProvider
- VoteProvider
- GiftProvider
- OverlayProvider
- RecoveryProvider
"""

from abc import ABC, abstractmethod
from typing import Optional, Any
from dataclasses import dataclass


@dataclass
class ProviderMetadata:
    """提供者元数据"""
    name: str
    version: str
    description: str = ""


class StateProvider(ABC):
    """
    状态提供者
    
    负责采集游戏状态
    """
    
    @abstractmethod
    def get_state(self) -> dict:
        """获取当前游戏状态"""
        pass
    
    @abstractmethod
    def is_ready(self) -> bool:
        """是否就绪"""
        pass


class ScreenshotProvider(ABC):
    """
    截图提供者
    
    负责获取游戏画面
    """
    
    @abstractmethod
    def capture(self) -> Optional[bytes]:
        """获取截图 (Base64)"""
        pass
    
    @abstractmethod
    def get_thumbnail(self, size: tuple = (120, 80)) -> Optional[bytes]:
        """获取缩略图"""
        pass
    
    @abstractmethod
    def compute_hash(self) -> str:
        """计算画面哈希"""
        pass


class DecisionProvider(ABC):
    """
    决策提供者
    
    负责 AI 决策
    """
    
    @abstractmethod
    def decide(self, context) -> Optional[dict]:
        """
        决策
        
        Args:
            context: RuntimeContext
            
        Returns:
            {"action": "...", "reason": "...", "confidence": 0.0-1.0}
        """
        pass
    
    @abstractmethod
    def set_mode(self, mode: str):
        """设置模式"""
        pass


class ChatProvider(ABC):
    """
    弹幕提供者
    
    负责接收和处理弹幕
    """
    
    @abstractmethod
    def connect(self) -> bool:
        """连接弹幕源"""
        pass
    
    @abstractmethod
    def disconnect(self):
        """断开连接"""
        pass
    
    @abstractmethod
    def get_message(self, timeout: float = 0.1) -> Optional[dict]:
        """
        获取消息
        
        Returns:
            {"username": "...", "message": "...", "timestamp": ...}
        """
        pass
    
    @abstractmethod
    def get_context(self) -> dict:
        """获取聚合后的弹幕上下文"""
        pass


class VoteProvider(ABC):
    """
    投票提供者
    
    负责投票系统
    """
    
    @abstractmethod
    def check_and_start_vote(self, context) -> bool:
        """检查并发起投票"""
        pass
    
    @abstractmethod
    def process_vote(self, username: str, message: str) -> bool:
        """处理投票"""
        pass
    
    @abstractmethod
    def get_status(self) -> dict:
        """获取投票状态"""
        pass
    
    @abstractmethod
    def get_result(self) -> Optional[dict]:
        """获取投票结果"""
        pass


class GiftProvider(ABC):
    """
    礼物提供者
    
    负责处理礼物事件
    """
    
    @abstractmethod
    def process_gift(self, gift_data: dict) -> bool:
        """处理礼物"""
        pass
    
    @abstractmethod
    def get_context(self) -> dict:
        """获取礼物上下文"""
        pass


class OverlayProvider(ABC):
    """
    Overlay 提供者
    
    负责输出状态到 Overlay (预留)
    """
    
    @abstractmethod
    def update(self, context):
        """更新 Overlay"""
        pass
    
    @abstractmethod
    def show_vote(self, vote_data: dict):
        """显示投票"""
        pass
    
    @abstractmethod
    def show_message(self, message: str):
        """显示消息"""
        pass


class RecoveryProvider(ABC):
    """
    恢复提供者
    
    负责错误恢复 (预留)
    """
    
    @abstractmethod
    def check_health(self) -> dict:
        """检查健康状态"""
        pass
    
    @abstractmethod
    def recover(self, error: Exception) -> bool:
        """尝试恢复"""
        pass


# ============ 接口注册表 ============

class ProviderRegistry:
    """提供者注册表"""
    
    _providers = {
        "state": None,
        "screenshot": None,
        "decision": None,
        "chat": None,
        "vote": None,
        "gift": None,
        "overlay": None,
        "recovery": None,
    }
    
    @classmethod
    def register(cls, name: str, provider):
        """注册提供者"""
        if name in cls._providers:
            cls._providers[name] = provider
            print(f"[Provider] Registered: {name}")
        else:
            print(f"[Provider] Unknown: {name}")
    
    @classmethod
    def get(cls, name: str):
        """获取提供者"""
        return cls._providers.get(name)
    
    @classmethod
    def get_all(cls) -> dict:
        """获取所有提供者"""
        return cls._providers.copy()
    
    @classmethod
    def is_ready(cls) -> bool:
        """检查是否就绪"""
        required = ["state", "screenshot", "decision", "chat"]
        return all(cls._providers.get(k) is not None for k in required)
