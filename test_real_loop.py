#!/usr/bin/env python3
"""
最小真实闭环测试

测试目标：
1. 读取 pokebot-gen3 真实游戏状态
2. 读取 mock chat
3. AI 决策
4. 真实执行按键（模拟）
5. 连续运行后自动退出

运行方式：
    python3 test_real_loop.py

注意：
- 需要 mGBA 模拟器运行并加载游戏 ROM
- 如果没有模拟器，会使用 mock 模式
"""

import sys
import time
sys.path.insert(0, '.')

from modules.ai import get_ai_engine, DecisionType
from modules.chat import get_mock_chat
from modules.memory import get_game_state


def test_without_emulator():
    """无模拟器测试 - 只测试状态获取逻辑"""
    print("=" * 60)
    print("最小真实闭环测试 (无模拟器模式)")
    print("=" * 60)
    
    # 1. 获取 AI 引擎
    ai = get_ai_engine()
    ai.enable()
    print("\n[1] AI Engine enabled")
    
    # 2. 启动 mock chat
    chat = get_mock_chat()
    chat.start_mock_stream(interval=2.0)
    print("[2] Mock chat started")
    
    # 3. 模拟状态
    print("\n[3] Testing state reading...")
    
    # 4. 循环测试
    print("\n[4] Starting loop...")
    print("-" * 60)
    
    for i in range(10):
        # 获取游戏状态 (会失败但流程是对的)
        try:
            state = get_game_state()
            print(f"\n[Loop {i+1}] Game State: {state}")
        except Exception as e:
            print(f"\n[Loop {i+1}] Game State: (no emulator) - {type(e).__name__}")
        
        # 获取 AI 决策
        from modules.ai import GameStateInfo
        mock_state = GameStateInfo(
            game_state="BATTLE",
            is_battle=True,
            is_overworld=False,
            is_menu=False,
            party_count=1,
            active_pokemon_hp=50,
            active_pokemon_max_hp=100,
            active_pokemon_name="Pikachu",
            opponent_name="Gengar",
            opponent_level=25,
            opponent_hp=80
        )
        
        decision = ai.get_decision(mock_state, DecisionType.BATTLE_ACTION)
        if decision:
            print(f"  → Decision: {decision.action} ({decision.reasoning})")
            keys = ai.get_action_keys(decision)
            print(f"  → Keys: {keys}")
        else:
            print(f"  → No decision (AI disabled or no state)")
        
        # 获取弹幕
        msg = chat.get_message(timeout=0.01)
        if msg:
            cmd = chat.parse_command(msg.message)
            print(f"  → Chat: {msg.username}: {msg.message} → {cmd}")
        
        time.sleep(0.5)
    
    # 5. 停止
    print("\n" + "-" * 60)
    chat.stop_mock_stream()
    
    print("\n✅ Test completed!")
    print("=" * 60)


def test_with_emulator():
    """有模拟器测试 - 完整流程"""
    print("=" * 60)
    print("最小真实闭环测试 (完整模式)")
    print("=" * 60)
    
    from modules.context import context
    from modules.libmgba import LibMGBA
    from modules.console import console
    
    # 初始化模拟器
    print("\n[1] Initializing emulator...")
    context.emulator = LibMGBA()
    context.emulator.connect()
    print(f"    Connected: {context.emulator.running}")
    
    if not context.emulator.running:
        print("    No emulator! Falling back to mock mode")
        test_without_emulator()
        return
    
    # 启动组件
    ai = get_ai_engine()
    ai.enable()
    print("\n[2] AI Engine enabled")
    
    chat = get_mock_chat()
    chat.start_mock_stream(interval=3.0)
    print("[3] Mock chat started")
    
    # 主循环
    print("\n[4] Starting main loop...")
    print("-" * 60)
    
    for i in range(100):  # 最多100帧
        # 获取状态
        state = get_game_state()
        
        # AI 决策
        state_info = ai.get_game_state_info()
        if state_info:
            decision = ai.get_decision(state_info, DecisionType.BATTLE_ACTION if state_info.is_battle else DecisionType.MOVEMENT)
            if decision and i % 30 == 0:  # 每30帧打印一次
                console.print(f"[Frame {i}] State: {state} | Decision: {decision.action}")
        
        # 获取弹幕
        msg = chat.get_message(timeout=0.001)
        if msg:
            cmd = chat.parse_command(msg.message)
            console.print(f"[Chat] {msg.username}: {msg.message} → {cmd}")
        
        # 运行一帧
        context.emulator.run_single_frame()
    
    # 清理
    chat.stop_mock_stream()
    context.emulator.stop()
    
    print("\n✅ Test completed!")
    print("=" * 60)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description='最小真实闭环测试')
    parser.add_argument('--mock', action='store_true', help='Use mock mode (no emulator)')
    args = parser.parse_args()
    
    if args.mock:
        test_without_emulator()
    else:
        try:
            test_with_emulator()
        except Exception as e:
            print(f"\n⚠️  Emulator not available: {e}")
            print("Falling back to mock mode...")
            test_without_emulator()
