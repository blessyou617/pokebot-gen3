"""
AI Decision Engine - 真实状态接入版
"""

import json
from dataclasses import dataclass
from enum import Enum
from typing import Optional
from modules.context import context
from modules.memory import get_game_state, GameState
from modules.battle_state import get_battle_state, BattleState
from modules.pokemon import Pokemon


class DecisionType(Enum):
    """可被 AI 替代的决策类型"""
    BATTLE_ACTION = "battle_action"
    ENCOUNTER_ACTION = "encounter_action"
    MENU_NAVIGATION = "menu_navigation"
    MOVEMENT = "movement"


@dataclass
class GameStateInfo:
    """真实游戏状态信息"""
    # 基础状态
    game_state: str  # GameState 枚举名
    is_battle: bool
    is_overworld: bool
    is_menu: bool
    
    # 位置信息
    map_name: str = ""
    
    # 队伍信息
    party_count: int = 0
    active_pokemon_hp: int = 0
    active_pokemon_max_hp: int = 0
    active_pokemon_name: str = ""
    
    # 战斗信息
    opponent_name: str = ""
    opponent_level: int = 0
    opponent_hp: int = 0
    battle_type: str = ""
    
    # 原始对象（用于高级决策）
    _battle_state: Optional[BattleState] = None


class AIDecision:
    """AI 决策结果"""
    def __init__(self, action: str, decision_type: DecisionType, confidence: float, reasoning: str):
        self.action = action
        self.decision_type = decision_type
        self.confidence = confidence
        self.reasoning = reasoning


class AIDecisionEngine:
    """
    AI 决策引擎 - 真实状态版
    
    复用 pokebot-gen3 的现有状态：
    - get_game_state() -> GameState
    - get_battle_state() -> BattleState
    - context.battle() -> Battle
    """
    
    def __init__(self, enabled: bool = False, use_mock: bool = False):
        self.enabled = enabled
        self.use_mock = use_mock
        self.last_decision: Optional[AIDecision] = None
        self._consecutive_failures = 0
        self._max_failures = 3
        
    def enable(self):
        self.enabled = True
        
    def disable(self):
        self.enabled = False
        
    def is_enabled(self) -> bool:
        return self.enabled
    
    def get_game_state_info(self) -> Optional[GameStateInfo]:
        """
        获取真实游戏状态
        
        使用现有 API:
        - get_game_state() -> GameState
        - get_battle_state() -> BattleState
        - context.battle
        """
        try:
            # 1. 获取基础游戏状态
            state = get_game_state()
            state_str = str(state.name) if state else "UNKNOWN"
            
            # 2. 判断场景
            is_battle = state == GameState.BATTLE
            is_overworld = state == GameState.OVERWORLD
            is_menu = state in [GameState.BAG_MENU, GameState.PARTY_MENU]
            
            # 3. 队伍信息
            party_count = 0
            active_hp = 0
            active_max_hp = 0
            active_name = ""
            
            if context.battle:
                player_mon = context.battle.player
                if player_mon:
                    party_count = len(context.battle.player_party)
                    active_hp = player_mon.current_hp
                    active_max_hp = player_mon.max_hp
                    active_name = player_mon.name if hasattr(player_mon, 'name') else "Unknown"
            
            # 4. 对手信息
            opponent_name = ""
            opponent_level = 0
            opponent_hp = 0
            
            if is_battle and context.battle:
                enemy_mon = context.battle.opponent
                if enemy_mon:
                    opponent_name = enemy_mon.name if hasattr(enemy_mon, 'name') else "Unknown"
                    opponent_level = enemy_mon.level if hasattr(enemy_mon, 'level') else 0
                    opponent_hp = enemy_mon.current_hp if hasattr(enemy_mon, 'current_hp') else 0
            
            # 5. 获取战斗状态
            battle_state = None
            if is_battle:
                try:
                    battle_state = get_battle_state()
                except:
                    pass
            
            return GameStateInfo(
                game_state=state_str,
                is_battle=is_battle,
                is_overworld=is_overworld,
                is_menu=is_menu,
                party_count=party_count,
                active_pokemon_hp=active_hp,
                active_pokemon_max_hp=active_max_hp,
                active_pokemon_name=active_name,
                opponent_name=opponent_name,
                opponent_level=opponent_level,
                opponent_hp=opponent_hp,
                battle_type=str(state) if state else "",
                _battle_state=battle_state,
            )
            
        except Exception as e:
            print(f"[AI] Error getting game state: {e}")
            return None
    
    def get_decision(self, state_info: GameStateInfo, decision_type: DecisionType) -> Optional[AIDecision]:
        """获取 AI 决策"""
        if not self.enabled:
            return None
            
        if not state_info:
            return None
            
        # 根据游戏状态做决策
        if state_info.is_battle:
            return self._battle_decision(state_info)
        elif state_info.is_menu:
            return self._menu_decision(state_info)
        else:
            return self._overworld_decision(state_info)
    
    def _battle_decision(self, state_info: GameStateInfo) -> AIDecision:
        """战斗决策"""
        # 简单策略逻辑
        if state_info.opponent_name:
            # 如果血量低，可能需要逃跑
            if state_info.active_pokemon_hp < state_info.active_pokemon_max_hp * 0.3:
                return AIDecision(
                    action="RUN",
                    decision_type=DecisionType.BATTLE_ACTION,
                    confidence=0.8,
                    reasoning=f"Low HP ({state_info.active_pokemon_hp}/{state_info.active_pokemon_max_hp})"
                )
            
            # 检查是否是稀有问题素
            if any(x in state_info.opponent_name.lower() for x in ["shiny", "闪光", "异色", "legendary"]):
                return AIDecision(
                    action="CATCH",
                    decision_type=DecisionType.BATTLE_ACTION,
                    confidence=0.95,
                    reasoning=f"Rare pokemon: {state_info.opponent_name}"
                )
        
        # 默认战斗
        return AIDecision(
            action="ATTACK_1",
            decision_type=DecisionType.BATTLE_ACTION,
            confidence=0.7,
            reasoning="Default battle"
        )
    
    def _menu_decision(self, state_info: GameStateInfo) -> AIDecision:
        """菜单决策"""
        return AIDecision(
            action="B",
            decision_type=DecisionType.MENU_NAVIGATION,
            confidence=0.6,
            reasoning="Exit menu"
        )
    
    def _overworld_decision(self, state_info: GameStateInfo) -> AIDecision:
        """野外决策"""
        import random
        directions = ["UP", "DOWN", "LEFT", "RIGHT"]
        return AIDecision(
            action=random.choice(directions),
            decision_type=DecisionType.MOVEMENT,
            confidence=0.5,
            reasoning="Random movement"
        )
    
    def get_action_keys(self, decision: AIDecision) -> list[str]:
        """将决策转换为按键"""
        action_map = {
            "A": ["A"],
            "B": ["B"],
            "UP": ["Up"],
            "DOWN": ["Down"],
            "LEFT": ["Left"],
            "RIGHT": ["Right"],
            "START": ["Start"],
            "SELECT": ["Select"],
            "RUN": ["B"],
            "CATCH": ["A"],
            "ATTACK_1": ["A"],
            "ATTACK_2": ["Down", "A"],
            "ATTACK_3": ["Down", "Down", "A"],
            "ATTACK_4": ["Down", "Down", "Down", "A"],
        }
        return action_map.get(decision.action, ["A"])
    
    def record_failure(self):
        """记录失败次数"""
        self._consecutive_failures += 1
        if self._consecutive_failures >= self._max_failures:
            print(f"[AI] Too many failures ({self._consecutive_failures}), disabling")
            self.disable()
    
    def record_success(self):
        """记录成功"""
        self._consecutive_failures = 0


# 全局实例
ai_engine = AIDecisionEngine(enabled=False, use_mock=False)


def get_ai_engine() -> AIDecisionEngine:
    return ai_engine
