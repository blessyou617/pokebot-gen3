"""
HTTP Status Server
最小 HTTP 状态端点

提供 JSON 状态供 OBS/浏览器查看
"""

import json
import time
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Optional


class StatusHandler(BaseHTTPRequestHandler):
    """HTTP 请求处理"""
    
    # 状态数据
    _status = {}
    _handlers = {}
    
    def do_GET(self):
        """处理 GET 请求"""
        if self.path == "/" or self.path == "/status":
            self._send_json(self._status)
        elif self.path == "/vote":
            self._send_json(self._handlers.get("vote", {}))
        elif self.path == "/stats":
            self._send_json(self._handlers.get("stats", {}))
        elif self.path == "/health":
            self._send_json({"status": "ok", "timestamp": time.time()})
        else:
            self._send_json({"error": "Not found"}, status=404)
    
    def _send_json(self, data: dict, status: int = 200):
        """发送 JSON 响应"""
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode())
    
    def log_message(self, format, *args):
        """抑制日志"""
        pass
    
    @classmethod
    def update_status(cls, status: dict):
        """更新状态"""
        cls._status = status
    
    @classmethod
    def update_vote(cls, vote: dict):
        """更新投票"""
        cls._handlers["vote"] = vote
    
    @classmethod
    def update_stats(cls, stats: dict):
        """更新统计"""
        cls._handlers["stats"] = stats


class HTTPServerRunner:
    """HTTP 服务器运行器"""
    
    def __init__(self, port: int = 8080):
        self.port = port
        self.server: Optional[HTTPServer] = None
        self._thread: Optional[threading.Thread] = None
        self._running = False
    
    def start(self):
        """启动服务器"""
        if self._running:
            return
        
        try:
            self.server = HTTPServer(("0.0.0.0", self.port), StatusHandler)
            self._thread = threading.Thread(target=self._run, daemon=True)
            self._thread.start()
            self._running = True
            print(f"[HTTP] Server started on port {self.port}")
        except Exception as e:
            print(f"[HTTP] Server error: {e}")
    
    def _run(self):
        """运行服务器"""
        if self.server:
            self.server.serve_forever()
    
    def stop(self):
        """停止服务器"""
        if self.server:
            self.server.shutdown()
            self._running = False
            print("[HTTP] Server stopped")
    
    def update_status(self, status: dict):
        """更新状态"""
        StatusHandler.update_status(status)
    
    def update_vote(self, vote: dict):
        """更新投票"""
        StatusHandler.update_vote(vote)
    
    def update_stats(self, stats: dict):
        """更新统计"""
        StatusHandler.update_stats(stats)


# 全局服务器
_http_server: Optional[HTTPServerRunner] = None


def get_http_server(port: int = 8080) -> HTTPServerRunner:
    global _http_server
    if _http_server is None:
        _http_server = HTTPServerRunner(port)
    return _http_server
