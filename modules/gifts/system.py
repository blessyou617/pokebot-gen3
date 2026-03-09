"""
Gift System Integration
礼物系统集成

整合所有礼物组件
"""

from modules.gifts import (
    get_gift_engine,
    get_ai_mode_manager,
    get_rule_registry,
    get_task_queue,
    GiftEvent,
    GiftEffect,
    GiftEffectType,
    AIMode,
    RuleType,
    TaskPriority,
    TaskFactory,
)


class GiftSystem:
    """
    礼物系统
    
    整合所有组件：
    - Gift Rule Engine
    - AI Mode Manager
    - Persistent Rule Registry
    - Task Queue
    """
    
    def __init__(self):
        # 组件
        self.gift_engine = get_gift_engine()
        self.mode_manager = get_ai_mode_manager()
        self.rule_registry = get_rule_registry()
        self.task_queue = get_task_queue()
        
        # 配置
        self.enabled = False
        
        # 绑定回调
        self.gift_engine.on_effect(self._on_gift_effect)
    
    def enable(self):
        self.enabled = True
        print("[Gift] System enabled")
    
    def disable(self):
        self.enabled = False
        print("[Gift] System disabled")
    
    def process_gift(self, gift: GiftEvent) -> bool:
        """
        处理礼物事件
        
        Args:
            gift: 礼物事件
            
        Returns:
            是否成功处理
        """
        if not self.enabled:
            return False
        
        print(f"[Gift] Processing: {gift.gift_name} x{gift.value} from {gift.sender}")
        
        # 通过规则引擎处理
        effect = self.gift_engine.process_gift(gift)
        
        if effect is None:
            print(f"[Gift] No effect for: {gift.gift_name}")
            return False
        
        return True
    
    def _on_gift_effect(self, effect: GiftEffect):
        """处理礼物效果"""
        if effect.effect_type == GiftEffectType.MODE_SWITCH:
            # 模式切换
            try:
                mode = AIMode(effect.target)
                self.mode_manager.set_mode(
                    mode=mode,
                    priority=effect.priority,
                    duration=effect.duration,
                    source=f"gift:{effect.source_gift}",
                )
                print(f"[Gift] Mode switched to: {effect.target}")
            except ValueError:
                print(f"[Gift] Invalid mode: {effect.target}")
        
        elif effect.effect_type == GiftEffectType.RULE_ADD:
            # 规则追加
            rule_type_map = {
                "explore_priority": RuleType.EXPLORE_PRIORITY,
                "catch_priority": RuleType.CATCH_PRIORITY,
                "avoid_battle": RuleType.AVOID_BATTLE,
                "prefer_battle": RuleType.PREFER_BATTLE,
                "heal_priority": RuleType.HEAL_PRIORITY,
            }
            
            rule_type = rule_type_map.get(effect.target, RuleType.EXPLORE_PRIORITY)
            
            self.rule_registry.add_rule(
                rule_type=rule_type,
                target=effect.reason,
                priority=effect.priority,
                source=f"gift:{effect.source_gift}",
                duration=effect.duration,
            )
            print(f"[Gift] Rule added: {effect.target}")
        
        elif effect.effect_type == GiftEffectType.TASK_ADD:
            # 任务追加
            task_factory_map = {
                "explore_next": TaskFactory.create_explore_task,
                "catch_any": lambda: TaskFactory.create_catch_task("any"),
                "catch_rare": TaskFactory.create_catch_rare_task,
                "heal_team": lambda: TaskFactory.create_heal_task(),
            }
            
            factory_fn = task_factory_map.get(effect.target)
            
            if factory_fn:
                task_info = factory_fn()
                
                # 转换优先级: 1-10 -> TaskPriority enum
                priority_map = {
                    1: TaskPriority.LOW,
                    2: TaskPriority.LOW,
                    3: TaskPriority.LOW,
                    4: TaskPriority.LOW,
                    5: TaskPriority.NORMAL,
                    6: TaskPriority.NORMAL,
                    7: TaskPriority.NORMAL,
                    8: TaskPriority.HIGH,
                    9: TaskPriority.HIGH,
                    10: TaskPriority.URGENT,
                }
                task_priority = priority_map.get(effect.priority, TaskPriority.NORMAL)
                
                self.task_queue.add_task(
                    name=task_info["name"],
                    target=task_info["target"],
                    description=task_info["description"],
                    priority=task_priority,
                    source=f"gift:{effect.source_gift}",
                )
                print(f"[Gift] Task added: {effect.target}")
    
    def get_context_for_decision(self) -> dict:
        """
        获取决策所需的上下文
        
        Returns:
            {
                "active_mode": {...},
                "active_rules": [...],
                "active_tasks": [...]
            }
        """
        # 获取模式
        mode_config = self.mode_manager.get_mode_config()
        
        # 获取规则
        active_rules = self.rule_registry.get_active_rules()
        rules_data = [r.to_dict() for r in active_rules]
        
        # 获取任务
        active_task = self.task_queue.get_active_task()
        pending_tasks = self.task_queue.get_pending_tasks()
        
        tasks_data = []
        if active_task:
            tasks_data.append(active_task.to_dict())
        tasks_data.extend([t.to_dict() for t in pending_tasks[:3]])
        
        return {
            "active_mode": mode_config,
            "active_rules": rules_data,
            "active_tasks": tasks_data,
        }
    
    def get_status(self) -> dict:
        """获取系统状态"""
        return {
            "enabled": self.enabled,
            "mode": self.mode_manager.get_status(),
            "rules": self.rule_registry.get_status(),
            "tasks": self.task_queue.get_status(),
        }


# 全局实例
_gift_system = GiftSystem()


def get_gift_system() -> GiftSystem:
    return _gift_system
