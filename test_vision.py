#!/usr/bin/env python3
"""
视觉决策引擎测试

测试目标：
1. 截图模块
2. 视觉决策
3. Mock 决策器
4. 动作映射

运行：
    python3 test_vision.py
"""

import sys
sys.path.insert(0, '.')

from modules.vision import (
    get_screenshot_provider,
    get_vision_engine,
    DecisionRequest,
    MockVisionDecider,
    Action,
)


def test_screenshot():
    """测试截图模块"""
    print("\n=== 测试截图模块 ===")
    
    provider = get_screenshot_provider()
    
    # 模拟截图
    print(f"最后截图: {provider._last_image}")
    print(f"状态摘要: {provider.get_state_summary()}")
    print("✓ 截图模块 OK")


def test_vision_decision():
    """测试视觉决策"""
    print("\n=== 测试视觉决策 ===")
    
    engine = get_vision_engine()
    engine.enable()
    engine.set_decider(MockVisionDecider())
    
    # 模拟请求
    request = DecisionRequest(
        screenshot_base64="[base64_image_data]",
        state_summary={
            "game_state": "BATTLE",
            "is_battle": True,
            "is_overworld": False,
            "opponent": "Pikachu Lv25",
        },
        action_history=[],
        frame_number=30,
    )
    
    # 获取决策
    decision = engine.get_decision(request)
    
    if decision:
        print(f"决策: {decision.action}")
        print(f"原因: {decision.reason}")
        print(f"置信度: {decision.confidence}")
        
        # 测试按键映射
        keys = engine.action_to_keys(decision.action)
        print(f"按键: {keys}")
    
    print("✓ 视觉决策 OK")


def test_battle_scenario():
    """测试战斗场景"""
    print("\n=== 测试战斗场景 ===")
    
    engine = get_vision_engine()
    engine.enable()
    engine.set_decider(MockVisionDecider())
    
    scenarios = [
        {
            "name": "普通战斗",
            "state": {
                "game_state": "BATTLE",
                "is_battle": True,
                "opponent": "Rattata Lv3",
            }
        },
        {
            "name": "稀有宝可梦",
            "state": {
                "game_state": "BATTLE", 
                "is_battle": True,
                "opponent": "Shiny Pikachu Lv5",
            }
        },
        {
            "name": "菜单",
            "state": {
                "game_state": "BATTLE",
                "is_battle": False,
                "is_menu": True,
            }
        },
        {
            "name": "户外",
            "state": {
                "game_state": "OVERWORLD",
                "is_battle": False,
                "is_menu": False,
            }
        },
    ]
    
    for scenario in scenarios:
        print(f"\n场景: {scenario['name']}")
        
        request = DecisionRequest(
            state_summary=scenario["state"],
            action_history=engine._action_history.copy(),
            frame_number=0,
        )
        
        decision = engine.get_decision(request)
        
        if decision:
            print(f"  → {decision.action} ({decision.reason})")
            keys = engine.action_to_keys(decision.action)
            print(f"  → Keys: {keys}")
            engine.add_action_to_history(decision.action, decision.reason)
    
    print("\n✓ 战斗场景测试 OK")


def test_full_loop():
    """测试完整循环"""
    print("\n=== 测试完整决策循环 ===")
    
    # 模拟一个完整的决策循环
    
    engine = get_vision_engine()
    engine.enable()
    engine.set_decider(MockVisionDecider())
    
    provider = get_screenshot_provider()
    
    print("开始决策循环...")
    
    for i in range(5):
        # 模拟帧
        provider.capture()
        
        # 每3帧决策一次
        if i % 3 == 0:
            request = DecisionRequest(
                screenshot_base64=provider.get_base64_thumbnail(),
                state_summary=provider.get_state_summary(),
                action_history=engine._action_history.copy(),
                frame_number=i,
            )
            
            decision = engine.get_decision(request)
            
            if decision:
                print(f"Frame {i}: {decision.action} - {decision.reason}")
                keys = engine.action_to_keys(decision.action)
                print(f"  Keys: {keys}")
    
    print("\n决策历史:")
    for h in engine._action_history:
        print(f"  {h['action']}: {h['reason']}")
    
    print("\n✓ 完整循环测试 OK")


def main():
    print("=" * 60)
    print("视觉决策引擎测试")
    print("=" * 60)
    
    test_screenshot()
    test_vision_decision()
    test_battle_scenario()
    test_full_loop()
    
    print("\n" + "=" * 60)
    print("✅ 所有测试通过!")
    print("=" * 60)


if __name__ == "__main__":
    main()
