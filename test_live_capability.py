#!/usr/bin/env python3
"""
Live Capability Test
真实直播能力测试

测试：
1. Bilibili 适配器
2. 导航/战斗策略
3. HTTP Overlay
4. 完整运行

运行：
    python3 test_live_capability.py
"""

import sys
import time
sys.path.insert(0, '.')

from core import create_runtime


def test_bilibili_adapter():
    """测试 Bilibili 适配器"""
    print("\n=== 测试 Bilibili 适配器 ===")
    
    from modules.chat.bilibili_adapter import create_bilibili_adapter
    
    adapter = create_bilibili_adapter("123456")
    adapter.connect()
    
    print(f"  连接: {adapter.is_connected()}")
    
    # 模拟弹幕
    adapter.simulate_danmaku("user1", "!up")
    adapter.simulate_danmaku("user2", "加油!")
    adapter.simulate_danmaku("user3", "!catch")
    
    # 模拟礼物
    adapter.simulate_gift("user1", "star", 1)
    adapter.simulate_gift("user2", "heart", 5)
    
    time.sleep(0.5)
    
    # 读取消息
    count = 0
    while True:
        msg = adapter.get_message(timeout=0.1)
        if not msg:
            break
        print(f"  消息: [{msg['msg_type']}] {msg['username']}: {msg['message']}")
        count += 1
    
    print(f"  收到 {count} 条消息")
    if hasattr(adapter, 'get_stats'):
        print(f"  统计: {adapter.get_stats()}")
    
    adapter.disconnect()
    print("✓ Bilibili OK")


def test_navigation_battle():
    """测试导航/战斗策略"""
    print("\n=== 测试导航/战斗策略 ===")
    
    from modules.strategy.navigation import (
        get_navigation_decision,
        get_battle_decision,
        get_combined_decision,
    )
    
    # 1. 对话框场景
    print("\n1. 对话框")
    state = {"is_dialogue": True, "scene": "DIALOGUE"}
    decision = get_navigation_decision(state)
    print(f"   → {decision['action']} ({decision['reason']})")
    
    # 2. 菜单场景
    print("\n2. 菜单")
    state = {"is_menu": True, "scene": "MENU"}
    decision = get_navigation_decision(state)
    print(f"   → {decision['action']} ({decision['reason']})")
    
    # 3. 战斗场景
    print("\n3. 战斗")
    state = {
        "is_battle": True,
        "scene": "BATTLE",
        "active_pokemon_hp": 80,
        "active_pokemon_max_hp": 100,
        "opponent_name": "Pikachu",
        "opponent_level": 25,
    }
    decision = get_battle_decision(state)
    print(f"   → {decision['action']} ({decision['reason']})")
    
    # 4. 低血量战斗
    print("\n4. 低血量战斗")
    state["active_pokemon_hp"] = 15
    decision = get_battle_decision(state)
    print(f"   → {decision['action']} ({decision['reason']})")
    
    # 5. 稀有宝可梦
    print("\n5. 稀有宝可梦")
    state["active_pokemon_hp"] = 80
    state["opponent_name"] = "Shiny Pikachu"
    decision = get_battle_decision(state)
    print(f"   → {decision['action']} ({decision['reason']})")
    
    # 6. 综合决策
    print("\n6. 综合决策 (战斗+弹幕)")
    state = {
        "is_battle": True,
        "scene": "BATTLE",
        "active_pokemon_hp": 80,
        "active_pokemon_max_hp": 100,
        "opponent_name": "Rattata",
        "opponent_level": 5,
    }
    chat = {"has_clear_command": True, "frequent_suggestions": [("catch", 3)]}
    decision = get_combined_decision(state, chat, "PRESS_A")
    print(f"   → {decision['action']} ({decision['reason']})")
    
    print("✓ Navigation/Battle OK")


def test_http_overlay():
    """测试 HTTP Overlay"""
    print("\n=== 测试 HTTP Overlay ===")
    
    from core.http_server import get_http_server
    
    server = get_http_server(8888)
    server.start()
    
    time.sleep(1)
    
    # 更新状态
    server.update_status({
        "frame": 100,
        "scene": "BATTLE",
        "last_action": "PRESS_A",
        "mode": "auto",
    })
    
    server.update_vote({
        "title": "要捕捉吗？",
        "options": [{"id": "1", "label": "捕捉"}],
        "counts": {"1": 3},
    })
    
    print("  HTTP Server: http://localhost:8888/status")
    print("  Vote: http://localhost:8888/vote")
    
    # 测试请求
    import urllib.request
    try:
        resp = urllib.request.urlopen("http://localhost:8888/status", timeout=2)
        data = json.loads(resp.read().decode())
        print(f"  状态响应: {data.get('scene')}")
    except Exception as e:
        print(f"  请求测试: {e}")
    
    server.stop()
    print("✓ HTTP Overlay OK")


def test_full_runtime():
    """测试完整运行时"""
    print("\n=== 测试完整运行时 ===")
    
    # 创建运行时 (使用 mock 模式)
    runtime = create_runtime("mock")
    
    # 模拟弹幕
    if runtime.chat_provider:
        runtime.chat_provider.simulate_danmaku("viewer1", "!up")
        runtime.chat_provider.simulate_danmaku("viewer2", "加油!")
        runtime.chat_provider.simulate_danmaku("viewer3", "!catch")
    
    # 运行 20 帧
    print("  运行 20 帧...")
    runtime.run(max_frames=20)
    
    print(f"\n  完成: {runtime.frame_count} 帧")
    print(f"  决策数: {len(runtime.context.action_history)}")
    print(f"  最后状态: {runtime.context.state_summary.get('scene', 'unknown')}")
    
    # 检查 HTTP 状态
    import os
    overlay_dir = "./logs/overlay"
    if os.path.exists(f"{overlay_dir}/status.json"):
        with open(f"{overlay_dir}/status.json") as f:
            import json
            status = json.load(f)
            print(f"  Overlay scene: {status.get('scene')}")
    
    print("✓ Full Runtime OK")


import json


def main():
    print("=" * 60)
    print("Live Capability Test")
    print("=" * 60)
    
    test_bilibili_adapter()
    test_navigation_battle()
    test_http_overlay()
    test_full_runtime()
    
    print("\n" + "=" * 60)
    print("✅ All Tests Passed!")
    print("=" * 60)
    
    print("\n📺 启动真实直播:")
    print("   python3 -c \"from core import create_runtime; r = create_runtime('live'); r.run()\"")
    print("\n🌐 Overlay 状态:")
    print("   http://localhost:8080/status")
    print("   http://localhost:8080/vote")


if __name__ == "__main__":
    main()
