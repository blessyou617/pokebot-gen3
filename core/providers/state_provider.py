"""
Real State Provider
真实状态提供者

包装现有状态读取能力：
- modules.memory.get_game_state
- modules.ai.engine.GameStateInfo
"""

from typing import Optional
from core.interfaces import StateProvider


class RealStateProvider(StateProvider):
    """
    真实状态提供者
    
    使用现有模块读取游戏状态：
    - modules.memory.get_game_state
    - modules.ai.engine.GameStateInfo
    """
    
    def __init__(self):
        self._ready = False
        self._last_state = {}
    
    def is_ready(self) -> bool:
        """检查是否就绪"""
        try:
            from modules.context import context
            return context.emulator is not None
        except:
            return False
    
    def get_state(self) -> dict:
        """
        获取标准化的游戏状态
        
        Returns:
            {
                scene: str,           # 场景名
                is_battle: bool,      # 是否在战斗
                is_overworld: bool,   # 是否在户外
                is_menu: bool,        # 是否在菜单
                is_dialogue: bool,    # 是否在对对话框
                party_count: int,      # 队伍数量
                active_pokemon_hp: int,
                active_pokemon_max_hp: int,
                active_pokemon_name: str,
                opponent_name: str,
                opponent_level: int,
                opponent_hp: int,
                map_name: str,
                in_battle_menu: bool,
            }
        """
        try:
            from modules.context import context
            from modules.memory import get_game_state, GameState
            from modules.ai.engine import get_ai_engine
            
            if context.emulator is None:
                return self._get_fallback_state()
            
            # 获取 GameState
            game_state = get_game_state()
            
            # 获取 AI 引擎的状态信息
            ai_engine = get_ai_engine()
            state_info = ai_engine.get_game_state_info()
            
            if state_info is None:
                return self._game_state_to_dict(game_state)
            
            # 转换为标准格式
            state = {
                # 基础场景
                "scene": state_info.game_state,
                "game_state": state_info.game_state,
                
                # 场景标志
                "is_battle": state_info.is_battle,
                "is_overworld": state_info.is_overworld,
                "is_menu": state_info.is_menu,
                "is_dialogue": game_state == GameState.DIALOGUE,
                "in_battle_menu": False,  # 需要从 battle_state 获取
                
                # 队伍信息
                "party_count": state_info.party_count,
                "active_pokemon_hp": state_info.active_pokemon_hp,
                "active_pokemon_max_hp": state_info.active_pokemon_max_hp,
                "active_pokemon_name": state_info.active_pokemon_name or "",
                
                # 对手信息
                "opponent_name": state_info.opponent_name or "",
                "opponent_level": state_info.opponent_level or 0,
                "opponent_hp": state_info.opponent_hp or 0,
                
                # 位置
                "map_name": state_info.map_name or "",
                
                # 战斗类型
                "battle_type": state_info.battle_type or "",
            }
            
            self._last_state = state
            return state
            
        except Exception as e:
            print(f"[StateProvider] Error: {e}")
            return self._get_fallback_state()
    
    def _game_state_to_dict(self, game_state) -> dict:
        """将 GameState 转换为字典"""
        from modules.memory import GameState
        
        state = {
            "scene": game_state.value if hasattr(game_state, 'value') else str(game_state),
            "game_state": game_state.value if hasattr(game_state, 'value') else str(game_state),
            "is_battle": game_state in (GameState.BATTLE, GameState.BATTLE_MENU, GameState.TRAINER_BATTLE),
            "is_overworld": game_state == GameState.OVERWORLD,
            "is_menu": game_state in (GameState.MENU, GameState.PARTY_MENU, GameState.ITEM_MENU),
            "is_dialogue": game_state == GameState.DIALOGUE,
            "in_battle_menu": game_state == GameState.BATTLE_MENU,
            "party_count": 0,
            "active_pokemon_hp": 0,
            "active_pokemon_max_hp": 0,
            "active_pokemon_name": "",
            "opponent_name": "",
            "opponent_level": 0,
            "opponent_hp": 0,
            "map_name": "",
            "battle_type": "",
        }
        
        self._last_state = state
        return state
    
    def _get_fallback_state(self) -> dict:
        """获取备用状态"""
        if self._last_state:
            return self._last_state
        
        return {
            "scene": "unknown",
            "game_state": "unknown",
            "is_battle": False,
            "is_overworld": False,
            "is_menu": False,
            "is_dialogue": False,
            "in_battle_menu": False,
            "party_count": 0,
            "active_pokemon_hp": 0,
            "active_pokemon_max_hp": 0,
            "active_pokemon_name": "",
            "opponent_name": "",
            "opponent_level": 0,
            "opponent_hp": 0,
            "map_name": "",
            "battle_type": "",
        }


# 全局实例
_state_provider = RealStateProvider()


def get_state_provider() -> RealStateProvider:
    return _state_provider
