# AI Trainer Live - Framework Architecture

## 目录结构

```
pokebot-gen3/
├── core/                      # 框架核心
│   ├── __init__.py           # 模块导出
│   ├── context.py            # 统一上下文对象
│   ├── interfaces.py         # 插件接口定义
│   ├── config.py             # 统一配置系统
│   ├── logging.py            # 统一日志系统
│   └── runtime.py            # 主循环引擎
│
├── modules/                   # 功能模块
│   ├── vision/               # 视觉决策模块
│   │   ├── screenshot.py    # 截图提供者
│   │   └── decision.py      # 决策引擎
│   │
│   ├── chat/                 # 弹幕模块
│   │   ├── adapter.py       # 弹幕适配器
│   │   └── aggregator.py    # 弹幕聚合器
│   │
│   ├── voting/              # 投票模块
│   │   ├── detector.py     # 关键决策检测
│   │   ├── system.py       # 投票状态机
│   │   └── candidates.py   # 候选项生成
│   │
│   ├── gifts/               # 礼物模块
│   │   ├── rule_engine.py  # 礼物规则引擎
│   │   ├── ai_mode_manager.py
│   │   ├── rule_registry.py
│   │   └── task_queue.py
│   │
│   ├── modes/               # 机器人模式
│   │   └── ai_live.py      # AI Live 模式
│   │
│   └── ...                  # 其他模块
│
├── logs/                     # 日志目录
│   └── sessions/
│       └── {session_id}/
│           ├── decisions.jsonl
│           ├── screenshots/
│           ├── votes.jsonl
│           ├── chat.jsonl
│           ├── gifts.jsonl
│           ├── errors.jsonl
│           └── summary.json
│
└── docs/                     # 文档
```

---

## 主循环流程

```
RuntimeEngine.run()
    │
    ├─ 1. collect_state()      采集游戏状态
    ├─ 2. capture_screenshot()  捕获截图
    ├─ 3. poll_chat()          轮询弹幕
    ├─ 4. check_vote()         检查投票
    ├─ 5. process_gifts()      处理礼物
    ├─ 6. make_decision()      AI 决策
    ├─ 7. apply_guard()        Action Guard
    ├─ 8. execute_action()      执行动作
    └─ 9. log_frame()          记录日志
```

---

## 核心上下文对象

```python
@dataclass
class RuntimeContext:
    # 基础信息
    session_id: str
    frame_number: int
    
    # 游戏状态
    state_summary: dict
    
    # 截图
    screenshot_base64: str
    screenshot_hash: str
    
    # 动作历史
    action_history: list[ActionRecord]
    last_action: ActionRecord
    
    # 弹幕
    chat_context: dict
    
    # 投票
    vote_active: bool
    vote_title: str
    vote_options: list
    vote_counts: dict
    
    # 礼物/模式
    gift_context: dict
    active_mode: dict
    active_rules: list
    active_tasks: list
    
    # 运行时
    flags: RuntimeFlags
```

---

## 插件接口

| 接口 | 说明 | 当前实现 |
|------|------|---------|
| `StateProvider` | 游戏状态采集 | 预留 |
| `ScreenshotProvider` | 截图获取 | modules/vision/screenshot.py |
| `DecisionProvider` | AI 决策 | modules/vision/decision.py |
| `ChatProvider` | 弹幕接收 | modules/chat/adapter.py |
| `VoteProvider` | 投票系统 | modules/voting/system.py |
| `GiftProvider` | 礼物处理 | modules/gifts/system.py |
| `OverlayProvider` | 状态输出 | 预留 |
| `RecoveryProvider` | 错误恢复 | 预留 |

---

## 配置系统

```python
@dataclass
class Config:
    vision: VisionConfig      # 视觉配置
    chat: ChatConfig         # 弹幕配置
    vote: VoteConfig         # 投票配置
    gift: GiftConfig         # 礼物配置
    ai: AIConfig             # AI 配置
    logging: LoggingConfig  # 日志配置
    runtime: RuntimeConfig   # 运行时配置

# Profiles
- base    # 基础配置
- mock    # 测试配置
- live    # 直播配置
- safe    # 安全配置
- dev     # 开发配置
```

### 使用方式

```python
from core import load_config, get_config

# 加载配置
load_config("live")

# 获取配置
config = get_config()
config.vision.api_cooldown  # 2.0
config.ai.default_mode     # "auto"
```

---

## 日志目录结构

```
logs/sessions/{profile}_{timestamp}_{uuid}/
├── decisions.jsonl      # 每帧决策记录
├── screenshots/         # 截图 (可选)
├── votes.jsonl          # 投票事件
├── chat.jsonl           # 弹幕消息
├── gifts.jsonl          # 礼物事件
├── errors.jsonl         # 错误记录
├── state.jsonl          # 状态快照
└── summary.json         # 会话摘要
```

### 日志格式 (decisions.jsonl)

```json
{
  "timestamp": 1234567890.123,
  "frame": 100,
  "action": "MOVE_UP",
  "reason": "投票结果: 1 (3票)",
  "confidence": 0.9,
  "source": "vote",
  "state": "overworld",
  "vote_active": true,
  "chat_activity": 0.8,
  "mode": "auto"
}
```

---

## 使用示例

```python
from core import create_runtime, get_config

# 1. 加载配置
config = load_config("dev")

# 2. 创建运行时
runtime = create_runtime("dev")

# 3. 设置回调
runtime.on_decision = lambda d: print(f"Decision: {d['action']}")

# 4. 运行
runtime.run(max_frames=1000)

# 5. 或手动控制
for _ in range(100):
    runtime._frame()
```

---

## 已有模块对应关系

| 功能 | 源文件 | 框架接口 |
|------|--------|---------|
| 截图 | modules/vision/screenshot.py | ScreenshotProvider |
| 决策 | modules/vision/decision.py | DecisionProvider |
| 弹幕 | modules/chat/adapter.py | ChatProvider |
| 弹幕聚合 | modules/chat/aggregator.py | - |
| 投票 | modules/voting/system.py | VoteProvider |
| 关键检测 | modules/voting/detector.py | - |
| 礼物 | modules/gifts/system.py | GiftProvider |
| 模式管理 | modules/gifts/ai_mode_manager.py | - |
| 规则 | modules/gifts/rule_registry.py | - |
| 任务 | modules/gifts/task_queue.py | - |

---

## 待实现占位

| 接口 | 说明 |
|------|------|
| `OverlayProvider` | 状态输出到 OBS/Streamlabs |
| `RecoveryProvider` | 自动恢复崩溃/卡死 |
| `StateProvider` | 从内存读取真实游戏状态 |
| 多平台适配 | Twitch/Bilibili/YouTube 弹幕 |

---

## 扩展方式

### 添加新功能

1. **实现插件接口**
   ```python
   class MyProvider(DecisionProvider):
       def decide(self, context) -> dict:
           # 实现决策逻辑
           pass
   ```

2. **注册提供者**
   ```python
   runtime.decision_provider = MyProvider()
   ```

3. **或使用配置**
   ```python
   load_config("my_profile")
   ```

### 添加新配置

```python
# core/config.py
@dataclass
class MyConfig:
    enabled: bool = True
    custom_field: str = "default"

# 在 Config 中添加
@dataclass
class Config:
    my: MyConfig = field(default_factory=MyConfig)
```
