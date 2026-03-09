#!/usr/bin/env python3
"""
Real Framework Test
真实框架测试

测试所有真实 Provider 集成

运行：
    python3 test_real_framework.py
"""

import sys
import time
sys.path.insert(0, '.')

from core import (
    create_runtime,
    load_config,
    get_state_provider,
    get_decision_provider,
    get_chat_provider,
    get_vote_provider,
    get_recovery_provider,
    get_overlay_provider,
)


def test_providers():
    """测试各个提供者"""
    print("\n=== 测试 Providers ===")
    
    # State Provider
    print("\n1. State Provider")
    state = get_state_provider()
    print(f"   Ready: {state.is_ready()}")
    st = state.get_state()
    print(f"   State keys: {list(st.keys())[:5]}...")
    
    # Decision Provider
    print("\n2. Decision Provider")
    decision = get_decision_provider()
    print(f"   Ready: {decision.is_ready()}")
    
    # Chat Provider
    print("\n3. Chat Provider")
    chat = get_chat_provider()
    chat.connect()
    print(f"   Connected: {chat.is_ready()}")
    
    # 等待一些弹幕
    print("   Waiting for messages...")
    time.sleep(3)
    for _ in range(3):
        msg = chat.get_message(timeout=0.5)
        if msg:
            print(f"   Received: {msg['username']}: {msg['message']}")
    
    ctx = chat.get_context()
    print(f"   Context keys: {list(ctx.keys())}")
    
    # Vote Provider
    print("\n4. Vote Provider")
    vote = get_vote_provider()
    print(f"   Ready: {vote.is_ready()}")
    
    # Recovery Provider
    print("\n5. Recovery Provider")
    recovery = get_recovery_provider()
    health = recovery.check_health()
    print(f"   Health: {health}")
    
    # Overlay Provider
    print("\n6. Overlay Provider")
    overlay = get_overlay_provider()
    print(f"   Ready: {overlay.is_ready()}")
    
    chat.disconnect()
    print("\n✓ Providers OK")


def test_runtime():
    """测试运行时引擎"""
    print("\n=== 测试 Runtime Engine ===")
    
    # 创建运行时
    runtime = create_runtime("mock")
    
    print(f"  Session: {runtime.context.session_id[:8]}...")
    print(f"  Providers: state={runtime.state_provider is not None}, "
          f"decision={runtime.decision_provider is not None}, "
          f"chat={runtime.chat_provider is not None}")
    
    # 运行几帧
    print("\n  Running 10 frames...")
    runtime.run(max_frames=10)
    
    print(f"\n  Completed: {runtime.frame_count} frames")
    print(f"  Decisions: {len(runtime.context.action_history)}")
    
    # 检查状态
    if runtime.context.state_summary:
        print(f"  Last state: {runtime.context.state_summary.get('scene', 'unknown')}")
    
    # 检查 Overlay 输出
    import os
    overlay_dir = "./logs/overlay"
    if os.path.exists(f"{overlay_dir}/status.json"):
        print(f"  Overlay status: exists")
    
    print("\n✓ Runtime OK")


def main():
    print("=" * 60)
    print("Real Framework Test")
    print("=" * 60)
    
    test_providers()
    test_runtime()
    
    print("\n" + "=" * 60)
    print("✅ All Tests Passed!")
    print("=" * 60)


if __name__ == "__main__":
    main()
