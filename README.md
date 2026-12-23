# AdPilot AI 🚀

An LLM agent for D2C advertising: **generate ad creative variants** from a
product brief, and **ask questions about ad performance in plain English**
(NL-to-SQL over campaign data). Built with Python + FastAPI.

![Python](https://img.shields.io/badge/Python-3.11+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-green)

## What it does

| Endpoint | What happens |
|---|---|
| `POST /generate-ads` | Product brief → 4 ad variants (problem, social proof, curiosity, comparison), each with hook, primary text, headline, CTA and an image-generation prompt |
| `POST /ask` | "Which ads have the best ROAS?" → safe, parameterised SQL → ranked results |
| `POST /agent` | One chat box; the agent classifies intent, picks a tool, and returns a trace of its decision |
| `GET /` | Demo UI |

## Architecture

```
app/
  llm.py        Provider abstraction: Gemini / OpenAI / offline mock
  ads.py        Ad variant generation (LLM or template fallback)
  analytics.py  NL-to-SQL with read-only query templates + SQL guard
  agent.py      Tool-calling agent with decision trace
  main.py       FastAPI app
static/         Demo UI (single page)
tests/          Core logic tests (no API key needed)
```

Key design decisions:

- **Provider-agnostic LLM layer.** Set `GEMINI_API_KEY` or `OPENAI_API_KEY`
  and the same code paths use a live model. With no key, a deterministic
  mock keeps the demo and tests runnable offline.
- **Safe NL-to-SQL.** Questions map to parameterised, read-only query
  templates; a validator rejects anything that isn't a single `SELECT`.
  The model never executes arbitrary SQL.
- **Agent trace.** Every `/agent` response includes which tool was chosen
  and why — essential for debugging agent behaviour.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
# open http://127.0.0.1:8000  (demo UI)  or  /docs (API)
```

Optional live LLM:

```bash
export GEMINI_API_KEY=your_key_here   # or OPENAI_API_KEY
uvicorn app.main:app --reload
```

## Try it

```bash
curl -X POST localhost:8000/generate-ads -H 'Content-Type: application/json' \
  -d '{"product":"Protein Bar","audience":"gym beginners","benefit":"20g protein","price":"₹99"}'

curl -X POST localhost:8000/ask -H 'Content-Type: application/json' \
  -d '{"question":"Which creative angle converts best?"}'

curl -X POST localhost:8000/agent -H 'Content-Type: application/json' \
  -d '{"message":"Create ads for a protein bar for gym beginners"}'
```

## Tests

```bash
pip install pytest
pytest -q
```

## Roadmap

- [ ] Real Meta/Google Ads API ingestion instead of seed data
- [ ] Image generation from the `image_prompt` field
- [ ] RAG over past winning ads to ground new creative
- [ ] Evaluation set for NL-to-SQL intent routing

## Author

Moavia Siddiqui — B.Tech CSE, M.H. Saboo Siddik College of Engineering (2027)
