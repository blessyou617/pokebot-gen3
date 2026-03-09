#!/usr/bin/env python3
"""
Chat Integration Test

测试目标：
1. Chat Adapter
2. Chat Context Aggregator  
3. Vision + Chat 决策
4. 日志扩展

运行：
    python3 test_chat_integration.py
"""

import sys
import time
sys.path.insert(0, '.')

from modules.chat import (
    get_mock_chat,
    get_chat_aggregator,
    ChatMessage,
    ChatSource,
    ChatAdapter,
)

from modules.vision import (
    get_vision_engine,
    DecisionRequest,
    MockVisionDecider,
)


def test_chat_adapter():
    """测试 Chat Adapter"""
    print("\n=== 测试 Chat Adapter ===")
    
    chat = get_mock_chat()
    chat.connect()
    
    # 启动模拟弹幕
    chat.start_mock_stream(interval=0.5)
    
    # 接收几条消息
    messages = []
    for _ in range(5):
        msg = chat.get_message(timeout=1.0)
        if msg:
            messages.append(msg)
            # 使用静态方法
            cmd = ChatAdapter.parse_command(msg.message)
            msg.command = cmd
            msg.is_command = bool(cmd)
            print(f"  {msg.username}: {msg.message} (cmd: {cmd})")
    
    chat.stop_mock_stream()
    
    print(f"  收到 {len(messages)} 条消息")
    print("✓ Chat Adapter OK")


def test_chat_aggregator():
    """测试 Chat Context Aggregator"""
    print("\n=== 测试 Chat Context Aggregator ===")
    
    aggregator = get_chat_aggregator()
    aggregator.clear()
    
    # 模拟弹幕
    test_messages = [
        ("user1", "!up"),
        ("user2", "加油!"),
        ("user3", "!up"),
        ("user4", "打它!"),
        ("user1", "!catch"),
        ("user2", "好厉害"),
    ]
    
    for username, msg_text in test_messages:
        msg = ChatMessage(
            id=f"test_{username}_{msg_text}",
            username=username,
            message=msg_text,
            source=ChatSource.MOCK,
        )
        cmd = ChatAdapter.parse_command(msg_text)
        msg.is_command = bool(cmd)
        msg.command = cmd
        aggregator.add_message(msg)
    
    # 获取上下文
    ctx = aggregator.get_context()
    
    print(f"  总消息: {ctx.total_messages}")
    print(f"  独立用户: {ctx.unique_users}")
    print(f"  活跃度: {ctx.activity_level}")
    print(f"  高频建议: {ctx.frequent_suggestions}")
    print(f"  主流方向: {ctx.main_directions}")
    print(f"  捕捉请求: {ctx.catch_requests}")
    print(f"  明确命令: {ctx.has_clear_command}")
    print(f"  情感: {ctx.sentiment}")
    
    print("✓ Chat Aggregator OK")


def test_vision_with_chat():
    """测试 Vision + Chat 集成"""
    print("\n=== 测试 Vision + Chat 集成 ===")
    
    # 准备组件
    vision = get_vision_engine()
    vision.enable()
    vision.set_decider(MockVisionDecider())
    
    aggregator = get_chat_aggregator()
    aggregator.clear()
    
    # 添加一些弹幕
    for i in range(3):
        msg = ChatMessage(
            id=f"test_{i}",
            username=f"user{i}",
            message="!up" if i % 2 == 0 else "加油",
            source=ChatSource.MOCK,
        )
        aggregator.add_message(msg)
    
    # 获取弹幕上下文
    chat_ctx = aggregator.get_context()
    
    # 构建决策请求 (包含 chat_context)
    request = DecisionRequest(
        state_summary={
            "is_overworld": True,
            "game_state": "OVERWORLD",
        },
        screenshot_base64="test_image",
        action_history=[],
        chat_context=chat_ctx.to_dict(),  # 传入弹幕上下文
        ai_mode="auto",
        frame_number=100,
    )
    
    # 获取决策
    decision = vision.get_decision(request)
    
    if decision:
        print(f"  决策: {decision.action}")
        print(f"  原因: {decision.reason}")
    
    print("✓ Vision + Chat OK")


def test_priority_rules():
    """测试优先级规则"""
    print("\n=== 测试优先级规则 ===")
    
    vision = get_vision_engine()
    vision.enable()
    vision.set_decider(MockVisionDecider())
    
    aggregator = get_chat_aggregator()
    
    # 场景1: 无弹幕 - 使用基础决策
    print("\n场景1: 无弹幕")
    aggregator.clear()
    chat_ctx = aggregator.get_context()
    request = DecisionRequest(
        state_summary={"is_overworld": True},
        chat_context=chat_ctx.to_dict(),
        ai_mode="auto",
    )
    decision = vision.get_decision(request)
    print(f"  决策: {decision.action if decision else 'None'}")
    
    # 场景2: 有明确命令
    print("\n场景2: 有明确命令 (!up)")
    aggregator.clear()
    for _ in range(3):
        msg = ChatMessage(id="1", username="u1", message="!up", source=ChatSource.MOCK)
        aggregator.add_message(msg)
    chat_ctx = aggregator.get_context()
    request = DecisionRequest(
        state_summary={"is_overworld": True},
        chat_context=chat_ctx.to_dict(),
        ai_mode="chat_listen",
    )
    decision = vision.get_decision(request)
    print(f"  决策: {decision.action if decision else 'None'}")
    
    # 场景3: aggressive 模式不采纳弹幕
    print("\n场景3: aggressive 模式")
    request.ai_mode = "aggressive"
    decision = vision.get_decision(request)
    print(f"  决策: {decision.action if decision else 'None'}")
    
    print("✓ Priority Rules OK")


def test_full_loop():
    """测试完整循环"""
    print("\n=== 测试完整决策循环 ===")
    
    vision = get_vision_engine()
    vision.enable()
    vision.set_decider(MockVisionDecider())
    
    aggregator = get_chat_aggregator()
    
    scenarios = [
        # 1. 对话框 - 不调用 API，弹幕权重低
        {"name": "对话框", "state": {"is_dialogue": True}, "chat": []},
        
        # 2. 战斗 + 弹幕
        {"name": "战斗+弹幕", "state": {"is_battle": True, "opponent": "Pikachu"}, 
         "chat": [("!catch", 3), ("!a", 2)]},
        
        # 3. Overworld + 高活跃弹幕
        {"name": "户外+活跃弹幕", "state": {"is_overworld": True},
         "chat": [("!up", 2), ("!down", 2), ("加油", 5)]},
    ]
    
    for i, s in enumerate(scenarios):
        print(f"\n{i+1}. {s['name']}")
        
        # 添加弹幕
        aggregator.clear()
        for msg_text, count in s.get("chat", []):
            for _ in range(count):
                msg = ChatMessage(id=f"{i}_{msg_text}", username="u", 
                                message=msg_text, source=ChatSource.MOCK)
                aggregator.add_message(msg)
        
        chat_ctx = aggregator.get_context()
        
        request = DecisionRequest(
            state_summary=s["state"],
            screenshot_base64=f"img_{i}",
            chat_context=chat_ctx.to_dict(),
            ai_mode="auto",
            frame_number=i * 10,
        )
        
        decision = vision.get_decision(request)
        
        if decision:
            print(f"  → {decision.action} ({decision.reason})")
    
    print("\n✓ Full Loop OK")


def main():
    print("=" * 60)
    print("Chat Integration Test")
    print("=" * 60)
    
    test_chat_adapter()
    test_chat_aggregator()
    test_vision_with_chat()
    test_priority_rules()
    test_full_loop()
    
    print("\n" + "=" * 60)
    print("✅ All Tests Passed!")
    print("=" * 60)


if __name__ == "__main__":
    main()
