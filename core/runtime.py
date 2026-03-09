"""
Runtime Engine
统一运行时引擎

串联所有组件的主循环：
1. state collection
2. screenshot capture
3. chat aggregation
4. vote state
5. decision making
6. action guard
7. action execution
8. structured logging
"""

import time
import uuid
from typing import Optional, Callable

from core.context import RuntimeContext, AgentContext, RuntimeFlags, ActionRecord
from core.config import get_config
from core.logging import get_logger, start_session, end_session


class RuntimeEngine:
    """
    统一运行时引擎
    
    主循环流程：
    1. collect_state()     - 采集游戏状态
    2. capture_screenshot() - 捕获截图
    3. poll_chat()         - 轮询弹幕
    4. check_vote()        - 检查投票
    5. make_decision()     - AI 决策
    6. apply_guard()       - Action Guard
    7. execute_action()    - 执行动作
    8. log_frame()         - 记录日志
    """
    
    def __init__(self, profile: str = "base"):
        # 配置
        self.config = get_config()
        
        # 上下文
        self.context = RuntimeContext()
        self.context.session_id = str(uuid.uuid4())
        
        # Agent 上下文
        self.agent = AgentContext(self.context)
        
        # 提供者 (将在 initialize 中设置)
        self.state_provider = None
        self.screenshot_provider = None
        self.decision_provider = None
        self.chat_provider = None
        self.vote_provider = None
        self.gift_provider = None
        self.recovery_provider = None
        self.overlay_provider = None
        
        # 运行时状态
        self.running = False
        self.frame_count = 0
        
        # 回调
        self.on_frame: Optional[Callable] = None
        self.on_decision: Optional[Callable] = None
        self.on_error: Optional[Callable] = None
    
    # ============ 初始化 ============
    
    def initialize(self, profile: str = "base", bilibili_room_id: str = "0"):
        """初始化
        
        Args:
            profile: 配置 profile
            bilibili_room_id: Bilibili 房间号
        """
        from core.config import load_config
        self.config = load_config(profile, bilibili_room_id)
        
        # 设置运行时标志
        self.context.flags = RuntimeFlags(
            debug_mode=self.config.runtime.debug,
            dry_run=self.config.runtime.dry_run,
            recording_enabled=self.config.logging.save_screenshots,
        )
        
        # 注册真实提供者
        self._register_providers()
        
        # 启动日志会话
        start_session(profile)
        
        print(f"[Runtime] Initialized with profile: {profile}")
        print(f"[Runtime] Providers ready: state={self.state_provider is not None}, "
              f"decision={self.decision_provider is not None}, "
              f"chat={self.chat_provider is not None}")
    
    def _register_providers(self):
        """注册真实提供者"""
        try:
            config = self.config
            
            # State Provider
            from core.providers import get_state_provider
            self.state_provider = get_state_provider()
            
            # Decision Provider  
            from core.providers import get_decision_provider
            self.decision_provider = get_decision_provider()
            
            # Chat Provider - 根据配置选择模式
            from core.providers import get_chat_provider
            
            # 判断模式
            chat_mode = "mock"
            room_id = ""
            if config.profile == "live":
                chat_mode = "bilibili"
                room_id = getattr(config, 'bilibili_room_id', '0')
                if room_id == '0':
                    print("[Runtime] 警告: 未设置 bilibili_room_id，使用 mock 模式")
                    chat_mode = "mock"
            
            self.chat_provider = get_chat_provider(chat_mode, room_id)
            self.chat_provider.connect()
            
            if chat_mode == "bilibili":
                print(f"[Runtime] 弹幕模式: Bilibili 房间 {room_id}")
            else:
                print("[Runtime] 弹幕模式: Mock")
            
            # Vote Provider
            from core.providers import get_vote_provider
            self.vote_provider = get_vote_provider()
            
            # Gift Provider
            from core.providers import get_gift_provider
            self.gift_provider = get_gift_provider()
            
            # Recovery Provider
            from core.providers import get_recovery_provider
            self.recovery_provider = get_recovery_provider()
            
            # Overlay Provider
            from core.providers import get_overlay_provider
            self.overlay_provider = get_overlay_provider()
            
            # HTTP Server for OBS
            from core.http_server import get_http_server
            self.http_server = get_http_server(8080)
            self.http_server.start()
            
            print("[Runtime] All providers registered successfully")
            
        except Exception as e:
            print(f"[Runtime] Provider registration error: {e}")
            raise
    
    # ============ 主循环 ============
    
    def run(self, max_frames: int = 0):
        """
        运行主循环
        
        Args:
            max_frames: 最大帧数, 0=无限
        """
        self.running = True
        print(f"[Runtime] Starting main loop (max_frames={max_frames})")
        
        start_time = time.time()
        
        try:
            while self.running:
                # 检查帧数限制
                if max_frames > 0 and self.frame_count >= max_frames:
                    print(f"[Runtime] Reached max frames: {max_frames}")
                    break
                
                # 执行一帧 (带错误处理)
                try:
                    self._frame()
                except Exception as e:
                    if self.recovery_provider:
                        recovered = self.recovery_provider.record_error(e, self.frame_count)
                        if not recovered:
                            print(f"[Runtime] Critical error, entering safe mode")
                            self.context.flags.dry_run = True
                    
                    if self.on_error:
                        self.on_error(e)
                    
                    # 继续运行
                    continue
                
                self.frame_count += 1
                
                # 帧率控制
                if self.config.runtime.fps > 0:
                    elapsed = time.time() - start_time
                    expected = self.frame_count / self.config.runtime.fps
                    if elapsed < expected:
                        time.sleep(expected - elapsed)
        
        except KeyboardInterrupt:
            print("[Runtime] Interrupted")
        except Exception as e:
            print(f"[Runtime] Fatal error: {e}")
            if get_logger():
                get_logger().log_error(str(e), {"frame": self.frame_count})
            raise
        finally:
            self._shutdown()
    
    def _frame(self):
        """执行一帧"""
        # 0. 更新恢复提供者
        if self.recovery_provider:
            self.recovery_provider.update_frame()
        
        # 1. 采集状态
        self._collect_state()
        
        # 2. 捕获截图
        self._capture_screenshot()
        
        # 3. 轮询弹幕
        self._poll_chat()
        
        # 4. 检查投票
        self._check_vote()
        
        # 5. 处理礼物
        self._process_gifts()
        
        # 6. 决策
        decision = self._make_decision()
        
        if decision:
            # 7. Action Guard
            decision = self._apply_guard(decision)
            
            # 8. 执行动作
            self._execute_action(decision)
            
            # 9. 记录日志
            self._log_frame(decision)
            
            # 回调
            if self.on_decision:
                self.on_decision(decision)
        
        # 10. 更新 Overlay
        self._update_overlay()
        
        # 更新帧号
        self.context.frame_number = self.frame_count
        
        # 回调
        if self.on_frame:
            self.on_frame(self.context)
    
    def _collect_state(self):
        """采集游戏状态"""
        if self.state_provider:
            try:
                state = self.state_provider.get_state()
                self.context.state_summary = state
            except Exception as e:
                print(f"[Runtime] State collection error: {e}")
                self.context.state_summary = {}
    
    def _capture_screenshot(self):
        """捕获截图"""
        # TODO: 实现真实截图
        # 目前使用空实现
        self.context.screenshot_base64 = ""
        self.context.screenshot_hash = ""
    
    def _poll_chat(self):
        """轮询弹幕"""
        if not self.chat_provider:
            return
        
        try:
            # 获取消息
            while True:
                msg = self.chat_provider.get_message(timeout=0.001)
                if not msg:
                    break
                
                # 添加到上下文
                self.context.recent_messages.append(msg)
                if len(self.context.recent_messages) > 10:
                    self.context.recent_messages = self.context.recent_messages[-10:]
                
                # 检查投票
                if self.vote_provider and msg.get("is_command"):
                    self.vote_provider.process_vote(
                        msg.get("username", ""),
                        msg.get("message", "")
                    )
                
                # 记录日志
                logger = get_logger()
                if logger:
                    logger.log_chat(
                        msg.get("username", "unknown"),
                        msg.get("message", ""),
                        msg.get("is_command", False)
                    )
            
            # 获取聚合上下文
            self.context.chat_context = self.chat_provider.get_context()
            
        except Exception as e:
            print(f"[Runtime] Chat poll error: {e}")
    
    def _check_vote(self):
        """检查投票"""
        if not self.vote_provider:
            return
        
        try:
            # 检查是否需要发起投票
            if not self.context.vote_active:
                self.vote_provider.check_and_start_vote(self.context)
            
            # 获取投票状态
            status = self.vote_provider.get_status()
            self.context.vote_active = status.get("voting_active", False)
            self.context.vote_title = status.get("vote_title", "")
            self.context.vote_options = status.get("vote_options", [])
            self.context.vote_counts = status.get("vote_counts", {})
            self.context.vote_deadline = status.get("vote_deadline", 0)
            
        except Exception as e:
            print(f"[Runtime] Vote check error: {e}")
    
    def _process_gifts(self):
        """处理礼物"""
        if not self.gift_provider:
            return
        
        try:
            self.context.gift_context = self.gift_provider.get_context()
            
            # 更新 AI 模式
            mode_config = self.context.gift_context.get("active_mode", {})
            if mode_config:
                self.context.active_mode = mode_config
            
            self.context.active_rules = self.context.gift_context.get("active_rules", [])
            self.context.active_tasks = self.context.gift_context.get("active_tasks", [])
            
        except Exception as e:
            print(f"[Runtime] Gift process error: {e}")
    
    def _make_decision(self) -> Optional[dict]:
        """
        做出决策
        
        决策流程：
        1. 投票结果优先
        2. 战斗/导航策略
        3. Vision AI
        4. 默认等待
        """
        if not self.decision_provider:
            # 没有决策提供者，使用策略
            return self._make_strategy_decision()
        
        try:
            # 1. 检查投票结果
            if self.context.vote_active and self.vote_provider:
                vote_result = self.vote_provider.get_result()
                if vote_result:
                    return {
                        "action": vote_result.get("action", "WAIT"),
                        "reason": vote_result.get("reason", "投票结果"),
                        "confidence": 0.9,
                        "source": "vote",
                    }
            
            # 2. 尝试 Vision AI 决策
            decision = self.decision_provider.decide(self.context)
            
            # 3. 综合导航/战斗策略
            state = self.context.state_summary
            last_action = self.context.last_decision_action if self.context.last_action else ""
            
            from modules.strategy.navigation import get_combined_decision
            
            combined = get_combined_decision(
                state=state,
                chat_context=self.context.chat_context,
                last_action=last_action,
                vision_decision=decision,
            )
            
            # 4. 更新上下文
            self.context.last_decision_action = combined.get("action", "")
            self.context.last_decision_reason = combined.get("reason", "")
            self.context.last_decision_confidence = combined.get("confidence", 0.0)
            
            return combined
            
        except Exception as e:
            print(f"[Runtime] Decision error: {e}")
            if self.recovery_provider:
                self.recovery_provider.record_api_failure()
            return None
    
    def _make_strategy_decision(self) -> Optional[dict]:
        """使用策略做出决策 (无 AI 时)"""
        state = self.context.state_summary
        last_action = self.context.last_decision_action if self.context.last_action else ""
        
        from modules.strategy.navigation import get_combined_decision
        
        return get_combined_decision(
            state=state,
            chat_context=self.context.chat_context,
            last_action=last_action,
        )
    
    def _apply_guard(self, decision: dict) -> dict:
        """应用 Action Guard"""
        try:
            from modules.vision import ActionGuard
            
            action = decision.get("action", "")
            state = self.context.state_summary
            
            # 验证
            valid, reason = ActionGuard.validate(action, state)
            
            if not valid:
                # 替换为合法动作
                action = ActionGuard.sanitize(action, state)
                decision["action"] = action
                decision["reason"] = f"{decision.get('reason', '')} (guard: {reason})"
        
        except Exception as e:
            print(f"[Runtime] Guard error: {e}")
        
        return decision
    
    def _execute_action(self, decision: dict):
        """执行动作到模拟器"""
        if self.context.flags.dry_run:
            if self.context.flags.debug_mode:
                print(f"[Runtime] Dry run: {decision.get('action')}")
            return
        
        action = decision.get("action", "")
        
        # 记录到历史
        record = ActionRecord(
            action=action,
            reason=decision.get("reason", ""),
            source=decision.get("source", "ai"),
            confidence=decision.get("confidence", 1.0),
            frame=self.frame_count,
        )
        
        self.context.action_history.append(record)
        self.context.last_action = record
        
        # 执行实际动作到模拟器
        try:
            from modules.context import context
            
            if context.emulator is None:
                if self.context.flags.debug_mode:
                    print("[Runtime] No emulator connected")
                return
            
            # 动作映射
            action_map = {
                "PRESS_A": "A",
                "PRESS_B": "B",
                "MOVE_UP": "Up",
                "MOVE_DOWN": "Down",
                "MOVE_LEFT": "Left",
                "MOVE_RIGHT": "Right",
            }
            
            key = action_map.get(action)
            
            if key:
                # 按下
                context.emulator.press_button(key)
                context.emulator.run_single_frame()
                
                # 释放
                context.emulator.release_button(key)
                
                if self.context.flags.debug_mode:
                    print(f"[Runtime] Pressed: {key}")
            elif action == "WAIT":
                # 等待一帧
                context.emulator.run_single_frame()
            else:
                if self.context.flags.debug_mode:
                    print(f"[Runtime] Unknown action: {action}")
                    
        except Exception as e:
            print(f"[Runtime] Execute error: {e}")
    
    def _log_frame(self, decision: dict):
        """记录帧日志"""
        logger = get_logger()
        if not logger:
            return
        
        logger.log_decision(self.context, decision)
    
    def _update_overlay(self):
        """更新 Overlay"""
        try:
            # 1. 更新文件 Overlay
            if self.overlay_provider:
                self.overlay_provider.update(self.context)
                
                if self.context.vote_active:
                    self.overlay_provider.show_vote({
                        "voting_active": self.context.vote_active,
                        "vote_title": self.context.vote_title,
                        "vote_options": self.context.vote_options,
                        "vote_counts": self.context.vote_counts,
                        "vote_deadline": self.context.vote_deadline,
                    })
            
            # 2. 更新 HTTP 服务器
            if hasattr(self, 'http_server') and self.http_server:
                status = {
                    "timestamp": time.time(),
                    "frame": self.frame_count,
                    "scene": self.context.state_summary.get("scene", "unknown"),
                    "is_battle": self.context.state_summary.get("is_battle", False),
                    "last_action": self.context.last_decision_action,
                    "last_reason": self.context.last_decision_reason,
                    "mode": self.context.active_mode.get("mode", "auto"),
                    "chat_activity": self.context.get_chat_activity(),
                    "active_rules": len(self.context.active_rules),
                    "active_tasks": len(self.context.active_tasks),
                    "vote_active": self.context.vote_active,
                }
                self.http_server.update_status(status)
                
                if self.context.vote_active:
                    self.http_server.update_vote({
                        "title": self.context.vote_title,
                        "options": self.context.vote_options,
                        "counts": self.context.vote_counts,
                    })
            
        except Exception as e:
            print(f"[Runtime] Overlay update error: {e}")
    
    def _shutdown(self):
        """关闭"""
        self.running = False
        
        # 断开 chat
        if self.chat_provider:
            try:
                self.chat_provider.disconnect()
            except:
                pass
        
        # 结束日志会话
        summary = {
            "total_frames": self.frame_count,
            "total_decisions": len(self.context.action_history),
        }
        end_session(summary)
        
        print(f"[Runtime] Shutdown complete")
    
    def stop(self):
        """停止"""
        self.running = False


# 全局实例
_runtime: Optional[RuntimeEngine] = None


def get_runtime() -> RuntimeEngine:
    global _runtime
    if _runtime is None:
        _runtime = RuntimeEngine()
    return _runtime


def create_runtime(profile: str = "base", bilibili_room_id: str = "0") -> RuntimeEngine:
    """创建运行时
    
    Args:
        profile: 配置 profile (base, mock, live, safe, dev)
        bilibili_room_id: Bilibili 房间号
    """
    global _runtime
    _runtime = RuntimeEngine()
    _runtime.initialize(profile, bilibili_room_id)
    return _runtime
