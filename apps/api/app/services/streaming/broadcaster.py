from __future__ import annotations

import asyncio
from typing import Callable, Dict

from fastapi import WebSocket
from starlette.websockets import WebSocketDisconnect


async def stream_json(
    websocket: WebSocket,
    event_factory: Callable[[], Dict[str, object]],
    interval_seconds: float = 1.5,
) -> None:
    await websocket.accept()
    try:
        while True:
            await websocket.send_json(event_factory())
            await asyncio.sleep(interval_seconds)
    except WebSocketDisconnect:
        await websocket.close()

