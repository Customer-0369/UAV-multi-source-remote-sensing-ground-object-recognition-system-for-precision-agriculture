"""
WebSocket服务 - 实时推送处理进度
"""
from fastapi import WebSocket, WebSocketDisconnect, Depends
from typing import Dict, Set
import json
import asyncio
from ..core.security import get_current_user_ws

class ConnectionManager:
    """WebSocket连接管理器"""

    def __init__(self):
        # 存储活跃连接: {user_id: Set[WebSocket]}
        self.active_connections: Dict[str, Set[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, user_id: str):
        """建立连接"""
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()
        self.active_connections[user_id].add(websocket)
        print(f"✅ WebSocket连接建立: user={user_id}, 总连接数={len(self.active_connections[user_id])}")

    def disconnect(self, websocket: WebSocket, user_id: str):
        """断开连接"""
        if user_id in self.active_connections:
            self.active_connections[user_id].discard(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
        print(f"❌ WebSocket连接断开: user={user_id}")

    async def send_personal_message(self, message: dict, user_id: str):
        """发送个人消息"""
        if user_id in self.active_connections:
            disconnected = set()
            for connection in self.active_connections[user_id]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    print(f"⚠️ 发送消息失败: {e}")
                    disconnected.add(connection)

            # 清理断开的连接
            for conn in disconnected:
                self.active_connections[user_id].discard(conn)

    async def broadcast(self, message: dict):
        """广播消息给所有用户"""
        for user_id in list(self.active_connections.keys()):
            await self.send_personal_message(message, user_id)

    async def send_task_progress(self, task_id: str, progress_data: dict, user_id: str):
        """发送任务进度更新"""
        message = {
            "type": "task_progress",
            "task_id": task_id,
            "data": progress_data
        }
        await self.send_personal_message(message, user_id)

    async def send_task_complete(self, task_id: str, result_data: dict, user_id: str):
        """发送任务完成通知"""
        message = {
            "type": "task_complete",
            "task_id": task_id,
            "data": result_data
        }
        await self.send_personal_message(message, user_id)

    async def send_task_error(self, task_id: str, error_message: str, user_id: str):
        """发送任务错误通知"""
        message = {
            "type": "task_error",
            "task_id": task_id,
            "error": error_message
        }
        await self.send_personal_message(message, user_id)


# 全局连接管理器
manager = ConnectionManager()
