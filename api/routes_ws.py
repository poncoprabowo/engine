# api/routes_ws.py
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import List
import json
import asyncio

router = APIRouter()


class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        print(f"✅ WebSocket connected. Total: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        print(f"❌ WebSocket disconnected. Total: {len(self.active_connections)}")

    async def send_personal_message(self, message: dict, websocket: WebSocket):
        try:
            await websocket.send_json(message)
        except Exception as e:
            print(f"⚠️ Send personal message error: {e}")
            self.disconnect(websocket)

    async def broadcast(self, message: dict):
        """
        Broadcast message ke semua connected clients
        """
        if not self.active_connections:
            print("⚠️ No active WebSocket connections to broadcast")
            return

        disconnected = []
        
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                print(f"⚠️ Broadcast error to a client: {e}")
                disconnected.append(connection)
        
        # Hapus koneksi yang error
        for conn in disconnected:
            self.disconnect(conn)
        
        print(f"📢 Broadcasted to {len(self.active_connections)} clients")


# Buat instance manager global
manager = ConnectionManager()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint untuk realtime updates
    """
    await manager.connect(websocket)
    
    try:
        # Kirim welcome message
        await manager.send_personal_message({
            "type": "welcome",
            "message": "Connected to realtime pipeline monitoring",
            "timestamp": "server_time_here"
        }, websocket)
        
        # Keep connection alive
        while True:
            # Tunggu ping dari client atau timeout
            try:
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=30.0  # 30 detik timeout
                )
                
                if data == "ping":
                    await websocket.send_text("pong")
                else:
                    # Handle other messages if needed
                    pass
                    
            except asyncio.TimeoutError:
                # Kirim ping untuk keep alive
                try:
                    await websocket.send_json({"type": "ping"})
                except:
                    break  # Client disconnected
                    
    except WebSocketDisconnect:
        print("Client disconnected normally")
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        manager.disconnect(websocket)


@router.get("/ws/status")
async def websocket_status():
    """
    Check WebSocket connection status
    """
    return {
        "active_connections": len(manager.active_connections),
        "status": "running"
    }