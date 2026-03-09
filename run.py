#!/usr/bin/env python3
"""
AI Trainer Live - 启动脚本

用法:
    python3 run.py                      # Mock 模式测试
    python3 run.py --live               # 真实直播模式
    python3 run.py --live --room 123456 # 指定 Bilibili 房间
    python3 run.py --dry-run            # 模拟运行
"""

import sys
import argparse
sys.path.insert(0, '.')

from core import create_runtime


def main():
    parser = argparse.ArgumentParser(description="AI Trainer Live")
    parser.add_argument("--mode", "-m", default="mock", choices=["mock", "live", "dev", "safe"],
                        help="运行模式 (mock/live/dev/safe)")
    parser.add_argument("--room", "-r", type=str, default="0",
                        help="Bilibili 房间号")
    parser.add_argument("--dry-run", action="store_true",
                        help="模拟运行")
    parser.add_argument("--frames", "-f", type=int, default=0,
                        help="运行帧数 (0=无限)")
    parser.add_argument("--debug", "-d", action="store_true",
                        help="调试模式")
    
    args = parser.parse_args()
    
    print("=" * 50)
    print("AI Trainer Live")
    print("=" * 50)
    print(f"模式: {args.mode}")
    if args.mode == "live":
        print(f"房间: {args.room}")
    print(f"干运行: {args.dry_run}")
    print("=" * 50)
    
    # 创建运行时
    runtime = create_runtime(args.mode, args.room)
    
    # 覆盖配置
    if args.dry_run:
        runtime.context.flags.dry_run = True
    if args.debug:
        runtime.config.runtime.debug = True
    
    # 运行
    try:
        runtime.run(max_frames=args.frames)
    except KeyboardInterrupt:
        print("\n已停止")
    except Exception as e:
        print(f"错误: {e}")
        raise


if __name__ == "__main__":
    main()
