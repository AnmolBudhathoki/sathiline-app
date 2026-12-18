from collections import defaultdict
from typing import Dict, Set
from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        self.match_connections: Dict[str, Set[WebSocket]] = defaultdict(set)

    async def connect(self, match_id: str, websocket: WebSocket):
        await websocket.accept()
        self.match_connections[match_id].add(websocket)

    def disconnect(self, match_id: str, websocket: WebSocket):
        conns = self.match_connections.get(match_id)
        if not conns:
            return
        conns.discard(websocket)
        if not conns:
            self.match_connections.pop(match_id, None)

    async def broadcast_to_match(self, match_id: str, message: dict):
        conns = list(self.match_connections.get(match_id, set()))
        dead = []
        for ws in conns:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(match_id, ws)


ws_manager = ConnectionManager()
