ws_pressure.py# api/ws_pressure.py
# WEBSOCKET — REALTIME PRESSURE BROADCAST
# READ-ONLY, ENGINE SAFE

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import List
import asyncio

router = APIRouter()

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active_connections.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self.active_connections:
            self.active_connections.remove(ws)

    async def broadcast(self, payload: dict):
        for ws in self.active_connections:
            try:
                await ws.send_json(payload)
            except Exception:
                pass

manager = ConnectionManager()

@router.websocket("/ws/pressure")
async def ws_pressure(ws: WebSocket):
    await manager.connect(ws)
    try:
        while True:
            await asyncio.sleep(3600)  # keep alive
    except WebSocketDisconnect:
        manager.disconnect(ws)
