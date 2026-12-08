from fastapi import FastAPI

app = FastAPI(title="Human-AI Experiment")


@app.get("/api/health")
def health():
    return {"status": "ok"}
