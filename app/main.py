"""AdPilot AI — FastAPI entrypoint.

Run:  uvicorn app.main:app --reload
Then open http://127.0.0.1:8000 for the demo UI, /docs for the API.
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

from . import ads, agent, analytics, llm

app = FastAPI(title="AdPilot AI", version="1.0.0")
STATIC = Path(__file__).resolve().parent.parent / "static"


class AdBrief(BaseModel):
    product: str
    audience: str
    benefit: str
    price: str = ""


class Question(BaseModel):
    question: str


class Chat(BaseModel):
    message: str


@app.get("/")
def home():
    return FileResponse(STATIC / "index.html")


@app.get("/health")
def health():
    return {"status": "ok", "llm_provider": llm.provider_name()}


@app.post("/generate-ads")
def generate_ads(brief: AdBrief):
    return ads.generate_ads(brief.product, brief.audience, brief.benefit, brief.price)


@app.post("/ask")
def ask(q: Question):
    return analytics.ask(q.question)


@app.post("/agent")
def run_agent(chat: Chat):
    return agent.run(chat.message)
