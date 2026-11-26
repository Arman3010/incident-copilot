# AI Incident Triage Copilot (SRE/DevOps)

GenAI assistant that turns raw logs and monitoring alerts into a grounded incident summary:
severity, probable cause and remediation steps, each cited from your runbooks.

## Architecture
```
logs / alerts --> logproc (filter, normalise, dedupe) --> retriever (TF-IDF or FAISS+Ollama embeddings)
   --> score < MIN_SCORE? --> "insufficient_data" (no guessing)
   --> LLM (Ollama, JSON) --> guardrails (must cite retrieved runbooks) --> response
                                   '--> on any failure: extractive answer straight from the runbook
```

## Run
```bash
pip install -r requirements.txt
LLM_BACKEND=none uvicorn app.main:app --reload      # works with no model
# with a local LLM:
ollama pull llama3.2:3b && uvicorn app.main:app     # falls back automatically if Ollama is down
# or everything in Docker:
docker compose up --build
docker compose exec ollama ollama pull llama3.2:3b
```
Docs at http://localhost:8000/docs

```bash
curl -X POST localhost:8000/triage -H 'content-type: application/json' \
  -d '{"service":"payments","logs":"ERROR killed: out of memory\nOOMKilled exit code 137"}'
```
Endpoints: `POST /triage`, `POST /webhook/alert` (Alertmanager-style), `GET /metrics`, `GET /health`.

## Evaluate
`LLM_BACKEND=none python eval/run_eval.py` prints top-1/top-3 retrieval accuracy and latency on `data/incidents.json`.
Switch backends with `RETRIEVER_BACKEND=faiss` (needs `ollama pull nomic-embed-text`) and compare.
Add your own incidents and runbooks; CI fails if accuracy drops below 80%.

## Tests and CI
`pytest -q` (API, guardrails, LLM failure fallbacks). GitHub Actions runs tests, the accuracy gate and the Docker build.

## Confidence threshold calibration and FAISS cache

The retriever uses backend-specific confidence cutoffs. Configure them with `MIN_SCORE_TFIDF` and `MIN_SCORE_FAISS`; legacy `MIN_SCORE` remains a fallback for both. Calibrate on a separate validation file containing both runbook IDs and `"expected": "none"` labels:

```powershell
$env:LLM_BACKEND = "none"
$env:RETRIEVER_BACKEND = "tfidf"
python eval/sweep_thresholds.py data/validation_incidents.json
```

Repeat with `RETRIEVER_BACKEND=faiss`, then set the chosen per-backend threshold in the app environment. Keep the final benchmark separate and unchanged for reporting. FAISS chunk embeddings are cached under `.cache/runbook_embeddings.json`; cache entries are keyed by runbook text, Ollama URL, and embedding model, so edited runbook chunks are re-embedded while unchanged chunks are reused.
