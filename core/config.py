"""
Configuration System
统一配置系统

支持多配置 profiles：
- base: 基础配置
- mock: 测试配置
- live: 直播配置
- safe: 安全配置
- dev: 开发配置
"""

import os
import json
from typing import Any, Optional
from dataclasses import dataclass, field


@dataclass
class VisionConfig:
    """视觉配置"""
    enabled: bool = True
    use_mock: bool = True
    api_cooldown: float = 2.0
    confidence_threshold: float = 0.5
    thumbnail_size: tuple = (120, 80)


@dataclass
class ChatConfig:
    """弹幕配置"""
    enabled: bool = True
    use_mock: bool = True
    aggregator_window: float = 10.0
    parse_commands: bool = True
    bilibili_room_id: str = "0"  # Bilibili 房间号


@dataclass
class VoteConfig:
    """投票配置"""
    enabled: bool = True
    duration: float = 15.0
    cooldown: float = 30.0
    confidence_threshold: float = 0.5
    min_votes: int = 1


@dataclass
class GiftConfig:
    """礼物配置"""
    enabled: bool = True
    cooldown: float = 5.0


@dataclass
class AIConfig:
    """AI 配置"""
    default_mode: str = "auto"
    chat_weight: float = 0.4
    vote_frequency: float = 0.5
    aggression: float = 0.5
    risk_tolerance: float = 0.5


@dataclass
class LoggingConfig:
    """日志配置"""
    session_dir: str = "./logs/sessions"
    save_screenshots: bool = True
    screenshot_interval: int = 100
    max_history: int = 1000


@dataclass
class RuntimeConfig:
    """运行时配置"""
    max_frames: int = 0  # 0 = 无限
    fps: int = 60
    dry_run: bool = False
    debug: bool = False


@dataclass
class Config:
    """完整配置"""
    vision: VisionConfig = field(default_factory=VisionConfig)
    chat: ChatConfig = field(default_factory=ChatConfig)
    vote: VoteConfig = field(default_factory=VoteConfig)
    gift: GiftConfig = field(default_factory=GiftConfig)
    ai: AIConfig = field(default_factory=AIConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    runtime: RuntimeConfig = field(default_factory=RuntimeConfig)
    
    # Profile 名称
    profile: str = "base"


class ConfigManager:
    """配置管理器"""
    
    _config: Optional[Config] = None
    _profile: str = "base"
    
    @classmethod
    def load(cls, profile: str = "base", bilibili_room_id: str = "0") -> Config:
        """加载配置
        
        Args:
            profile: 配置 profile (base, mock, live, safe, dev)
            bilibili_room_id: Bilibili 房间号
        """
        cls._profile = profile
        
        # 基础配置
        config = Config()
        config.profile = profile
        config.chat.bilibili_room_id = bilibili_room_id
        
        # 根据 profile 调整
        if profile == "mock":
            config.vision.use_mock = True
            config.chat.use_mock = True
            config.runtime.debug = True
        
        elif profile == "live":
            config.vision.use_mock = False
            config.chat.use_mock = False
            config.logging.save_screenshots = True
            # Live 模式默认不 dry_run
            config.runtime.dry_run = False
        
        elif profile == "safe":
            config.vision.confidence_threshold = 0.7
            config.vote.enabled = True
            config.runtime.dry_run = True
        
        elif profile == "dev":
            config.runtime.debug = True
            config.logging.save_screenshots = True
        
        cls._config = config
        return config
    
    @classmethod
    def get(cls) -> Config:
        """获取当前配置"""
        if cls._config is None:
            return cls.load(cls._profile)
        return cls._config
    
    @classmethod
    def update(cls, **kwargs):
        """更新配置"""
        config = cls.get()
        for key, value in kwargs.items():
            if hasattr(config, key):
                setattr(config, key, value)
    
    @classmethod
    def to_dict(cls) -> dict:
        """转换为字典"""
        config = cls.get()
        return {
            "profile": config.profile,
            "vision": config.vision.__dict__,
            "chat": config.chat.__dict__,
            "vote": config.vote.__dict__,
            "gift": config.gift.__dict__,
            "ai": config.ai.__dict__,
            "logging": config.logging.__dict__,
            "runtime": config.runtime.__dict__,
        }


# 全局配置访问
def get_config() -> Config:
    return ConfigManager.get()


def load_config(profile: str = "base", bilibili_room_id: str = "0") -> Config:
    return ConfigManager.load(profile, bilibili_room_id)
