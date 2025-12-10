
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from typing import Dict, Any
import asyncio

from .engine import GraphEngine

app = FastAPI(title="Mini Workflow Engine")

engine = GraphEngine()

class GraphCreateRequest(BaseModel):
    nodes: Dict[str, str]
    edges: Dict[str, Any]

class GraphRunRequest(BaseModel):
    graph_id: str
    initial_state: Dict[str, Any]

@app.post("/graph/create")
def create_graph(req: GraphCreateRequest):
    graph_id = engine.create_graph(req.nodes, req.edges)
    return {"graph_id": graph_id}

@app.post("/graph/run")
async def run_graph(req: GraphRunRequest):
    """
    Starts a workflow run asynchronously.
    Returns a run_id immediately; logs will stream over WebSocket.
    """
    run_id = await engine.run_graph(req.graph_id, req.initial_state)
    return {"run_id": run_id}

@app.get("/graph/state/{run_id}")
def get_state(run_id: str):
    return engine.get_run_state(run_id)

@app.websocket("/ws/logs/{run_id}")
async def websocket_logs(websocket: WebSocket, run_id: str):
    """
    WebSocket endpoint to stream logs for a given run_id.

    - On connect: sends all past logs for that run.
    - During execution: new log lines are pushed as they are generated.
    """
    await engine.register_ws(run_id, websocket)
    try:
        # Keep connection open while engine pushes messages
        while True:
            await asyncio.sleep(60)
    except WebSocketDisconnect:
        engine.unregister_ws(run_id, websocket)
