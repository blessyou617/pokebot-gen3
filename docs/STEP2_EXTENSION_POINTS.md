# 第二步：识别扩展点

## 现有代码架构分析

### 主循环流程 (modules/main.py)

```python
while True:
    # 1. 获取游戏状态
    game_state = get_game_state()
    
    # 2. 构建帧信息
    frame_info = FrameInfo(...)
    
    # 3. 处理监听器
    for listener in context.bot_listeners:
        listener.handle_frame(frame_info)
    
    # 4. 执行控制器栈
    if len(context.controller_stack) > 0:
        next(context.controller_stack[-1])
    
    # 5. 运行单帧
    context.emulator.run_single_frame()
```

### 关键扩展点

| 位置 | 现有模块 | 扩展方式 |
|------|----------|----------|
| `get_game_state()` | memory.py | 可在之前插入 AI 决策 |
| `context.bot_listeners` | 战斗/遇敌监听器 | 添加新的监听器 |
| `context.controller_stack` | BotMode 控制器 | 可推入自定义控制器 |
| 按键处理 | keyboard.py | 可拦截/修改按键 |

---

## 新增模块与现有代码的集成方式

### 1. ai_decision_engine 集成

**集成位置**: `modules/main.py` 的主循环

**集成方式**:
```python
# 在获取游戏状态后，决策前
from modules.ai import get_ai_engine, GameStateInfo

ai_engine = get_ai_engine()
if ai_engine.is_enabled():
    state_info = convert_game_state(game_state)
    decision = ai_engine.get_decision(state_info, decision_type)
    if decision:
        action = ai_engine.get_action_string(decision)
        execute_action(action)
```

### 2. mock_chat_adapter 集成

**集成位置**: `modules/chat/` 或 HTTP 服务器

**集成方式**:
```python
# 作为独立线程运行
from modules.chat import get_mock_chat

chat = get_mock_chat()
chat.start_mock_stream()  # 后台线程
msg = chat.get_message()  # 主循环中获取
```

### 3. voting_system 集成

**集成位置**: 新增 `context.voting` 属性

**集成方式**:
```python
# 在处理弹幕时
from modules.voting import get_voting_system

voting = get_voting_system()
if voting.is_active():
    voting.add_vote(user_id, action)
    result = voting.get_winner()
```

### 4. gift_rule_engine 集成

**集成位置**: 礼物 webhook 或 定时检查

**集成方式**:
```python
# 礼物事件触发
from modules.gifts import get_gift_engine

gift_engine = get_gift_engine()
if gift_type == "bomb":
    gift_engine.apply_effect("panic")
```

### 5. interaction_manager 集成

**集成位置**: `modules/interaction/manager.py`

**集成方式**:
```python
# 整合所有模块
from modules.interaction import get_interaction_manager

manager = get_interaction_manager()
manager.configure(enabled=True, ai_enabled=True, chat_enabled=True)

# 在主循环中调用
action = manager.process_interaction(state_info)
if action:
    execute_action(action)
```

---

## 推荐的集成方案

### 方案 A: 插件式集成 (推荐)

不修改 `main.py`，而是通过 BotMode 接口扩展：

```python
# 新增 BotMode
class AILiveMode(BotMode):
    @staticmethod
    def name() -> str:
        return "AI-Live"
    
    def run(self):
        while True:
            # 使用 interaction_manager
            action = manager.process_interaction(state_info)
            yield action
```

### 方案 B: 监听器集成

通过 bot_listeners 扩展：

```python
# 新增监听器
class AIChatListener:
    def handle_frame(self, frame_info):
        # 处理弹幕 -> AI 决策 -> 修改 controller_stack
        pass
```

### 方案 C: 配置开关集成

在配置文件中添加开关：

```yaml
# config/ai-live.yml
ai_enabled: false
chat_enabled: true
chat_source: "mock"  # mock/twitch/bilibili
```

---

## 总结：扩展点映射

| 新模块 | 现有模块 | 集成方式 | 复杂度 |
|--------|----------|----------|--------|
| ai_decision_engine | main.py | 导入调用 | ⭐ |
| mock_chat_adapter | chat/ | 新增模块 | ⭐ |
| voting_system | bot_listeners | 监听器 | ⭐⭐ |
| gift_rule_engine | webhooks | HTTP 回调 | ⭐⭐ |
| interaction_manager | main.py | 整合调用 | ⭐⭐ |

---

## 下一步

选择集成方案后，实现：
- 第三步：最小扩展（已完成 demo）
- 第四步：mock_chat（已完成 demo）
- 第五步：集成到主循环
