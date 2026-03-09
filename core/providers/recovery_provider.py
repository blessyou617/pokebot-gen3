"""
Recovery Provider
恢复提供者

异常捕获、连续错误计数、API 失败 fallback、模拟器失联检测
"""

import time
from typing import Optional
from dataclasses import dataclass, field
from core.interfaces import RecoveryProvider


@dataclass
class ErrorRecord:
    """错误记录"""
    error_type: str
    message: str
    timestamp: float = field(default_factory=time.time)
    frame: int = 0
    recovered: bool = False


class RealRecoveryProvider(RecoveryProvider):
    """
    真实恢复提供者
    
    功能：
    - 异常捕获
    - 连续错误计数
    - API 失败 fallback
    - 模拟器失联检测
    - 安全模式回退
    """
    
    def __init__(self):
        # 错误计数
        self._error_count = 0
        self._max_errors = 5
        self._error_window = 60.0  # 60秒内
        
        # 错误历史
        self._errors: list[ErrorRecord] = []
        self._max_error_history = 50
        
        # API 失败计数
        self._api_failures = 0
        self._api_fail_threshold = 3
        
        # 模拟器状态
        self._emulator_connected = True
        self._last_frame_time = time.time()
        self._frame_timeout = 5.0  # 5秒无帧更新认为失联
        
        # 安全模式
        self._safe_mode = False
        
        # 回调
        self._on_critical_error: Optional[callable] = None
    
    def is_ready(self) -> bool:
        return True
    
    def check_health(self) -> dict:
        """
        检查健康状态
        
        Returns:
            {
                "healthy": bool,
                "error_count": int,
                "api_failures": int,
                "emulator_connected": bool,
                "safe_mode": bool,
                "recent_errors": list,
            }
        """
        now = time.time()
        
        # 清理过期错误
        self._errors = [
            e for e in self._errors
            if now - e.timestamp < self._error_window
        ]
        
        # 检查模拟器连接
        if now - self._last_frame_time > self._frame_timeout:
            self._emulator_connected = False
        
        # 检查是否进入安全模式
        if len(self._errors) >= self._max_errors:
            self._safe_mode = True
        
        return {
            "healthy": len(self._errors) < self._max_errors,
            "error_count": len(self._errors),
            "api_failures": self._api_failures,
            "emulator_connected": self._emulator_connected,
            "safe_mode": self._safe_mode,
            "recent_errors": [
                {"type": e.error_type, "message": e.message, "timestamp": e.timestamp}
                for e in self._errors[-5:]
            ],
        }
    
    def record_error(self, error: Exception, frame: int = 0) -> bool:
        """
        记录错误
        
        Args:
            error: 异常
            frame: 当前帧号
            
        Returns:
            是否成功恢复
        """
        now = time.time()
        
        # 创建错误记录
        record = ErrorRecord(
            error_type=type(error).__name__,
            message=str(error),
            timestamp=now,
            frame=frame,
        )
        
        self._errors.append(record)
        
        # 限制历史长度
        if len(self._errors) > self._max_error_history:
            self._errors = self._errors[-self._max_error_history:]
        
        # 更新计数
        self._error_count = len(self._errors)
        
        print(f"[Recovery] Error: {record.error_type} at frame {frame}")
        
        # 检查是否需要关键错误回调
        if self._error_count >= self._max_errors:
            if self._on_critical_error:
                self._on_critical_error(record)
        
        return self._error_count < self._max_errors
    
    def record_api_failure(self) -> bool:
        """
        记录 API 失败
        
        Returns:
            是否应该切换到 fallback
        """
        self._api_failures += 1
        
        print(f"[Recovery] API failure: {self._api_failures}/{self._api_fail_threshold}")
        
        return self._api_failures >= self._api_fail_threshold
    
    def reset_api_failures(self):
        """重置 API 失败计数"""
        self._api_failures = 0
    
    def update_frame(self):
        """更新帧时间"""
        self._last_frame_time = time.time()
        self._emulator_connected = True
    
    def recover(self, error: Optional[Exception] = None) -> bool:
        """
        尝试恢复
        
        Args:
            error: 导致错误的异常
            
        Returns:
            是否成功恢复
        """
        if error:
            return self.record_error(error)
        
        # 通用恢复
        self._error_count = max(0, self._error_count - 1)
        self._emulator_connected = True
        
        return True
    
    def enter_safe_mode(self):
        """进入安全模式"""
        self._safe_mode = True
        print("[Recovery] Entered safe mode")
    
    def exit_safe_mode(self):
        """退出安全模式"""
        self._safe_mode = False
        self._errors.clear()
        self._error_count = 0
        print("[Recovery] Exited safe mode")
    
    def on_critical_error(self, callback: callable):
        """设置关键错误回调"""
        self._on_critical_error = callback


# 全局实例
_recovery_provider = RealRecoveryProvider()


def get_recovery_provider() -> RealRecoveryProvider:
    return _recovery_provider
