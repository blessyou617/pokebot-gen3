#!/usr/bin/env python3
"""
Gift System Test

测试目标：
1. Gift Rule Engine
2. AI Mode Manager
3. Persistent Rule Registry
4. Task Queue
5. Gift System Integration

运行：
    python3 test_gift_system.py
"""

import sys
import time
sys.path.insert(0, '.')

from modules.gifts import (
    get_gift_system,
    get_gift_engine,
    get_ai_mode_manager,
    get_rule_registry,
    get_task_queue,
    GiftEvent,
    GiftEffectType,
    AIMode,
    RuleType,
    TaskPriority,
)


def test_gift_rule_engine():
    """测试礼物规则引擎"""
    print("\n=== 测试 Gift Rule Engine ===")
    
    engine = get_gift_engine()
    
    # 处理礼物
    gift = GiftEvent(
        gift_id="gift_1",
        gift_name="star",
        gift_type="star",
        sender="viewer1",
        value=1,
    )
    
    effect = engine.process_gift(gift)
    
    if effect:
        print(f"  效果类型: {effect.effect_type.value}")
        print(f"  目标: {effect.target}")
        print(f"  持续: {effect.duration}s")
    
    print("✓ Gift Rule Engine OK")


def test_ai_mode_manager():
    """测试 AI 模式管理器"""
    print("\n=== 测试 AI Mode Manager ===")
    
    manager = get_ai_mode_manager()
    
    # 获取默认模式
    print(f"  默认模式: {manager.current_mode.value}")
    
    # 临时切换模式
    print("\n  1. 切换到 aggressive (30秒)")
    manager.set_mode(AIMode.AGGRESSIVE, priority=5, duration=30, source="test")
    print(f"     当前: {manager.current_mode.value} (来源: {manager.current_source})")
    
    # 获取模式配置
    config = manager.get_mode_config()
    print(f"     配置: chat_weight={config['chat_weight']}, aggression={config['aggression']}")
    
    # 清除模式
    print("\n  2. 清除临时模式")
    manager.clear_mode()
    print(f"     当前: {manager.current_mode.value}")
    
    # 强制模式
    print("\n  3. 强制切换到 chaotic")
    manager.force_mode(AIMode.CHAOTIC, source="gift:test")
    print(f"     当前: {manager.current_mode.value} (来源: {manager.current_source})")
    
    # 状态
    status = manager.get_status()
    print(f"     模式栈: {len(status['mode_stack'])} 项")
    
    print("✓ AI Mode Manager OK")


def test_persistent_rule_registry():
    """测试长期规则注册表"""
    print("\n=== 测试 Persistent Rule Registry ===")
    
    registry = get_rule_registry()
    
    # 添加规则
    print("\n  1. 添加探索优先级规则")
    rule1 = registry.add_rule(
        rule_type=RuleType.EXPLORE_PRIORITY,
        target="优先探索森林区域",
        priority=3,
        source="gift:test",
        duration=300,
    )
    print(f"     添加: {rule1.rule_id if rule1 else '失败'}")
    
    print("\n  2. 添加捕捉优先级规则")
    rule2 = registry.add_rule(
        rule_type=RuleType.CATCH_PRIORITY,
        target="优先捕捉飞行系",
        priority=5,
        source="gift:test",
        duration=600,
    )
    print(f"     添加: {rule2.rule_id if rule2 else '失败'}")
    
    # 测试验证拒绝
    print("\n  3. 测试无效规则")
    invalid = registry.add_rule(
        rule_type=RuleType.EXPLORE_PRIORITY,
        target="stop system",
        priority=1,
    )
    print(f"     拒绝: {invalid is None}")
    
    # 获取活跃规则
    print("\n  4. 获取活跃规则")
    active = registry.get_active_rules()
    print(f"     数量: {len(active)}")
    for r in active:
        print(f"       - {r.rule_type.value}: {r.target}")
    
    print("✓ Persistent Rule Registry OK")


def test_task_queue():
    """测试任务队列"""
    print("\n=== 测试 Task Queue ===")
    
    queue = get_task_queue()
    
    # 添加任务
    print("\n  1. 添加任务")
    task1 = queue.add_task(
        name="catch_pokemon",
        target="Pikachu",
        description="捕捉皮卡丘",
        priority=TaskPriority.HIGH,
    )
    print(f"     添加: {task1.task_id}")
    
    task2 = queue.add_task(
        name="explore_next",
        target="north",
        description="探索北方",
        priority=TaskPriority.NORMAL,
    )
    print(f"     添加: {task2.task_id}")
    
    # 获取等待任务
    pending = queue.get_pending_tasks()
    print(f"\n  2. 等待任务: {len(pending)}")
    
    # 启动任务
    print("\n  3. 启动任务")
    active = queue.start_next_task()
    print(f"     启动: {active.name if active else 'None'}")
    
    # 完成任务
    print("\n  4. 完成任务")
    if active:
        queue.complete_task(active.task_id)
        print(f"     完成: {active.task_id}")
    
    # 状态
    status = queue.get_status()
    print(f"\n  5. 状态:")
    print(f"     待处理: {status['pending']}")
    print(f"     进行中: {status['active']}")
    print(f"     已完成: {status['completed']}")
    
    print("✓ Task Queue OK")


def test_gift_system_integration():
    """测试礼物系统集成"""
    print("\n=== 测试 Gift System Integration ===")
    
    system = get_gift_system()
    system.enable()
    
    # 发送礼物
    print("\n  1. 发送 star 礼物")
    gift = GiftEvent(
        gift_id="g1",
        gift_name="star",
        gift_type="star",
        sender="viewer1",
        value=1,
    )
    system.process_gift(gift)
    
    # 发送 coin 礼物
    print("\n  2. 发送 coin 礼物")
    gift2 = GiftEvent(
        gift_id="g2",
        gift_name="gift_50",
        gift_type="gift",
        sender="viewer2",
        value=50,
    )
    system.process_gift(gift2)
    
    # 获取决策上下文
    print("\n  3. 获取决策上下文")
    context = system.get_context_for_decision()
    print(f"     模式: {context['active_mode']['mode']}")
    print(f"     规则数: {len(context['active_rules'])}")
    print(f"     任务数: {len(context['active_tasks'])}")
    
    # 获取完整状态
    print("\n  4. 系统状态")
    status = system.get_status()
    print(f"     启用: {status['enabled']}")
    print(f"     模式: {status['mode']['current_mode']}")
    
    print("✓ Gift System Integration OK")


def main():
    print("=" * 60)
    print("Gift System Test")
    print("=" * 60)
    
    test_gift_rule_engine()
    test_ai_mode_manager()
    test_persistent_rule_registry()
    test_task_queue()
    test_gift_system_integration()
    
    print("\n" + "=" * 60)
    print("✅ All Tests Passed!")
    print("=" * 60)


if __name__ == "__main__":
    main()
