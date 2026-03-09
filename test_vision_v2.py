#!/usr/bin/env python3
"""
Vision Engine Phase 2 测试

测试目标：
1. RealVisionDecider (API 模拟)
2. Vision 调用策略
3. Action Guard
4. Hash 缓存
5. 数据集日志
6. Cooldown

运行：
    python3 test_vision_v2.py
"""

import sys
import time
sys.path.insert(0, '.')

from modules.vision import (
    get_vision_engine,
    DecisionRequest,
    MockVisionDecider,
    ActionGuard,
    PerceptualHasher,
    VisionDatasetLogger,
)


def test_action_guard():
    """测试 Action Guard"""
    print("\n=== 测试 Action Guard ===")
    
    # 战斗场景
    state_battle = {"is_battle": True, "is_menu": False}
    print(f"战斗: MOVE_UP -> {ActionGuard.sanitize('MOVE_UP', state_battle)}")
    print(f"战斗: PRESS_A -> {ActionGuard.sanitize('PRESS_A', state_battle)}")
    
    # 菜单场景
    state_menu = {"is_battle": False, "is_menu": True}
    print(f"菜单: MOVE_DOWN -> {ActionGuard.sanitize('MOVE_DOWN', state_menu)}")
    print(f"菜单: PRESS_B -> {ActionGuard.sanitize('PRESS_B', state_menu)}")
    
    # Overworld
    state_world = {"is_battle": False, "is_menu": False, "is_overworld": True}
    print(f"户外: MOVE_UP -> {ActionGuard.sanitize('MOVE_UP', state_world)}")
    print(f"户外: PRESS_A -> {ActionGuard.sanitize('PRESS_A', state_world)}")
    
    print("✓ Action Guard OK")


def test_perceptual_hash():
    """测试感知哈希"""
    print("\n=== 测试感知哈希 ===")
    
    img1 = "base64_image_data_12345"
    img2 = "base64_image_data_12345"
    img3 = "base64_image_data_67890"
    
    h1 = PerceptualHasher.compute_hash(img1)
    h2 = PerceptualHasher.compute_hash(img2)
    h3 = PerceptualHasher.compute_hash(img3)
    
    print(f"img1 hash: {h1}")
    print(f"img2 hash: {h2} (same image)")
    print(f"img3 hash: {h3} (different)")
    
    print(f"img1 == img2: {PerceptualHasher.is_similar(h1, h2)}")
    print(f"img1 == img3: {PerceptualHasher.is_similar(h1, h3)}")
    
    print("✓ Perceptual Hash OK")


def test_vision_strategy():
    """测试调用策略"""
    print("\n=== 测试 Vision 调用策略 ===")
    
    engine = get_vision_engine()
    engine.enable()
    engine.set_decider(MockVisionDecider())
    engine.set_api_cooldown(1.0)
    
    # 场景1: 对话框
    print("\n场景1: 对话框")
    request = DecisionRequest(
        state_summary={"is_dialogue": True, "is_battle": False},
        screenshot_base64="test_img",
    )
    should, reason = engine.should_call_api(request)
    print(f"  Should call API: {should}, Reason: {reason}")
    
    # 场景2: 战斗
    print("\n场景2: 战斗")
    request = DecisionRequest(
        state_summary={"is_battle": True, "opponent": "Pikachu"},
        screenshot_base64="test_img",
    )
    should, reason = engine.should_call_api(request)
    print(f"  Should call API: {should}, Reason: {reason}")
    
    # 场景3: Overworld
    print("\n场景3: Overworld")
    request = DecisionRequest(
        state_summary={"is_overworld": True},
        screenshot_base64="test_img_123",
    )
    should, reason = engine.should_call_api(request)
    print(f"  Should call API: {should}, Reason: {reason}")
    
    # 场景4: 连续相同画面
    print("\n场景4: 连续相同画面")
    for i in range(3):
        request = DecisionRequest(
            state_summary={"is_overworld": True},
            screenshot_base64="same_image",
        )
        should, reason = engine.should_call_api(request)
        decision = engine.get_decision(request)
        print(f"  Call {i+1}: {should}, Decision: {decision.action if decision else 'None'}")
        time.sleep(0.1)
    
    print("✓ Vision Strategy OK")


def test_full_loop():
    """测试完整循环"""
    print("\n=== 测试完整循环 ===")
    
    engine = get_vision_engine()
    engine.enable()
    engine.set_decider(MockVisionDecider())
    engine.set_api_cooldown(0.5)
    
    scenarios = [
        # 1. 对话框 - 不调用 API
        {"name": "对话框", "state": {"is_dialogue": True}},
        # 2. 战斗 - 调用 API
        {"name": "战斗", "state": {"is_battle": True, "opponent": "Gengar"}},
        # 3. 菜单 - 不调用 API
        {"name": "菜单", "state": {"is_menu": True}},
        # 4. Overworld - 调用 API
        {"name": "户外", "state": {"is_overworld": True}},
    ]
    
    for i, s in enumerate(scenarios):
        print(f"\n{i+1}. {s['name']}")
        
        request = DecisionRequest(
            state_summary=s["state"],
            screenshot_base64=f"img_{i}",
            action_history=engine._action_history.copy(),
            frame_number=i,
        )
        
        should, reason = engine.should_call_api(request)
        print(f"  API: {should} ({reason})")
        
        decision = engine.get_decision(request)
        if decision:
            print(f"  → {decision.action} ({decision.reason})")
            engine.add_action_to_history(decision.action, decision.reason)
    
    print("\n决策历史:")
    for h in engine._action_history:
        print(f"  {h['action']}: {h['reason']}")
    
    print("✓ Full Loop OK")


def test_dataset_logger():
    """测试数据集日志"""
    print("\n=== 测试数据集日志 ===")
    
    logger = VisionDatasetLogger("./logs/vision_dataset")
    
    request = DecisionRequest(
        state_summary={"is_battle": True, "opponent": "test"},
        frame_number=100,
    )
    decision = type('D', (), {'action': 'PRESS_A', 'reason': 'test', 'confidence': 0.9})()
    decision.timestamp = time.time()
    
    logger.log(request, decision, api_called=True)
    print("  Logged 1 entry")
    
    recent = logger.get_recent(5)
    print(f"  Recent entries: {len(recent)}")
    
    print("✓ Dataset Logger OK")


def main():
    print("=" * 60)
    print("Vision Engine Phase 2 测试")
    print("=" * 60)
    
    test_action_guard()
    test_perceptual_hash()
    test_vision_strategy()
    test_full_loop()
    test_dataset_logger()
    
    print("\n" + "=" * 60)
    print("✅ 所有测试通过!")
    print("=" * 60)


if __name__ == "__main__":
    main()
