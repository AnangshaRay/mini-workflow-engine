
# Mini Agent Workflow Engine

## How to Run
```bash
pip install fastapi uvicorn
uvicorn app.main:app --reload
```

Then open Swagger docs at:
```text
http://127.0.0.1:8000/docs
```

## Supported Features
- Node-based workflow execution
- Shared mutable state (Python dict)
- Conditional branching via simple expressions
- Looping via conditional edges
- In-memory graph + run storage
- **WebSocket log streaming** for workflow runs

## WebSocket Logs (Bonus)
Once you start a run with:
```http
POST /graph/run
```
You get back a `run_id`.

You can then connect a WebSocket client to:
```text
ws://127.0.0.1:8000/ws/logs/{run_id}
```

You will receive:
- All past logs for that run (on connect)
- New logs pushed live as each node executes

## Example Workflow
Code Review Mini-Agent (Option A from the assignment):

1. `extract` – Extract functions from code (dummy implementation)
2. `analyze` – Check complexity using a tool
3. `issues` – Detect basic issues and compute a quality score
4. `suggest` – Suggest improvements
5. Loop until `quality_score >= threshold` (configurable via graph edges)

## Improvements with More Time
- Replace `eval` in conditional edges with a safe expression parser
- Persist graphs and runs in a database (SQLite/Postgres)
- Add authentication for WebSocket + REST APIs
- Support pluggable serialization of state (Pydantic models)
