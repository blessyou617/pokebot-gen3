#!/usr/bin/env python3
"""
Framework Test
框架测试

测试核心功能：
1. 配置系统
2. 上下文对象
3. 日志系统
4. 运行时引擎

运行：
    python3 test_framework.py
"""

import sys
import time
sys.path.insert(0, '.')

from core import (
    RuntimeContext,
    AgentContext,
    RuntimeFlags,
    load_config,
    get_config,
    start_session,
    end_session,
    get_logger,
    create_runtime,
)


def test_config():
    """测试配置系统"""
    print("\n=== 测试配置系统 ===")
    
    # 加载不同配置
    for profile in ["base", "mock", "dev"]:
        config = load_config(profile)
        print(f"  Profile: {profile}")
        print(f"    Vision: enabled={config.vision.enabled}, mock={config.vision.use_mock}")
        print(f"    Chat: enabled={config.chat.enabled}")
        print(f"    AI mode: {config.ai.default_mode}")
        print(f"    Debug: {config.runtime.debug}")
    
    print("✓ Config OK")


def test_context():
    """测试上下文对象"""
    print("\n=== 测试上下文对象 ===")
    
    # 创建上下文
    ctx = RuntimeContext()
    ctx.session_id = "test_session"
    ctx.frame_number = 100
    
    # 设置状态
    ctx.state_summary = {
        "game_state": "BATTLE",
        "is_battle": True,
        "is_menu": False,
        "is_overworld": False,
    }
    
    # 设置弹幕
    ctx.chat_context = {
        "activity_level": 0.7,
        "has_clear_command": True,
        "frequent_suggestions": [("up", 3)],
    }
    
    # 设置投票
    ctx.vote_active = True
    ctx.vote_title = "要捕捉吗？"
    ctx.vote_counts = {"1": 3, "2": 2}
    
    # 设置模式
    ctx.active_mode = {
        "mode": "aggressive",
        "chat_weight": 0.2,
        "aggression": 0.9,
    }
    
    # 测试便捷方法
    print(f"  游戏状态: {ctx.get_game_state()}")
    print(f"  在战斗: {ctx.is_battle()}")
    print(f"  在菜单: {ctx.is_menu()}")
    print(f"  在户外: {ctx.is_overworld()}")
    print(f"  弹幕活跃度: {ctx.get_chat_activity()}")
    print(f"  有明确命令: {ctx.has_clear_command()}")
    
    # Agent 上下文
    agent = AgentContext(ctx)
    print(f"  当前模式: {agent.mode}")
    print(f"  弹幕权重: {agent.chat_weight}")
    print(f"  攻击性: {agent.aggression}")
    print(f"  应听取弹幕: {agent.should_listen_to_chat()}")
    
    # 转换为字典
    d = ctx.to_dict()
    print(f"  上下文键: {list(d.keys())}")
    
    print("✓ Context OK")


def test_logging():
    """测试日志系统"""
    print("\n=== 测试日志系统 ===")
    
    # 启动会话
    session_id = start_session("test")
    print(f"  会话: {session_id}")
    
    logger = get_logger()
    
    # 记录各种日志
    logger.log_decision(RuntimeContext(), {
        "action": "PRESS_A",
        "reason": "战斗",
        "confidence": 0.9,
        "source": "ai",
    })
    
    logger.log_chat("viewer1", "!up", True)
    logger.log_chat("viewer2", "加油!", False)
    
    logger.log_vote("started", {"title": "测试投票"})
    logger.log_vote("closed", {"winner": "1", "votes": 5})
    
    logger.log_gift("star", "viewer1", 1)
    
    logger.log_error("Test error", {"frame": 100})
    
    # 保存摘要
    end_session({
        "total_frames": 100,
        "total_decisions": 50,
    })
    
    print("  日志已保存到 logs/sessions/")
    
    print("✓ Logging OK")


def test_runtime():
    """测试运行时引擎"""
    print("\n=== 测试运行时引擎 ===")
    
    # 创建运行时
    runtime = create_runtime("mock")
    
    # 检查初始化
    print(f"  Session: {runtime.context.session_id}")
    print(f"  Frame: {runtime.frame_count}")
    print(f"  Config: {runtime.config.profile}")
    
    # 运行几帧
    print("  运行 5 帧...")
    runtime.run(max_frames=5)
    
    print(f"  完成帧数: {runtime.frame_count}")
    print(f"  决策数: {len(runtime.context.action_history)}")
    
    print("✓ Runtime OK")


def main():
    print("=" * 60)
    print("Framework Test")
    print("=" * 60)
    
    test_config()
    test_context()
    test_logging()
    test_runtime()
    
    print("\n" + "=" * 60)
    print("✅ All Tests Passed!")
    print("=" * 60)


if __name__ == "__main__":
    main()
