from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.config import load_config
from app.db import create_tables, engine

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
