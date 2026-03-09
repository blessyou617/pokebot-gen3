#!/usr/bin/env python3
"""
AI Trainer Live - 最小互动循环演示

这个脚本演示了：
1. 读取游戏状态
2. 读取模拟弹幕
3. AI 决策
4. 执行动作

运行方式:
    python3 demo_loop.py
"""

import sys
import time
sys.path.insert(0, '.')

from modules.ai import get_ai_engine, GameStateInfo, DecisionType
from modules.chat import get_mock_chat
from modules.interaction import get_interaction_manager


def demo_loop():
    """演示主循环"""
    
    print("=" * 50)
    print("AI Trainer Live - 最小互动循环演示")
    print("=" * 50)
    
    # 初始化
    ai_engine = get_ai_engine()
    chat = get_mock_chat()
    manager = get_interaction_manager()
    
    # 配置 - 启用所有功能
    manager.configure(
        enabled=True,
        ai_enabled=True,
        chat_enabled=True,
        use_mock_chat=True
    )
    
    # 启动模拟弹幕
    print("\n启动模拟弹幕...")
    chat.start_mock_stream(interval=3.0)
    
    # 模拟游戏状态
    states = [
        GameStateInfo(
            game_state='OVERWORLD',
            location='Route 1',
            in_battle=False
        ),
        GameStateInfo(
            game_state='BATTLE', 
            location='Battle',
            in_battle=True,
            opponent_pokemon={'name': 'Pikachu', 'level': 5}
        ),
    ]
    
    print("\n开始循环...")
    print("-" * 50)
    
    for i in range(10):
        # 1. 模拟读取游戏状态 (实际应该从内存读取)
        state = states[i % 2]
        
        print(f"\n[循环 {i+1}]")
        print(f"  游戏状态: {state.game_state}")
        print(f"  位置: {state.location}")
        print(f"  战斗中: {state.in_battle}")
        
        # 2. 处理弹幕
        msg = chat.get_message(timeout=0.01)
        if msg:
            cmd = chat.parse_command(msg.message)
            print(f"  弹幕: {msg.username}: {msg.message} -> {cmd}")
        
        # 3. AI 决策
        if state.in_battle:
            decision_type = DecisionType.BATTLE_ACTION
        else:
            decision_type = DecisionType.MOVEMENT
            
        decision = ai_engine.get_decision(state, decision_type)
        
        if decision:
            print(f"  AI决策: {decision.action}")
            print(f"  原因: {decision.reasoning}")
            keys = ai_engine.get_action_string(decision)
            print(f"  按键: {keys}")
            print(f"  [执行按键: {', '.join(keys)}]")
        else:
            print("  无决策 (AI未启用)")
        
        time.sleep(1)
    
    # 停止
    print("\n" + "-" * 50)
    print("停止模拟弹幕...")
    chat.stop_mock_stream()
    
    print("\n演示完成!")
    print("=" * 50)


if __name__ == "__main__":
    demo_loop()
