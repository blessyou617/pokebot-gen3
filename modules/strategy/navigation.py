"""
Navigation & Battle Strategy
导航与战斗策略

基于现有状态进行简单但稳定的导航和战斗决策
"""

from typing import Optional


class NavigationStrategy:
    """
    导航策略
    
    简单导航：
    - 对话框推进
    - 菜单退出
    - 建筑/道路切换
    - 简单探索
    """
    
    @staticmethod
    def decide(state: dict, last_action: str = "") -> Optional[dict]:
        """
        决定导航动作
        
        Args:
            state: 游戏状态
            last_action: 上一个动作
            
        Returns:
            {"action": "...", "reason": "...", "confidence": float}
        """
        scene = state.get("scene", "")
        
        # 1. 对话框 - 始终按 A
        if state.get("is_dialogue") or scene == "DIALOGUE":
            return {
                "action": "PRESS_A",
                "reason": "对话框推进",
                "confidence": 0.95,
            }
        
        # 2. 菜单 - 尝试退出
        if state.get("is_menu") or scene in ("MENU", "PARTY_MENU", "ITEM_MENU"):
            return {
                "action": "PRESS_B",
                "reason": "退出菜单",
                "confidence": 0.8,
            }
        
        # 3. 战斗 - 交给战斗策略
        if state.get("is_battle"):
            return None  # 让战斗策略处理
        
        # 4. Overworld - 简单移动
        if state.get("is_overworld") or scene == "OVERWORLD":
            return NavigationStrategy._overworld_decide(state, last_action)
        
        # 5. 未知状态 - 等待
        return {
            "action": "WAIT",
            "reason": f"未知场景: {scene}",
            "confidence": 0.3,
        }
    
    @staticmethod
    def _overworld_decide(state: dict, last_action: str) -> dict:
        """Overworld 决策"""
        # 简单策略：避免连续相同动作
        import random
        
        # 检测是否卡住
        stuck = last_action and last_action == last_action
        
        directions = ["MOVE_UP", "MOVE_DOWN", "MOVE_LEFT", "MOVE_RIGHT"]
        
        if stuck or not last_action:
            # 随机选择方向
            action = random.choice(directions)
        else:
            # 排除上一个动作
            choices = [d for d in directions if d != last_action]
            action = random.choice(choices)
        
        return {
            "action": action,
            "reason": "Overworld 探索",
            "confidence": 0.5,
        }


class BattleStrategy:
    """
    战斗策略
    
    支持：
    - 默认攻击
    - 低血量保守
    - 捕捉/逃跑判断
    - 异常恢复
    """
    
    # 保守血量阈值
    LOW_HP_THRESHOLD = 0.25
    
    @staticmethod
    def decide(state: dict, chat_context: dict = None) -> Optional[dict]:
        """
        决定战斗动作
        
        Args:
            state: 游戏状态
            chat_context: 弹幕上下文
            
        Returns:
            {"action": "...", "reason": "...", "confidence": float}
        """
        if not state.get("is_battle"):
            return None
        
        # 获取 HP 信息
        active_hp = state.get("active_pokemon_hp", 100)
        max_hp = state.get("active_pokemon_max_hp", 100)
        
        opponent = state.get("opponent_name", "")
        opponent_level = state.get("opponent_level", 0)
        
        # 1. 检查弹幕命令 (高优先级)
        if chat_context and chat_context.get("has_clear_command"):
            suggestions = chat_context.get("frequent_suggestions", [])
            if suggestions:
                cmd = suggestions[0][0]
                
                if cmd == "catch":
                    return {
                        "action": "PRESS_A",
                        "reason": f"弹幕建议捕捉 {opponent}",
                        "confidence": 0.8,
                    }
                elif cmd == "run":
                    return {
                        "action": "PRESS_B",
                        "reason": "弹幕建议逃跑",
                        "confidence": 0.8,
                    }
        
        # 2. 低血量 - 逃跑或使用道具
        if max_hp > 0:
            hp_ratio = active_hp / max_hp
            if hp_ratio < BattleStrategy.LOW_HP_THRESHOLD:
                return {
                    "action": "PRESS_B",
                    "reason": f"HP 低 ({int(hp_ratio*100)}%)，选择逃跑",
                    "confidence": 0.85,
                }
        
        # 3. 稀有宝可梦 - 优先捕捉
        if opponent:
            opponent_lower = opponent.lower()
            if any(k in opponent_lower for k in ["shiny", "legendary", "传说", "闪光"]):
                return {
                    "action": "PRESS_A",
                    "reason": f"稀有宝可梦: {opponent} Lv{opponent_level}",
                    "confidence": 0.9,
                }
        
        # 4. 默认攻击
        return {
            "action": "PRESS_A",
            "reason": f"战斗 {opponent} Lv{opponent_level}",
            "confidence": 0.7,
        }
    
    @staticmethod
    def is_abnormal_state(state: dict) -> bool:
        """检测异常状态"""
        # 检测是否卡在异常状态
        scene = state.get("scene", "")
        
        # 长时间同一状态
        abnormal_scenes = ["BATTLE_MENU", "MESSAGE", "TRADE", "POKEMON"]
        
        return scene in abnormal_scenes


# ============ 决策入口 ============

def get_navigation_decision(state: dict, last_action: str = "") -> Optional[dict]:
    """获取导航决策"""
    return NavigationStrategy.decide(state, last_action)


def get_battle_decision(state: dict, chat_context: dict = None) -> Optional[dict]:
    """获取战斗决策"""
    return BattleStrategy.decide(state, chat_context)


def get_combined_decision(
    state: dict,
    chat_context: dict = None,
    last_action: str = "",
    vision_decision: dict = None,
) -> dict:
    """
    综合决策
    
    优先级：
    1. 战斗
    2. 导航 (对话框/菜单)
    3. Vision AI
    4. 默认等待
    """
    # 1. 战斗
    if state.get("is_battle"):
        decision = get_battle_decision(state, chat_context)
        if decision:
            return decision
    
    # 2. 导航
    decision = get_navigation_decision(state, last_action)
    if decision:
        return decision
    
    # 3. Vision AI
    if vision_decision:
        return vision_decision
    
    # 4. 默认等待
    return {
        "action": "WAIT",
        "reason": "等待",
        "confidence": 0.3,
    }
