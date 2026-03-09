"""
Interaction Manager
互动管理器 - 整合 AI 决策、弹幕、投票等模块

功能：
1. 读取游戏状态
2. 读取弹幕输入
3. 调用 AI 决策
4. 执行游戏操作
"""

import time
from dataclasses import dataclass
from typing import Optional

from modules.ai.engine import (
    AIDecisionEngine,
    AIDecision,
    DecisionType,
    GameStateInfo,
    get_ai_engine,
)
from modules.chat.mock_adapter import (
    MockChatAdapter,
    ChatMessage,
    get_mock_chat,
)


@dataclass
class InteractionConfig:
    """互动配置"""
    enabled: bool = False           # 是否启用互动
    ai_enabled: bool = False        # 是否启用 AI 决策
    chat_enabled: bool = False      # 是否启用弹幕
    use_mock_chat: bool = True      # 使用模拟弹幕


class InteractionManager:
    """
    互动管理器
    
    整合：
    - 游戏状态读取
    - 弹幕输入
    - AI 决策
    - 游戏控制
    """
    
    def __init__(self):
        self.config = InteractionConfig()
        self.ai_engine = get_ai_engine()
        self.chat_adapter = get_mock_chat()
        self._last_decision_time = 0
        self._decision_cooldown = 2.0  # 决策冷却时间(秒)
        
    def configure(self, enabled: bool = False, ai_enabled: bool = False, 
                  chat_enabled: bool = False, use_mock_chat: bool = True):
        """
        配置互动系统
        
        Args:
            enabled: 是否启用
            ai_enabled: 是否启用 AI 决策
            chat_enabled: 是否启用弹幕
            use_mock_chat: 是否使用模拟弹幕
        """
        self.config.enabled = enabled
        self.config.ai_enabled = ai_enabled
        self.config.chat_enabled = chat_enabled
        self.config.use_mock_chat = use_mock_chat
        
        # 更新子模块
        if ai_enabled:
            self.ai_engine.enable()
        else:
            self.ai_engine.disable()
            
    def is_enabled(self) -> bool:
        """检查是否启用"""
        return self.config.enabled
    
    def update_game_state(self, state_info: GameStateInfo):
        """
        更新游戏状态
        
        Args:
            state_info: 游戏状态
        """
        self._current_state = state_info
        
    def process_interaction(self, state_info: GameStateInfo) -> Optional[list[str]]:
        """
        处理互动 - 主循环调用
        
        Args:
            state_info: 当前游戏状态
            
        Returns:
            按键序列 或 None
        """
        if not self.config.enabled:
            return None
            
        # 冷却检查
        current_time = time.time()
        if current_time - self._last_decision_time < self._decision_cooldown:
            return None
            
        # 1. 读取弹幕
        chat_command = None
        if self.config.chat_enabled:
            chat_command = self._process_chat()
            
        # 2. AI 决策
        if self.config.ai_enabled:
            return self._ai_decide(state_info, chat_command)
            
        return None
    
    def _process_chat(self) -> Optional[str]:
        """
        处理弹幕输入
        
        Returns:
            动作指令 或 None
        """
        # 尝试获取弹幕
        message = self.chat_adapter.get_message(timeout=0.01)
        
        if message:
            command = self.chat_adapter.parse_command(message.message)
            if command:
                print(f"[Chat] {message.username}: {message.message} -> {command}")
                return command
                
        return None
    
    def _ai_decide(self, state_info: GameStateInfo, chat_command: Optional[str] = None) -> Optional[list[str]]:
        """
        AI 决策
        
        Args:
            state_info: 游戏状态
            chat_command: 弹幕命令 (优先级更高)
            
        Returns:
            按键序列
        """
        # 如果弹幕有命令，优先执行弹幕
        if chat_command:
            # 创建弹幕触发的决策
            decision = AIDecision(
                action=chat_command,
                decision_type=DecisionType.BATTLE_ACTION,
                confidence=0.95,  # 弹幕命令置信度高
                reasoning=f"Chat command: {chat_command}"
            )
        else:
            # 根据游戏状态决定决策类型
            if state_info.in_battle:
                decision_type = DecisionType.BATTLE_ACTION
            else:
                decision_type = DecisionType.MOVEMENT
                
            # 获取 AI 决策
            decision = self.ai_engine.get_decision(state_info, decision_type)
            
        if decision:
            self._last_decision_time = time.time()
            
            # 打印决策
            print(f"[AI] Decision: {decision.action} (confidence: {decision.confidence})")
            print(f"[AI] Reasoning: {decision.reasoning}")
            
            # 转换为按键
            return self.ai_engine.get_action_string(decision)
            
        return None
    
    def start(self):
        """启动互动系统"""
        if self.config.chat_enabled and self.config.use_mock_chat:
            self.chat_adapter.start_mock_stream(interval=5.0)
            print("[Interaction] Mock chat started")
            
    def stop(self):
        """停止互动系统"""
        if self.config.chat_enabled:
            self.chat_adapter.stop_mock_stream()
            print("[Interaction] Mock chat stopped")


# 全局实例
interaction_manager = InteractionManager()


def get_interaction_manager() -> InteractionManager:
    """获取互动管理器实例"""
    return interaction_manager
