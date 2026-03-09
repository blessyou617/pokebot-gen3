"""
AI Live Mode - 视觉决策版

架构：
1. Screenshot Provider: 获取当前帧
2. Memory Context: 获取内存状态摘要
3. Vision Decision Engine: AI 决策
4. Existing Control Layer: 执行动作
"""

from typing import Generator, Optional
from modules.modes import BotMode, BotModeError
from modules.ai.engine import (
    get_ai_engine
)
from modules.vision import (
    get_screenshot_provider,
    get_vision_engine,
    DecisionRequest,
    MockVisionDecider,
)
from modules.chat.mock_adapter import get_mock_chat
from modules.context import context
from modules.memory import get_game_state


class AILiveMode(BotMode):
    """
    AI 互动直播模式 - 视觉决策版
    
    架构：
    ┌─────────────┐     ┌──────────────┐     ┌─────────────────┐
    │ Screenshot  │────▶│ Vision       │────▶│ Existing Control│
    │ Provider    │     │ Decision     │     │ Layer           │
    └─────────────┘     │ Engine       │     └─────────────────┘
                        └──────────────┘
                        ┌──────────────┐
                        │ Memory       │
                        │ Context     │
                        └──────────────┘
    """
    
    # 配置
    vision_enabled: bool = True
    chat_enabled: bool = True
    use_mock_vision: bool = True
    use_mock_chat: bool = True
    decision_interval: int = 30  # 每30帧决策一次
    
    @staticmethod
    def name() -> str:
        return "AI-Live-Vision"
    
    @staticmethod
    def is_selectable() -> bool:
        return True
    
    def __init__(self):
        # 组件
        self.screenshot = get_screenshot_provider()
        self.vision_engine = get_vision_engine()
        self.chat = get_mock_chat()
        self.ai_engine = get_ai_engine()
        
        # 状态
        self.frame_count = 0
        self._enabled = True
        
    def run(self) -> Generator:
        """主循环"""
        from modules.console import console
        console.print("[bold cyan]=== AI-Live Vision Mode Started ===[/]")
        
        # 启动组件
        self._start_components()
        
        try:
            while self._enabled and self.frame_count < 500:
                self.frame_count += 1
                
                # 1. 截图
                if self.vision_enabled and self.screenshot.should_capture():
                    self.screenshot.capture()
                
                # 2. 每隔一定帧数做决策
                if self.vision_enabled and self.frame_count % self.decision_interval == 0:
                    decision = self._get_vision_decision()
                    if decision:
                        self._execute_decision(decision)
                
                # 3. 处理弹幕 (高优先级)
                chat_cmd = self._get_chat_command()
                if chat_cmd:
                    self._execute_chat_command(chat_cmd)
                
                # 4. 运行一帧
                context.emulator.run_single_frame()
                
                # 检查退出
                if self.frame_count >= 500:
                    break
                    
        except BotModeError:
            raise
        except KeyboardInterrupt:
            pass
        finally:
            self._stop_components()
            console.print("[bold cyan]=== AI-Live Vision Mode Stopped ===[/]")
    
    def _start_components(self):
        """启动组件"""
        from modules.console import console
        
        # 启用视觉引擎
        if self.vision_enabled:
            self.vision_engine.enable()
            if self.use_mock_vision:
                self.vision_engine.set_decider(MockVisionDecider())
                console.print("[green]Mock Vision Decider enabled[/]")
            console.print("[green]Vision Engine enabled[/]")
        
        # 启动模拟弹幕
        if self.chat_enabled and self.use_mock_chat:
            self.chat.start_mock_stream(interval=3.0)
            console.print("[green]Mock chat started[/]")
    
    def _stop_components(self):
        """停止组件"""
        if self.use_mock_chat:
            self.chat.stop_mock_stream()
    
    def _get_vision_decision(self):
        """获取视觉决策"""
        from modules.console import console
        
        # 构建决策请求
        request = DecisionRequest(
            screenshot_base64=self.screenshot.get_base64_thumbnail(),
            state_summary=self.screenshot.get_state_summary(),
            action_history=self.vision_engine._action_history,
            frame_number=self.frame_count,
        )
        
        # 获取决策
        decision = self.vision_engine.get_decision(request)
        
        if decision:
            console.print(f"[cyan]🤖 Vision: {decision.action} ({decision.reason})[/]")
            
            # 记录到历史
            self.vision_engine.add_action_to_history(decision.action, decision.reason)
        
        return decision
    
    def _execute_decision(self, decision):
        """执行视觉决策"""
        import time
        from modules.console import console
        
        keys = self.vision_engine.action_to_keys(decision.action)
        
        if not keys:
            return  # WAIT 不需要按键
        
        console.print(f"[magenta]▶ Execute: {' + '.join(keys)}[/]")
        
        for key in keys:
            context.emulator.press_button(key)
            context.emulator.run_single_frame()
            time.sleep(0.05)
        
        for key in keys:
            context.emulator.release_button(key)
        
        time.sleep(0.2)
        
        console.print(f"[green]✓ Done[/]")
    
    def _get_chat_command(self) -> Optional[str]:
        """获取弹幕命令"""
        msg = self.chat.get_message(timeout=0.001)
        if msg:
            cmd = self.chat.parse_command(msg.message)
            if cmd:
                from modules.console import console
                console.print(f"[yellow]📢 Chat: {msg.username}: {msg.message} → {cmd}[/]")
                return cmd
        return None
    
    def _execute_chat_command(self, cmd: str):
        """执行弹幕命令"""
        import time
        from modules.console import console
        
        # 简单的按键映射
        key_map = {
            "UP": "Up", "DOWN": "Down", "LEFT": "Left", "RIGHT": "Right",
            "A": "A", "B": "B", "CATCH": "A", "RUN": "B",
        }
        
        key = key_map.get(cmd, cmd)
        
        console.print(f"[yellow]▶ Chat Action: {key}[/]")
        
        context.emulator.press_button(key)
        context.emulator.run_single_frame()
        time.sleep(0.1)
        context.emulator.release_button(key)
    
    def stop(self):
        """停止"""
        self._enabled = False
        self._stop_components()
