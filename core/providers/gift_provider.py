"""
Real Gift Provider
真实礼物提供者

使用现有 gifts 模块
"""

from typing import Optional
from core.interfaces import GiftProvider


class RealGiftProvider(GiftProvider):
    """
    真实礼物提供者
    
    使用 modules.gifts 模块
    """
    
    def __init__(self):
        from modules.gifts import get_gift_system
        
        self.system = get_gift_system()
        self.system.enable()
    
    def is_ready(self) -> bool:
        return self.system.enabled
    
    def process_gift(self, gift_data: dict) -> bool:
        """
        处理礼物
        
        Args:
            gift_data: {
                "gift_id": str,
                "gift_name": str,
                "gift_type": str,
                "sender": str,
                "value": int,
            }
        """
        try:
            from modules.gifts import GiftEvent
            
            gift = GiftEvent(
                gift_id=gift_data.get("gift_id", ""),
                gift_name=gift_data.get("gift_name", ""),
                gift_type=gift_data.get("gift_type", ""),
                sender=gift_data.get("sender", ""),
                value=gift_data.get("value", 1),
            )
            
            return self.system.process_gift(gift)
        except Exception as e:
            print(f"[GiftProvider] Process gift error: {e}")
            return False
    
    def get_context(self) -> dict:
        """获取礼物上下文"""
        try:
            # 获取模式配置和规则
            return self.system.get_context_for_decision()
        except Exception as e:
            print(f"[GiftProvider] Context error: {e}")
            return {
                "active_mode": {},
                "active_rules": [],
                "active_tasks": [],
            }


# 全局实例
_gift_provider = RealGiftProvider()


def get_gift_provider() -> RealGiftProvider:
    return _gift_provider
