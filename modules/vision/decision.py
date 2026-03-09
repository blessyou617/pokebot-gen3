"""
Vision Decision Engine - 完整版
包含：
1. RealVisionDecider (OpenAI API)
2. Vision 调用策略 (本地规则优先)
3. 截图 Hash 缓存
4. Action Guard
5. 日志数据集
6. Cooldown
"""

import json
import time
import os
import hashlib
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum

try:
    import openai
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False


class Action(Enum):
    """标准化动作集合"""
    PRESS_A = "PRESS_A"
    PRESS_B = "PRESS_B"
    MOVE_UP = "MOVE_UP"
    MOVE_DOWN = "MOVE_DOWN"
    MOVE_LEFT = "MOVE_LEFT"
    MOVE_RIGHT = "MOVE_RIGHT"
    WAIT = "WAIT"


@dataclass
class DecisionPayload:
    """
    标准决策负载
    
    Fields:
    - action: 标准化动作
    - reason: 决策原因
    - confidence: 置信度     - source:0-1
 决策来源 (ai/local/chat/vote)
    - timestamp: 时间戳
    """
    action: str
    reason: str
    confidence: float = 1.0
    timestamp: float = field(default_factory=time.time)
    source: str = "ai"  # ai, local, chat, vote


@dataclass
class DecisionRequest:
    """
    决策请求
    
    包含所有决策所需输入：
    - screenshot_base64: 当前帧截图
    - state_summary: 内存状态摘要
    - action_history: 最近动作历史
    - chat_context: 弹幕上下文摘要 (新增)
    - ai_mode: AI 模式
    - frame_number: 当前帧号
    """
    screenshot_base64: str = ""
    state_summary: dict = field(default_factory=dict)
    action_history: list = field(default_factory=list)
    chat_context: dict = field(default_factory=dict)  # 新增：弹幕上下文
    ai_mode: str = "auto"  # auto, aggressive, passive, chat_listen
    frame_number: int = 0


class PerceptualHasher:
    """
    感知哈希 - 检测画面变化
    
    使用简化的感知哈希算法
    比较两次画面的相似度
    """
    
    @staticmethod
    def compute_hash(image_base64: str) -> str:
        """
        计算图像的感知哈希
        
        如果 image_base64 为空，返回特殊值
        """
        if not image_base64:
            return "empty"
        
        # 简单哈希：取 base64 的前 256 字符
        # 实际应该用 PIL Image 计算感知哈希
        return hashlib.md5(image_base64[:1000].encode()).hexdigest()[:16]
    
    @staticmethod
    def is_similar(hash1: str, hash2: str, threshold: float = 0.9) -> bool:
        """比较两个哈希是否相似"""
        if hash1 == "empty" or hash2 == "empty":
            return False
        return hash1 == hash2  # 简化：完全相同才复用


class ActionGuard:
    """
    Action Guard - 防止非法动作
    
    规则：
    - 战斗中不能 MOVE_*
    - 菜单中不能 MOVE_*
    - 只能输出预定义动作
    """
    
    # 预定义合法动作
    VALID_ACTIONS = {a.value for a in Action}
    
    # 场景 -> 合法动作映射
    SCENE_RULES = {
        "battle": ["PRESS_A", "PRESS_B", "WAIT"],
        "battle_menu": ["PRESS_A", "PRESS_B", "WAIT"],  
        "menu": ["PRESS_A", "PRESS_B", "WAIT"],
        "dialogue": ["PRESS_A", "PRESS_B", "WAIT"],
        "overworld": ["PRESS_A", "PRESS_B", "MOVE_UP", "MOVE_DOWN", "MOVE_LEFT", "MOVE_RIGHT", "WAIT"],
        "unknown": ["PRESS_A", "PRESS_B", "WAIT"],
    }
    
    @classmethod
    def get_scene(cls, state: dict) -> str:
        """判断场景"""
        if state.get("is_battle"):
            if state.get("in_battle_menu"):
                return "battle_menu"
            return "battle"
        if state.get("is_menu"):
            return "menu"
        if state.get("is_dialogue"):
            return "dialogue"
        if state.get("is_overworld"):
            return "overworld"
        return "unknown"
    
    @classmethod
    def validate(cls, action: str, state: dict) -> tuple[bool, str]:
        """
        验证动作是否合法
        
        Returns:
            (is_valid, reason)
        """
        # 1. 检查是否预定义动作
        if action not in cls.VALID_ACTIONS:
            return False, f"未定义动作: {action}"
        
        # 2. 检查场景规则
        scene = cls.get_scene(state)
        allowed = cls.SCENE_RULES.get(scene, cls.SCENE_RULES["unknown"])
        
        if action not in allowed:
            return False, f"场景 {scene} 不允许 {action}"
        
        return True, "合法"
    
    @classmethod
    def sanitize(cls, action: str, state: dict) -> str:
        """规范化动作，不合法则返回默认"""
        valid, reason = cls.validate(action, state)
        if valid:
            return action
        
        # 返回场景默认动作
        scene = cls.get_scene(state)
        defaults = {
            "battle": "PRESS_A",
            "battle_menu": "PRESS_A",
            "menu": "PRESS_B",
            "dialogue": "PRESS_A",
            "overworld": "WAIT",
            "unknown": "WAIT",
        }
        default = defaults.get(scene, "WAIT")
        print(f"[Guard] 动作 {action} 不合法，替换为 {default} ({reason})")
        return default


class VisionDatasetLogger:
    """
    Vision 日志数据集
    
    记录决策数据到本地
    """
    
    def __init__(self, log_dir: str = "./logs/vision_dataset"):
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)
        
        # 当前会话
        self.session_id = int(time.time())
        self.session_file = f"{log_dir}/session_{self.session_id}.jsonl"
    
    def log(self, request: DecisionRequest, decision: DecisionPayload, 
            api_called: bool = False):
        """记录一条决策 (基础版)"""
        entry = {
            "timestamp": time.time(),
            "frame": request.frame_number,
            "state_summary": request.state_summary,
            "action": decision.action,
            "reason": decision.reason,
            "confidence": decision.confidence,
            "api_called": api_called,
        }
        
        with open(self.session_file, "a") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    
    def log_with_chat(self, request: DecisionRequest, decision: DecisionPayload,
                      api_called: bool = False, chat_influence: bool = False,
                      chat_adopted: str = None, vote_influence: bool = False,
                      vote_action: str = None):
        """
        记录决策 (含弹幕和投票信息)
        
        新增字段：
        - chat_context: 弹幕上下文
        - chat_influence: 是否受弹幕影响
        - chat_adopted: 采纳的弹幕动作
        - vote_influence: 是否受投票影响
        - vote_action: 投票动作
        """
        entry = {
            "timestamp": time.time(),
            "frame": request.frame_number,
            
            # 游戏状态
            "state_summary": request.state_summary,
            
            # 决策
            "action": decision.action,
            "reason": decision.reason,
            "confidence": decision.confidence,
            "source": decision.source,
            "api_called": api_called,
            
            # 弹幕上下文
            "chat_context": request.chat_context,
            
            # 弹幕影响
            "chat_influence": chat_influence,
            "chat_adopted": chat_adopted,
            
            # 投票影响
            "vote_influence": vote_influence,
            "vote_action": vote_action,
        }
        
        with open(self.session_file, "a") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    
    def get_recent(self, count: int = 10) -> list:
        """获取最近记录"""
        if not os.path.exists(self.session_file):
            return []
        
        entries = []
        with open(self.session_file, "r") as f:
            for line in f:
                try:
                    entries.append(json.loads(line))
                except:
                    pass
                if len(entries) >= count:
                    break
        return entries[-count:]


class VisionDecisionEngine:
    """
    完整版视觉决策引擎
    
    特性：
    1. 本地规则优先 (减少 API 调用)
    2. 截图 Hash 缓存 (避免重复)
    3. Action Guard (防止非法动作)
    4. 数据集日志
    5. Cooldown 机制
    """
    
    def __init__(self, enabled: bool = False):
        self.enabled = enabled
        
        # 决策器
        self._decider: Optional[VisionDecider] = None
        
        # 投票集成
        self._voting_integration = None
        
        # 状态
        self._action_history: list[dict] = []
        self._max_history = 10
        
        # 截图缓存
        self._last_image_hash: str = ""
        self._last_decision: Optional[DecisionPayload] = None
        
        # Cooldown
        self._last_api_call_time: float = 0
        self._api_cooldown: float = 2.0  # 默认2秒
        
        # 数据集
        self._dataset_logger = VisionDatasetLogger()
        
    def enable(self):
        self.enabled = True
        
    def disable(self):
        self.enabled = False
        
    def is_enabled(self) -> bool:
        return self.enabled
    
    def set_decider(self, decider: 'VisionDecider'):
        self._decider = decider
    
    def set_api_cooldown(self, seconds: float):
        """设置 API cooldown"""
        self._api_cooldown = seconds
    
    def set_voting_integration(self, voting_integration):
        """设置投票集成"""
        self._voting_integration = voting_integration
    
    def check_vote(self, state_summary: dict, chat_context: dict, 
                   ai_confidence: float = 1.0) -> bool:
        """
        检查并发起投票
        
        Returns:
            是否成功发起投票
        """
        if not self._voting_integration:
            return False
        
        last_action = ""
        if self._action_history:
            last_action = self._action_history[-1].get("action", "")
        
        return self._voting_integration.check_and_start_vote(
            state_summary=state_summary,
            chat_context=chat_context,
            ai_confidence=ai_confidence,
            last_action=last_action,
        )
    
    def get_vote_result(self) -> tuple[str, str]:
        """
        获取投票结果
        
        Returns:
            (action, reason)
        """
        if not self._voting_integration:
            return None, None
        return self._voting_integration.get_vote_result_action()
    
    def apply_vote_result(self) -> tuple[str, str]:
        """
        应用投票结果
        
        Returns:
            (action, reason)
        """
        if not self._voting_integration:
            return None, None
        return self._voting_integration.apply_vote_result()
    
    def add_action_to_history(self, action: str, reason: str):
        """添加动作到历史"""
        self._action_history.append({
            "action": action,
            "reason": reason,
            "timestamp": time.time()
        })
        if len(self._action_history) > self._max_history:
            self._action_history = self._action_history[-self._max_history:]
    
    def should_call_api(self, request: DecisionRequest) -> tuple[bool, str]:
        """
        判断是否应该调用 API
        
        本地规则优先策略：
        - 对话框 → 不调用，直接 PRESS_A
        - 战斗菜单 → 不调用，直接 PRESS_A  
        - HP 低 → 不调用，保守行为
        - overworld 导航 → 调用
        - stuck > 3 → 调用
        - 未知界面 → 调用
        """
        state = request.state_summary
        
        # 1. 对话框 - 本地处理
        if state.get("is_dialogue"):
            return False, "对话框，本地处理"
        
        # 2. 战斗菜单 - 本地处理
        if state.get("is_battle") and state.get("in_battle_menu"):
            return False, "战斗菜单，本地处理"
        
        # 3. HP 低 - 保守行为
        active_hp = state.get("active_pokemon_hp", 100)
        max_hp = state.get("active_pokemon_max_hp", 100)
        if max_hp > 0 and active_hp / max_hp < 0.2:
            return False, "HP 低，保守行为"
        
        # 4. 检查 cooldown
        now = time.time()
        if now - self._last_api_call_time < self._api_cooldown:
            return False, f"Cooldown 中 ({self._api_cooldown}s)"
        
        # 5. 画面没变 - 复用上次决策
        image_hash = PerceptualHasher.compute_hash(request.screenshot_base64)
        if PerceptualHasher.is_similar(image_hash, self._last_image_hash):
            if self._last_decision:
                return False, f"画面相同，复用上次决策: {self._last_decision.action}"
        
        # 6. 未知界面 - 调用 API
        if state.get("scene") == "unknown":
            return True, "未知界面"
        
        # 7. Overworld 导航 - 调用
        if state.get("is_overworld"):
            # 检查是否 stuck
            if self._is_stuck():
                return True, "卡住了"
            return True, "Overworld 导航"
        
        # 默认：调用 API
        return True, "默认调用"
    
    def _is_stuck(self) -> bool:
        """检查是否卡住了"""
        if len(self._action_history) < 3:
            return False
        
        # 连续相同动作 = 卡住
        recent = self._action_history[-3:]
        if len(set(h["action"] for h in recent)) == 1:
            return True
        return False
    
    def get_decision(self, request: DecisionRequest) -> Optional[DecisionPayload]:
        """
        获取决策
        
        决策流程：
        1. 检查是否应该调用 API
        2. 获取基础决策 (本地规则 或 API)
        3. 检查弹幕优先级
        4. 应用弹幕建议 (不能绕过 Action Guard)
        5. 记录日志
        """
        if not self.enabled:
            return None
        
        # 1. 检查是否应该调用 API
        should_call, reason = self.should_call_api(request)
        api_called = False
        
        # 2. 获取基础决策
        if should_call and self._decider:
            base_decision = self._decider.decide(request)
            api_called = True
            self._last_api_call_time = time.time()
        else:
            # 3. 本地规则决策
            base_decision = self._local_decision(request, reason)
        
        if not base_decision:
            return None
        
        # 4. 弹幕优先级处理
        chat_ctx = request.chat_context
        chat_influence = False
        chat_adopted_action = None
        
        if chat_ctx and isinstance(chat_ctx, dict):
            # 检查弹幕权重
            chat_weight = chat_ctx.get("activity_level", 0.0)
            has_command = chat_ctx.get("has_clear_command", False)
            
            # 决策：是否采纳弹幕建议
            # - 活跃度高 或 有明确命令 -> 提高弹幕权重
            # - AI 模式为 chat_listen -> 高权重
            # - AI 模式为 aggressive -> 低权重
            
            ai_mode = request.ai_mode
            adopt_chat = False
            
            if ai_mode == "chat_listen":
                adopt_chat = has_command or chat_weight > 0.3
            elif ai_mode == "passive":
                adopt_chat = has_command and chat_weight > 0.5
            elif ai_mode == "aggressive":
                adopt_chat = False
            else:  # auto
                adopt_chat = has_command and chat_weight > 0.2
            
            if adopt_chat:
                # 获取弹幕建议
                suggestions = chat_ctx.get("frequent_suggestions", [])
                main_directions = chat_ctx.get("main_directions", [])
                
                # 尝试采纳弹幕建议
                if suggestions:
                    suggested_cmd = suggestions[0][0]  # 最频繁的建议
                    
                    # 转换命令到动作
                    cmd_to_action = {
                        "a": "PRESS_A",
                        "b": "PRESS_B",
                        "up": "MOVE_UP",
                        "down": "MOVE_DOWN",
                        "left": "MOVE_LEFT",
                        "right": "MOVE_RIGHT",
                        "catch": "PRESS_A",
                        "run": "PRESS_B",
                        "attack": "PRESS_A",
                        "fight": "PRESS_A",
                    }
                    
                    suggested_action = cmd_to_action.get(suggested_cmd)
                    
                    if suggested_action:
                        # Action Guard 检查
                        if ActionGuard.validate(suggested_action, request.state_summary)[0]:
                            chat_adopted_action = suggested_action
                            chat_influence = True
        
        # 5. 应用弹幕影响
        if chat_influence and chat_adopted_action:
            final_action = chat_adopted_action
            final_reason = f"弹幕建议: {chat_adopted_action}"
        else:
            final_action = base_decision.action
            final_reason = base_decision.reason
        
        # 6. Action Guard (最后防线)
        final_action = ActionGuard.sanitize(final_action, request.state_summary)
        
        # 7. 构建最终决策
        decision = DecisionPayload(
            action=final_action,
            reason=final_reason,
            confidence=base_decision.confidence
        )
        
        # 8. 记录
        if decision:
            self._last_image_hash = PerceptualHasher.compute_hash(request.screenshot_base64)
            self._last_decision = decision
            self.add_action_to_history(decision.action, decision.reason)
            
            # 记录到数据集 (包含弹幕信息)
            self._dataset_logger.log_with_chat(
                request, decision, api_called,
                chat_influence=chat_influence,
                chat_adopted=chat_adopted_action
            )
        
        return decision
    
    def _local_decision(self, request: DecisionRequest, reason: str) -> Optional[DecisionPayload]:
        """本地规则决策"""
        state = request.state_summary
        
        # 对话框
        if state.get("is_dialogue"):
            return DecisionPayload(
                action=Action.PRESS_A.value,
                reason=f"对话框推进 ({reason})",
                confidence=0.9
            )
        
        # 战斗菜单
        if state.get("is_battle") and state.get("in_battle_menu"):
            return DecisionPayload(
                action=Action.PRESS_A.value,
                reason=f"战斗菜单 ({reason})",
                confidence=0.9
            )
        
        # HP 低 - 逃跑
        if state.get("is_battle"):
            active_hp = state.get("active_pokemon_hp", 100)
            max_hp = state.get("active_pokemon_max_hp", 100)
            if max_hp > 0 and active_hp / max_hp < 0.2:
                return DecisionPayload(
                    action=Action.PRESS_B.value,
                    reason=f"HP 低 ({active_hp}/{max_hp})，选择逃跑",
                    confidence=0.8
                )
            
            return DecisionPayload(
                action=Action.PRESS_A.value,
                reason=f"战斗 ({reason})",
                confidence=0.7
            )
        
        # 菜单
        if state.get("is_menu"):
            return DecisionPayload(
                action=Action.PRESS_B.value,
                reason=f"菜单操作 ({reason})",
                confidence=0.6
            )
        
        # 等待
        return DecisionPayload(
            action=Action.WAIT.value,
            reason=f"等待 ({reason})",
            confidence=0.5
        )
    
    def action_to_keys(self, action: str) -> list[str]:
        """动作转按键"""
        # GBA 按钮映射
        key_map = {
            "PRESS_A": ["A"],
            "PRESS_B": ["B"],
            "MOVE_UP": ["Up"],
            "MOVE_DOWN": ["Down"],
            "MOVE_LEFT": ["Left"],
            "MOVE_RIGHT": ["Right"],
            "WAIT": [],
        }
        
        # 战斗动作映射 (转换为 GBA 按钮)
        battle_map = {
            "ATTACK_1": ["A"],        # 第一招
            "ATTACK_2": ["Down", "A"], # 第二招 (需要先按向下)
            "ATTACK_3": ["Down", "Down", "A"], # 第三招
            "ATTACK_4": ["Down", "Down", "Down", "A"], # 第四招
            "RUN": ["B"],             # 逃跑
            "CATCH": ["A"],           # 捕捉
        }
        
        # 先检查战斗动作
        if action in battle_map:
            return battle_map[action]
        
        return key_map.get(action, ["A"])


# ============ 决策器基类 ============

class VisionDecider:
    """决策器基类"""
    def decide(self, request: DecisionRequest) -> Optional[DecisionPayload]:
        raise NotImplementedError


# ============ Mock 决策器 ============

class MockVisionDecider(VisionDecider):
    """Mock 决策器 - 基于规则"""
    
    def decide(self, request: DecisionRequest) -> Optional[DecisionPayload]:
        import random
        
        state = request.state_summary
        
        # 战斗
        if state.get("is_battle"):
            if "shiny" in state.get("opponent", "").lower():
                return DecisionPayload(
                    action=Action.PRESS_A.value,
                    reason=f"稀有: {state.get('opponent')}",
                    confidence=0.95
                )
            
            actions = [
                (Action.PRESS_A.value, "攻击", 0.7),
                (Action.PRESS_B.value, "逃跑", 0.2),
                (Action.WAIT.value, "等待", 0.1),
            ]
            r = random.random()
            cum = 0
            for action, reason, prob in actions:
                cum += prob
                if r < cum:
                    return DecisionPayload(action=action, reason=reason, confidence=prob)
        
        # 菜单
        if state.get("is_menu"):
            return DecisionPayload(action=Action.PRESS_B.value, reason="退出菜单", confidence=0.8)
        
        # Overworld
        directions = [Action.MOVE_UP, Action.MOVE_DOWN, Action.MOVE_LEFT, Action.MOVE_RIGHT, Action.WAIT]
        action = random.choice(directions)
        
        # 避免重复
        if request.action_history:
            last = request.action_history[-1].get("action", "")
            if action.value == last:
                action = random.choice([a for a in directions if a.value != last])
        
        return DecisionPayload(action=action.value, reason="探索", confidence=0.5)


# ============ 真实 API 决策器 ============

class RealVisionDecider(VisionDecider):
    """
    真实 LLM 决策器
    
    调用 OpenAI GPT-4 Vision API
    """
    
    def __init__(self, api_key: str, model: str = "gpt-4o"):
        if not HAS_OPENAI:
            raise ImportError("openai package not installed")
        
        self.client = openai.OpenAI(api_key=api_key)
        self.model = model
    
    def decide(self, request: DecisionRequest) -> Optional[DecisionPayload]:
        """调用 API 获取决策"""
        
        # 构建 prompt
        prompt = self._build_prompt(request)
        
        try:
            # 调用 API
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": """你是一个宝可梦游戏 AI。请根据当前画面决定下一步动作。

可用动作（严格选择其一）：
- PRESS_A: 确认/攻击
- PRESS_B: 取消/逃跑  
- MOVE_UP/DOWN/LEFT/RIGHT: 移动
- WAIT: 等待

请返回严格的 JSON 格式：
{"action": "动作名", "reason": "原因", "confidence": 0.0-1.0}"""
                    },
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{request.screenshot_base64}"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=200,
                temperature=0.7
            )
            
            # 解析响应
            content = response.choices[0].message.content
            
            # 提取 JSON
            return self._parse_response(content)
            
        except Exception as e:
            print(f"[RealVision] API error: {e}")
            return None
    
    def _build_prompt(self, request: DecisionRequest) -> str:
        """构建 prompt"""
        state = request.state_summary
        
        prompt = f"""当前游戏状态：
- 场景: {state.get('game_state', 'unknown')}
- 战斗: {state.get('is_battle', False)}
- 菜单: {state.get('is_menu', False)}
- 队伍: {state.get('party_count', 0)} 只宝可梦

"""
        
        if state.get("active_pokemon_name"):
            prompt += f"我方: {state['active_pokemon_name']} HP:{state.get('active_pokemon_hp', '?')}/{state.get('active_pokemon_max_hp', '?')}\n"
        
        if state.get("opponent"):
            prompt += f"对手: {state['opponent']}\n"
        
        if request.action_history:
            recent = request.action_history[-3:]
            prompt += f"\n最近动作: {[h['action'] for h in recent]}"
        
        return prompt
    
    def _parse_response(self, content: str) -> Optional[DecisionPayload]:
        """解析 API 响应"""
        import re
        
        # 尝试提取 JSON
        json_match = re.search(r'\{[^{}]*\}', content, re.DOTALL)
        
        if not json_match:
            print(f"[RealVision] No JSON found in: {content[:100]}")
            return None
        
        try:
            data = json.loads(json_match.group())
            
            action = data.get("action", "").upper()
            reason = data.get("reason", "")
            confidence = float(data.get("confidence", 0.5))
            
            # 规范化动作名
            action_map = {
                "A": "PRESS_A",
                "B": "PRESS_B", 
                "UP": "MOVE_UP",
                "DOWN": "MOVE_DOWN",
                "LEFT": "MOVE_LEFT",
                "RIGHT": "MOVE_RIGHT",
            }
            action = action_map.get(action, action)
            
            # 验证动作
            if action not in {a.value for a in Action}:
                print(f"[RealVision] Invalid action: {action}")
                return None
            
            return DecisionPayload(
                action=action,
                reason=reason[:100],
                confidence=min(1.0, max(0.0, confidence))
            )
            
        except (json.JSONDecodeError, ValueError) as e:
            print(f"[RealVision] Parse error: {e}")
            return None


# ============ 全局实例 ============

vision_engine = VisionDecisionEngine(enabled=False)


def get_vision_engine() -> VisionDecisionEngine:
    return vision_engine


def create_real_decider(api_key: str, model: str = "gpt-4o") -> RealVisionDecider:
    """创建真实决策器"""
    return RealVisionDecider(api_key, model)
