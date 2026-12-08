from fastapi import FastAPI

from app.config import load_config

# Read config.yml at startup so an invalid file stops the backend right away.
config = load_config()

app = FastAPI(title="Human-AI Experiment")


@app.get("/api/health")
def health():
    return {"status": "ok"}
