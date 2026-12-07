"""Application FastAPI minimale qui n'expose que le RAG (secours si api/main.py pose problème).

    uvicorn api.rag_main:app --port 8000
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.rag_router import router as rag_router
from rag.generate import RagPipeline


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.rag = RagPipeline()      # embeddings + index + client LLM, créés une fois
    yield


app = FastAPI(title="sentiment-app : RAG seul", lifespan=lifespan)
app.include_router(rag_router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "rag": True}
