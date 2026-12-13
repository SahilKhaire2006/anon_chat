from collections import deque
from datetime import datetime, timezone
import json
import os
import secrets
from typing import Dict

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

MAX_MESSAGE_LENGTH = 1000
MAX_HISTORY = int(os.getenv("MAX_HISTORY", "50"))


def _utc_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


class ConnectionManager:
    """Manages active anonymous WebSocket connections and message broadcasts."""

    def __init__(self, max_history: int = MAX_HISTORY) -> None:
        self.active_connections: Dict[WebSocket, str] = {}
        self.history: deque[dict] = deque(maxlen=max_history)

    def _generate_handle(self) -> str:
        existing = set(self.active_connections.values())
        for _ in range(20):
            candidate = f"Anon-{secrets.token_hex(2).upper()}"
            if candidate not in existing:
                return candidate
        return f"Anon-{secrets.token_hex(3).upper()}"

    async def connect(self, websocket: WebSocket) -> str:
        await websocket.accept()
        handle = self._generate_handle()
        self.active_connections[websocket] = handle

        await websocket.send_json(
            {
                "type": "welcome",
                "user": handle,
                "online": len(self.active_connections),
                "history": list(self.history),
                "timestamp": _utc_timestamp(),
            }
        )

        await self._broadcast(
            {
                "type": "system",
                "text": f"{handle} joined the chat.",
                "online": len(self.active_connections),
                "timestamp": _utc_timestamp(),
            }
        )
        return handle

    async def disconnect(self, websocket: WebSocket) -> None:
        handle = self.active_connections.pop(websocket, None)
        if handle is not None:
            await self._broadcast(
                {
                    "type": "system",
                    "text": f"{handle} left the chat.",
                    "online": len(self.active_connections),
                    "timestamp": _utc_timestamp(),
                }
            )

    async def broadcast_message(self, websocket: WebSocket, raw_text: str) -> None:
        sender = self.active_connections.get(websocket)
        if sender is None:
            return

        cleaned = raw_text.strip()
        if not cleaned:
            return
        if len(cleaned) > MAX_MESSAGE_LENGTH:
            cleaned = cleaned[:MAX_MESSAGE_LENGTH]

        payload = {
            "type": "message",
            "user": sender,
            "text": cleaned,
            "timestamp": _utc_timestamp(),
        }
        self.history.append(payload)
        await self._broadcast(payload)

    async def _broadcast(self, payload: dict) -> None:
        stale_sockets = []
        for connection in list(self.active_connections.keys()):
            try:
                await connection.send_json(payload)
            except Exception:
                stale_sockets.append(connection)

        for stale in stale_sockets:
            self.active_connections.pop(stale, None)


cors_origins_raw = os.getenv("CORS_ORIGINS", "*")
cors_origins = [origin.strip() for origin in cors_origins_raw.split(",") if origin.strip()]

app = FastAPI(title="Anonymous Group Chat API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins or ["*"],
    allow_credentials=False,
    allow_methods=["GET", "OPTIONS"],
    allow_headers=["*"],
)

manager = ConnectionManager()


@app.get("/")
async def root() -> dict:
    return {
        "service": "anon-group-chat",
        "status": "running",
        "ws_endpoint": "/ws",
    }


@app.get("/health")
async def health() -> dict:
    return {
        "status": "ok",
        "online": len(manager.active_connections),
    }


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    await manager.connect(websocket)
    try:
        while True:
            raw_data = await websocket.receive_text()
            text = raw_data
            try:
                parsed = json.loads(raw_data)
                if isinstance(parsed, dict) and "text" in parsed:
                    text = str(parsed["text"])
            except json.JSONDecodeError:
                pass

            await manager.broadcast_message(websocket, text)
    except WebSocketDisconnect:
        await manager.disconnect(websocket)
