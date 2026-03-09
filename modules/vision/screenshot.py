"""
Screenshot Provider
从模拟器获取截图

使用 LibMGBA 的截图功能（如果可用）
或通过内存读取生成截图
"""

import time
import io
from typing import Optional
from PIL import Image
import numpy as np

from modules.context import context


class ScreenshotProvider:
    """
    截图采集器
    
    功能：
    1. 从模拟器获取当前帧
    2. 周期性保存截图
    3. 与主循环集成
    """
    
    def __init__(self, save_dir: str = "./screenshots"):
        self.save_dir = save_dir
        self._last_capture_time = 0
        self._capture_interval = 1.0  # 最小捕获间隔(秒)
        self._last_image: Optional[Image.Image] = None
        
    def capture(self) -> Optional[Image.Image]:
        """
        获取当前帧截图
        
        优先使用 LibMGBA 的截图功能
        """
        try:
            # 方法1: 使用 LibMGBA 截图 (如果有)
            if hasattr(context.emulator, 'capture_screen'):
                image = context.emulator.capture_screen()
                if image is not None:
                    self._last_image = image
                    return image
            
            # 方法2: 尝试从 GPU 纹理读取 (某些模拟器支持)
            if hasattr(context.emulator, 'get_screen_buffer'):
                buffer = context.emulator.get_screen_buffer()
                if buffer is not None:
                    # 转换为 PIL Image
                    image = Image.frombuffer('RGB', (240, 160), buffer, 'raw', 'RGBX', 0, 1)
                    self._last_image = image
                    return image
            
            return self._last_image
            
        except Exception as e:
            print(f"[Screenshot] Capture error: {e}")
            return self._last_image
    
    def capture_and_save(self, filename: Optional[str] = None) -> Optional[str]:
        """
        捕获并保存截图
        
        Returns:
            保存的文件路径
        """
        image = self.capture()
        if image is None:
            return None
        
        if filename is None:
            timestamp = int(time.time() * 1000)
            filename = f"screenshot_{timestamp}.png"
        
        import os
        os.makedirs(self.save_dir, exist_ok=True)
        filepath = f"{self.save_dir}/{filename}"
        
        image.save(filepath)
        return filepath
    
    def get_last_image(self) -> Optional[Image.Image]:
        """获取最近一次截图"""
        return self._last_image
    
    def get_thumbnail(self, size: tuple = (120, 80)) -> Optional[Image.Image]:
        """获取缩略图 (用于传输给 AI)"""
        if self._last_image is None:
            return None
        return self._last_image.resize(size, Image.LANCZOS)
    
    def should_capture(self) -> bool:
        """检查是否应该捕获新帧"""
        now = time.time()
        if now - self._last_capture_time >= self._capture_interval:
            self._last_capture_time = now
            return True
        return False
    
    def get_base64_thumbnail(self, size: tuple = (120, 80)) -> Optional[str]:
        """获取 Base64 编码的缩略图"""
        thumb = self.get_thumbnail(size)
        if thumb is None:
            return None
        
        import base64
        buffer = io.BytesIO()
        thumb.save(buffer, format='JPEG', quality=60)
        return base64.b64encode(buffer.getvalue()).decode()
    
    def get_state_summary(self) -> dict:
        """
        获取状态摘要 (供视觉决策参考)
        """
        from modules.ai.engine import get_ai_engine
        
        ai = get_ai_engine()
        state_info = ai.get_game_state_info()
        
        if state_info is None:
            return {"game_state": "unknown"}
        
        return {
            "game_state": state_info.game_state,
            "is_battle": state_info.is_battle,
            "is_overworld": state_info.is_overworld,
            "is_menu": state_info.is_menu,
            "party_count": state_info.party_count,
            "active_pokemon": f"{state_info.active_pokemon_name} Lv? HP:{state_info.active_pokemon_hp}/{state_info.active_pokemon_max_hp}" if state_info.active_pokemon_name else "None",
            "opponent": f"{state_info.opponent_name} Lv{state_info.opponent_level} HP:{state_info.opponent_hp}" if state_info.opponent_name else "None",
        }


# 全局实例
screenshot_provider = ScreenshotProvider()


def get_screenshot_provider() -> ScreenshotProvider:
    return screenshot_provider
