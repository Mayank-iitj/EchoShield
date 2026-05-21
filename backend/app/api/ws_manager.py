from fastapi import WebSocket
from typing import List, Dict

class ConnectionManager:
    """
    Manages active WebSocket connections and handles broadcasting to specific roles.
    """
    def __init__(self):
        # connections: { device_id: [websocket1, websocket2, ...] }
        self.active_connections: Dict[str, List[WebSocket]] = {}
        # dashboard_connections: [websocket1, websocket2, ...]
        self.dashboard_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket, device_id: str):
        await websocket.accept()
        if device_id == "WEB_DASHBOARD":
            self.dashboard_connections.append(websocket)
        else:
            if device_id not in self.active_connections:
                self.active_connections[device_id] = []
            self.active_connections[device_id].append(websocket)

    def disconnect(self, websocket: WebSocket, device_id: str):
        if device_id == "WEB_DASHBOARD":
            if websocket in self.dashboard_connections:
                self.dashboard_connections.remove(websocket)
        elif device_id in self.active_connections:
            if websocket in self.active_connections[device_id]:
                self.active_connections[device_id].remove(websocket)
            if not self.active_connections[device_id]:
                del self.active_connections[device_id]

    async def send_personal_message(self, message: dict, websocket: WebSocket):
        await websocket.send_json(message)

    async def broadcast_to_dashboards(self, message: dict):
        """
        Broadcasts a message to all connected WEB_DASHBOARD clients.
        """
        for connection in self.dashboard_connections:
            try:
                await connection.send_json(message)
            except Exception:
                # Handle stale connections
                pass

manager = ConnectionManager()
