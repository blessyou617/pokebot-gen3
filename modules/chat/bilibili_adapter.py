"""
Bilibili Live Adapter - 真实版
支持 WebSocket 弹幕接收和礼物事件
"""

import asyncio
import json
import time
import threading
import queue
import hashlib
import struct
import base64
from typing import Optional, Callable
from dataclasses import dataclass
from urllib.parse import urlencode
from urllib.request import urlopen, Request

try:
    import websockets
    import aiohttp
    HAS_DEPS = True
except ImportError:
    HAS_DEPS = False


@dataclass
class BilibiliMessage:
    """Bilibili 消息"""
    msg_type: str  # danmaku, gift, system
    username: str
    message: str
    timestamp: float
    raw: dict


class BilibiliLiveAdapter:
    """
    Bilibili 直播适配器 - 真实版
    
    使用方法:
    adapter = BilibiliLiveAdapter(room_id="123456")
    adapter.connect()
    """
    
    def __init__(self, room_id: str):
        self.room_id = room_id
        self._connected = False
        self._running = False
        self._ws = None
        self._message_queue = queue.Queue()
        self._callback: Optional[Callable] = None
        
        # 统计
        self._danmaku_count = 0
        self._gift_count = 0
        
        # 配置
        self._reconnect_delay = 5
        self._max_reconnect = 10
        self._reconnect_count = 0
        
        # 协程循环
        self._loop = None
        self._thread = None
        
        # Auth
        self._token = None
    
    def connect(self) -> bool:
        """连接直播间"""
        if not HAS_DEPS:
            print("[Bilibili] 依赖未安装，使用占位模式")
            print("[Bilibili] 安装: pip install websockets aiohttp")
            return False
        
        try:
            # 获取房间信息
            self._get_room_info()
            
            # 启动接收线程
            self._running = True
            self._thread = threading.Thread(target=self._run_async, daemon=True)
            self._thread.start()
            
            self._connected = True
            print(f"[Bilibili] 已连接到房间: {self.room_id}")
            return True
            
        except Exception as e:
            print(f"[Bilibili] 连接失败: {e}")
            self._connected = False
            return False
    
    def disconnect(self):
        """断开连接"""
        self._running = False
        self._connected = False
        
        if self._loop and not self._loop.is_closed():
            self._loop.call_soon_threadsafe(self._loop.stop)
        
        print("[Bilibili] 已断开连接")
    
    def is_connected(self) -> bool:
        return self._connected
    
    def _get_room_info(self):
        """获取房间信息"""
        # 获取 room_id -> real_room_id
        api = f"https://api.live.bilibili.com/room/v1/Room/room_init?id={self.room_id}"
        try:
            resp = urlopen(api, timeout=5)
            data = json.loads(resp.read().decode())
            if data.get("code") == 0:
                self._real_room_id = data["data"]["room_id"]
            else:
                self._real_room_id = int(self.room_id)
        except:
            self._real_room_id = int(self.room_id)
        
        # 获取 token
        api = f"https://api.live.bilibili.com/xlive/web-room/v1/index/getInfo?room_id={self._real_room_id}"
        try:
            resp = urlopen(api, timeout=5)
            data = json.loads(resp.read().decode())
            if data.get("code") == 0:
                self._token = data["data"]["token"]
        except:
            self._token = ""
    
    def _run_async(self):
        """异步运行"""
        try:
            asyncio.run(self._ws_loop())
        except Exception as e:
            print(f"[Bilibili] WebSocket 错误: {e}")
            self._connected = False
    
    async def _ws_loop(self):
        """WebSocket 循环"""
        uri = f"wss://broadcastlv.bilibili.com:443/sub"
        
        # 构建认证包
        auth_params = {
            "roomid": self._real_room_id,
            "token": self._token,
        }
        auth_body = json.dumps(auth_params).encode()
        
        try:
            async with websockets.connect(uri) as ws:
                # 发送认证
                auth_packet = self._build_packet(7, auth_body)
                await ws.send(auth_packet)
                
                # 接收消息
                while self._running:
                    try:
                        msg = await asyncio.wait_for(ws.recv(), timeout=3)
                        self._handle_message(msg)
                    except asyncio.TimeoutError:
                        # 发送心跳
                        heartbeat = self._build_packet(2, b"")
                        await ws.send(heartbeat)
                    except websockets.exceptions.ConnectionClosed:
                        print("[Bilibili] 连接关闭，尝试重连...")
                        break
                        
        except Exception as e:
            print(f"[Bilibili] WebSocket 错误: {e}")
        
        # 重连
        if self._running and self._reconnect_count < self._max_reconnect:
            self._reconnect_count += 1
            print(f"[Bilibili] {self._reconnect_delay}秒后重连 ({self._reconnect_count}/{self._max_reconnect})")
            time.sleep(self._reconnect_delay)
            self._run_async()
    
    def _build_packet(self, operation: int, body: bytes) -> bytes:
        """构建 WebSocket 包"""
        # header: 16 bytes
        # [0-3] payload length
        # [4-7] header length (16)
        # [8-11] protocol version (1)
        # [12-15] operation
        header = struct.pack(">IHII", len(body), 16, 1, operation)
        return header + body
    
    def _handle_message(self, data: bytes):
        """处理消息"""
        try:
            # 解析包
            if len(data) < 16:
                return
            
            payload_length, = struct.unpack(">I", data[0:4])
            operation, = struct.unpack(">I", data[12:16])
            
            # 心跳回复
            if operation == 2:
                return
            
            # 认证回复
            if operation == 8:
                print("[Bilibili] 认证成功")
                return
            
            # 消息
            if operation == 5:
                body = data[16:16+payload_length]
                messages = body.decode("utf-8", errors="ignore")
                
                for line in messages.split("\n"):
                    if not line.strip():
                        continue
                    
                    try:
                        msg = json.loads(line)
                        self._parse_message(msg)
                    except:
                        pass
                        
        except Exception as e:
            pass
    
    def _parse_message(self, msg: dict):
        """解析消息"""
        try:
            cmd = msg.get("cmd", "")
            
            # 弹幕
            if cmd == "DANMU_MSG":
                info = msg.get("info", [{}])
                if len(info) > 0:
                    info2 = info[0] if isinstance(info[0], dict) else {}
                    username = info2.get("2", {}).get("1", "未知用户")
                    content = info[1] if len(info) > 1 else ""
                    
                    bilibili_msg = BilibiliMessage(
                        msg_type="danmaku",
                        username=username,
                        message=content,
                        timestamp=time.time(),
                        raw=msg
                    )
                    self._put_message(bilibili_msg)
                    self._danmaku_count += 1
            
            # 礼物
            elif cmd.startswith("SEND_GIFT"):
                gift = msg.get("data", {})
                username = gift.get("uname", "未知")
                gift_name = gift.get("giftName", "礼物")
                num = gift.get("num", 1)
                
                bilibili_msg = BilibiliMessage(
                    msg_type="gift",
                    username=username,
                    message=f"{gift_name}x{num}",
                    timestamp=time.time(),
                    raw=msg
                )
                self._put_message(bilibili_msg)
                self._gift_count += 1
            
            # 关注
            elif cmd == "INTERACT_WORD":
                username = msg.get("data", {}).get("uname", "未知")
                bilibili_msg = BilibiliMessage(
                    msg_type="follow",
                    username=username,
                    message="关注了直播间",
                    timestamp=time.time(),
                    raw=msg
                )
                self._put_message(bilibili_msg)
                
        except Exception as e:
            print(f"[Bilibili] 解析错误: {e}")
    
    def _put_message(self, msg: BilibiliMessage):
        """放入消息队列"""
        self._message_queue.put({
            "username": msg.username,
            "message": msg.message,
            "timestamp": msg.timestamp,
            "msg_type": msg.msg_type,
            "raw": msg.raw,
        })
        
        if self._callback:
            self._callback(msg)
    
    def get_message(self, timeout: float = 0.1) -> Optional[dict]:
        """获取消息"""
        try:
            return self._message_queue.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def on_message(self, callback: Callable):
        """设置消息回调"""
        self._callback = callback
    
    def get_stats(self) -> dict:
        """获取统计"""
        return {
            "danmaku_count": self._danmaku_count,
            "gift_count": self._gift_count,
            "connected": self._connected,
        }


# 工厂函数
def create_bilibili_adapter(room_id: str):
    """创建 Bilibili 适配器"""
    if HAS_DEPS:
        return BilibiliLiveAdapter(room_id)
    else:
        # 导入占位版本
        from modules.chat.bilibili_adapter import BilibiliPlaceholderAdapter
        print("[Bilibili] 使用占位适配器")
        return BilibiliPlaceholderAdapter(room_id)


# ============ 占位适配器 (无依赖时使用) ============

class BilibiliPlaceholderAdapter:
    """Bilibili 占位适配器"""
    
    def __init__(self, room_id: str):
        self.room_id = room_id
        self._connected = False
        self._message_queue = queue.Queue()
    
    def connect(self) -> bool:
        self._connected = True
        return True
    
    def disconnect(self):
        self._connected = False
    
    def is_connected(self) -> bool:
        return self._connected
    
    def get_message(self, timeout: float = 0.1) -> Optional[dict]:
        try:
            return self._message_queue.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def simulate_danmaku(self, username: str, message: str):
        self._message_queue.put({
            "username": username,
            "message": message,
            "timestamp": time.time(),
            "msg_type": "danmaku",
        })
    
    def simulate_gift(self, username: str, gift_name: str, value: int):
        self._message_queue.put({
            "username": username,
            "message": f"{gift_name}x{value}",
            "timestamp": time.time(),
            "msg_type": "gift",
            "gift_name": gift_name,
            "value": value,
        })
