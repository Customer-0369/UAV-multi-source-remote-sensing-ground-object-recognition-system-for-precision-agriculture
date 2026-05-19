"""
WebSocket API - 实时进度推送
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from ..core.websocket import manager

router = APIRouter()


@router.websocket("/ws/{user_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    user_id: str,
    token: str = Query(...)
):
    """
    WebSocket连接端点

    Args:
        user_id: 用户ID
        token: 认证token（从查询参数获取）
    """
    # TODO: 验证token
    # 简化处理，实际应该验证token有效性

    await manager.connect(websocket, user_id)

    try:
        while True:
            # 接收客户端消息（心跳包）
            data = await websocket.receive_text()

            # 回复心跳
            if data == "ping":
                await websocket.send_text("pong")

    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)
    except Exception as e:
        print(f"WebSocket错误: {e}")
        manager.disconnect(websocket, user_id)
