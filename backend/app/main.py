import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.config import load_config
from app.db import create_tables, engine
from app.session import join_human, runners

# Read config.yml at startup so an invalid file stops the backend right away.
config = load_config()


@asynccontextmanager
async def lifespan(app):
    await create_tables()
    yield
    await engine.dispose()


app = FastAPI(title="Human-AI Experiment", lifespan=lifespan)


@app.get("/api/health")
async def health():
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse(status_code=503, content={"status": "error", "database": "unreachable"})
    return {"status": "ok", "database": "ok"}


@app.post("/api/join")
async def join():
    runner, slot = await join_human(config)
    return {"session_id": runner.id, "token": slot.token, "label": slot.label}


@app.websocket("/ws/{session_id}")
async def session_socket(websocket: WebSocket, session_id: int, token: str = ""):
    await websocket.accept()
    runner = runners.get(session_id)
    slot = runner.slot_for_token(token) if runner else None
    if slot is None:
        # Unknown session or a slot that was freed: the client should join again.
        await websocket.close(code=4404)
        return
    try:
        await runner.connect(slot, websocket)
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
            except ValueError:
                msg = None
            await runner.handle_client_message(slot, msg)
    except WebSocketDisconnect:
        pass
    finally:
        await runner.disconnect(slot, websocket)
