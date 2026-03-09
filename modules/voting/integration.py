"""
Voting Integration
投票集成

将投票系统与决策引擎集成
"""

from modules.voting import (
    get_voting_system,
    get_critical_detector,
    create_vote_options,
    CandidateGenerator,
)


class VotingIntegration:
    """
    投票集成器
    
    负责：
    1. 检测关键决策点
    2. 发起投票
    3. 收集投票
    4. 应用投票结果
    """
    
    def __init__(self):
        self.voting = get_voting_system()
        self.detector = get_critical_detector()
        
        # 配置
        self.enabled = False
        self.vote_duration = 15.0  # 投票持续时间 (秒)
        
        # 状态
        self._last_decision = None
    
    def enable(self):
        self.enabled = True
    
    def disable(self):
        self.enabled = False
    
    def is_enabled(self) -> bool:
        return self.enabled
    
    def check_and_start_vote(
        self,
        state_summary: dict,
        chat_context: dict,
        ai_confidence: float = 1.0,
        last_action: str = "",
    ) -> bool:
        """
        检查是否需要发起投票
        
        Returns:
            是否成功发起投票
        """
        if not self.enabled:
            return False
        
        # 已有投票在进行
        if self.voting.is_active():
            return False
        
        # 检测关键决策
        context = self.detector.should_trigger_vote(
            state_summary=state_summary,
            chat_context=chat_context,
            ai_confidence=ai_confidence,
            last_action=last_action,
        )
        
        if not context:
            return False
        
        # 生成投票选项
        options = create_vote_options(context)
        
        # 生成标题
        title = CandidateGenerator.generate_vote_title(context)
        
        # 发起投票
        import uuid
        vote_id = f"vote_{int(time.time())}_{uuid.uuid4().hex[:6]}"
        
        # 转换为 VoteOption
        from modules.voting.system import VoteOption
        vote_options = [
            VoteOption(
                id=opt.id,
                label=opt.label,
                action=opt.action,
            )
            for opt in options
        ]
        
        self.voting.vote_duration = self.vote_duration
        return self.voting.start_vote(vote_id, title, vote_options)
    
    def process_chat_vote(self, username: str, message: str) -> bool:
        """
        处理弹幕投票
        
        支持格式：
        - !1, !2, !3 (数字选项)
        - !up, !down, !left, !right (方向)
        - !catch, !run (动作)
        
        Returns:
            是否成功收集投票
        """
        if not self.voting.is_active():
            return False
        
        # 解析投票
        option_id = self._parse_vote_message(message)
        
        if option_id:
            return self.voting.collect_vote(username, option_id)
        
        return False
    
    def _parse_vote_message(self, message: str) -> str:
        """解析投票消息"""
        msg = message.strip().lower()
        
        if not msg.startswith("!"):
            return None
        
        cmd = msg[1:].strip()
        
        # 数字选项
        if cmd in {"1", "2", "3", "4"}:
            return cmd
        
        # 方向映射
        direction_map = {
            "up": "1",    # 假设1是上
            "down": "2",  # 假设2是下
            "left": "3",  # 假设3是左
            "right": "4", # 假设4是右
        }
        
        if cmd in direction_map:
            return direction_map[cmd]
        
        # 动作映射
        action_map = {
            "a": "1",
            "b": "2",
            "catch": "1",
            "run": "2",
            "attack": "1",
            "fight": "1",
            "yes": "1",
            "no": "2",
        }
        
        return action_map.get(cmd)
    
    def get_vote_status(self) -> dict:
        """获取投票状态"""
        return self.voting.get_status()
    
    def get_vote_result_action(self) -> tuple[str, str]:
        """
        获取投票结果动作
        
        Returns:
            (action, reason) 或 (None, None)
        """
        if not self.voting.is_active():
            return None, None
        
        # 检查是否超时
        if time.time() > self.voting.deadline:
            self.voting.close_vote()
        
        if self.voting.state.value not in {"voting", "closed"}:
            return None, None
        
        result = self.voting.get_result()
        
        if result and result.votes > 0:
            return result.action, f"投票结果: {result.option_id} ({result.votes}票)"
        
        return None, None
    
    def apply_vote_result(self) -> tuple[str, str]:
        """
        应用投票结果
        
        Returns:
            (action, reason)
        """
        result = self.voting.apply_result()
        
        if result:
            return result.action, f"投票结果: {result.action} ({result.votes}票)"
        
        return None, None
    
    def reset(self):
        """重置"""
        self.voting.reset()


# 全局实例
_voting_integration = VotingIntegration()


def get_voting_integration() -> VotingIntegration:
    return _voting_integration
