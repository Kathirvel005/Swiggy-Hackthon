"""WebSocket connection manager for real-time group cart and order broadcasts."""

import asyncio
from collections import defaultdict
from typing import Any, Dict, Set

from fastapi import WebSocket

from app.core.logging import logger


class GroupWebSocketManager:
    def __init__(self) -> None:
        self._rooms: Dict[str, Set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(self, group_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._rooms[group_id].add(websocket)
        logger.debug("WS connected to group=%s (active=%d)", group_id, len(self._rooms[group_id]))

    async def disconnect(self, group_id: str, websocket: WebSocket) -> None:
        async with self._lock:
            if group_id in self._rooms:
                self._rooms[group_id].discard(websocket)
                if not self._rooms[group_id]:
                    del self._rooms[group_id]

    async def broadcast_group_event(self, group_id: str, payload: Dict[str, Any]) -> None:
        async with self._lock:
            connections = list(self._rooms.get(group_id, ()))

        if not connections:
            return

        stale: list[WebSocket] = []
        for ws in connections:
            try:
                await ws.send_json(payload)
            except Exception:
                stale.append(ws)

        if stale:
            async with self._lock:
                room = self._rooms.get(group_id)
                if room:
                    for ws in stale:
                        room.discard(ws)
                    if not room:
                        del self._rooms[group_id]


ws_manager = GroupWebSocketManager()
