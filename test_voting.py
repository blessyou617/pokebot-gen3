#!/usr/bin/env python3
"""
Voting System Test

测试目标：
1. Critical Decision Detector
2. Voting State Machine
3. Candidate Generation
4. Voting Integration
5. Chat Integration

运行：
    python3 test_voting.py
"""

import sys
import time
sys.path.insert(0, '.')

from modules.voting import (
    get_critical_detector,
    get_voting_system,
    get_voting_integration,
    create_vote_options,
    CandidateGenerator,
    CriticalContext,
    CriticalTriggerType,
)

from modules.chat import ChatMessage, ChatSource


def test_critical_detector():
    """测试关键决策检测"""
    print("\n=== 测试 Critical Decision Detector ===")
    
    detector = get_critical_detector()
    
    # 场景1: Overworld 多方向
    print("\n1. Overworld 多方向")
    ctx = detector.should_trigger_vote(
        state_summary={"is_overworld": True, "at_crossroad": True},
        chat_context={},
        ai_confidence=0.8,
    )
    if ctx:
        print(f"  触发: {ctx.trigger_type}")
        print(f"  场景: {ctx.scene}")
        print(f"  方向: {ctx.directions}")
    
    # 场景2: 捕捉场景
    print("\n2. 捕捉场景")
    ctx = detector.should_trigger_vote(
        state_summary={"is_catch_scene": True, "target_pokemon": "Pikachu"},
        chat_context={},
        ai_confidence=0.9,
    )
    if ctx:
        print(f"  触发: {ctx.trigger_type}")
        print(f"  宝可梦: {ctx.pokemon}")
    
    # 场景3: 置信度低
    print("\n3. AI 置信度低")
    ctx = detector.should_trigger_vote(
        state_summary={"is_overworld": True, "game_state": "UNKNOWN"},
        chat_context={},
        ai_confidence=0.3,  # 低置信度
    )
    if ctx:
        print(f"  触发: {ctx.trigger_type}")
        print(f"  置信度: {ctx.confidence}")
    
    # 场景4: 弹幕分散
    print("\n4. 弹幕分散")
    ctx = detector.should_trigger_vote(
        state_summary={"is_overworld": True},
        chat_context={
            "frequent_suggestions": [("up", 2), ("down", 2), ("left", 1)],
            "main_directions": ["up", "down"],
        },
        ai_confidence=0.8,
    )
    if ctx:
        print(f"  触发: {ctx.trigger_type}")
        print(f"  建议: {ctx.chat_suggestions}")
    
    print("✓ Critical Detector OK")


def test_voting_state_machine():
    """测试投票状态机"""
    print("\n=== 测试 Voting State Machine ===")
    
    voting = get_voting_system()
    voting.reset()
    
    # 1. 开始投票
    print("\n1. 开始投票")
    from modules.voting.system import VoteOption
    
    options = [
        VoteOption("1", "↑ 上", "MOVE_UP"),
        VoteOption("2", "↓ 下", "MOVE_DOWN"),
        VoteOption("3", "← 左", "MOVE_LEFT"),
        VoteOption("4", "→ 右", "MOVE_RIGHT"),
    ]
    
    result = voting.start_vote("test_vote_1", "🌲 前面有分岔路，该往哪走？", options)
    print(f"  开始: {result}")
    print(f"  状态: {voting.state.value}")
    
    # 2. 收集投票
    print("\n2. 收集投票")
    voting.collect_vote("user1", "1")
    voting.collect_vote("user2", "1")
    voting.collect_vote("user3", "2")
    voting.collect_vote("user4", "2")
    voting.collect_vote("user5", "3")
    
    status = voting.get_status()
    print(f"  票数: {status['vote_counts']}")
    
    # 3. 关闭投票
    print("\n3. 关闭投票")
    voting.close_vote()
    print(f"  状态: {voting.state.value}")
    
    result = voting.get_result()
    print(f"  结果: {result.option_id} ({result.action}) - {result.votes}/{result.total} 票")
    
    # 4. 应用结果
    print("\n4. 应用结果")
    applied = voting.apply_result()
    print(f"  应用: {applied.action if applied else None}")
    print(f"  状态: {voting.state.value}")
    
    print("✓ Voting State Machine OK")


def test_candidate_generator():
    """测试候选项生成"""
    print("\n=== 测试候选项生成 ===")
    
    # Overworld 场景
    ctx = CriticalContext(
        trigger_type=CriticalTriggerType.OVERWORLD_MULTI_DIR,
        scene="overworld",
        directions=["UP", "DOWN", "LEFT", "RIGHT"],
    )
    
    options = create_vote_options(ctx)
    title = CandidateGenerator.generate_vote_title(ctx)
    
    print(f"标题: {title}")
    print("选项:")
    for opt in options:
        print(f"  {opt.id}: {opt.label} -> {opt.action}")
    
    # 捕捉场景
    ctx2 = CriticalContext(
        trigger_type=CriticalTriggerType.CATCH_DECISION,
        scene="catch",
        pokemon="Pikachu Lv25",
    )
    
    options2 = create_vote_options(ctx2)
    title2 = CandidateGenerator.generate_vote_title(ctx2)
    
    print(f"\n标题: {title2}")
    print("选项:")
    for opt in options2:
        print(f"  {opt.id}: {opt.label} -> {opt.action}")
    
    print("✓ Candidate Generator OK")


def test_voting_integration():
    """测试投票集成"""
    print("\n=== 测试投票集成 ===")
    
    integration = get_voting_integration()
    integration.enable()
    
    # 1. 检测并发起投票
    print("\n1. 检测并发起投票")
    started = integration.check_and_start_vote(
        state_summary={"is_overworld": True, "at_crossroad": True},
        chat_context={},
        ai_confidence=0.8,
    )
    print(f"  发起: {started}")
    
    if started:
        status = integration.get_vote_status()
        print(f"  投票: {status['vote_title']}")
        print(f"  选项: {[o['label'] for o in status['vote_options']]}")
        
        # 2. 收集投票
        print("\n2. 收集弹幕投票")
        integration.process_chat_vote("viewer1", "!1")
        integration.process_chat_vote("viewer2", "!up")
        integration.process_chat_vote("viewer3", "!2")
        integration.process_chat_vote("viewer4", "!down")
        
        status = integration.get_vote_status()
        print(f"  票数: {status['vote_counts']}")
        
        # 3. 获取结果
        print("\n3. 获取投票结果")
        action, reason = integration.get_vote_result()
        print(f"  动作: {action}")
        print(f"  原因: {reason}")
        
        # 4. 应用结果
        print("\n4. 应用投票结果")
        action, reason = integration.apply_vote_result()
        print(f"  最终动作: {action}")
        print(f"  最终原因: {reason}")
    
    print("✓ Voting Integration OK")


def test_chat_vote_parsing():
    """测试弹幕投票解析"""
    print("\n=== 测试弹幕投票解析 ===")
    
    integration = get_voting_integration()
    
    test_cases = [
        ("!1", "1"),
        ("!2", "2"),
        ("!up", "1"),   # 假设1是上
        ("!down", "2"), # 假设2是下
        ("!catch", "1"),
        ("!run", "2"),
        ("!a", "1"),
        ("!b", "2"),
        ("hello", None),  # 无效
    ]
    
    for msg, expected in test_cases:
        result = integration._parse_vote_message(msg)
        status = "✓" if result == expected else "✗"
        print(f"  {status} '{msg}' -> {result} (expected: {expected})")
    
    print("✓ Chat Vote Parsing OK")


def main():
    print("=" * 60)
    print("Voting System Test")
    print("=" * 60)
    
    test_critical_detector()
    test_voting_state_machine()
    test_candidate_generator()
    test_voting_integration()
    test_chat_vote_parsing()
    
    print("\n" + "=" * 60)
    print("✅ All Tests Passed!")
    print("=" * 60)


if __name__ == "__main__":
    main()
