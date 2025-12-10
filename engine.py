
import uuid
from typing import Dict, Any, Set
import asyncio
from fastapi import WebSocket

from .tools import TOOL_REGISTRY
from .workflows import NODE_REGISTRY

class GraphEngine:
    def __init__(self):
        # graph_id -> {nodes, edges}
        self.graphs: Dict[str, Dict[str, Any]] = {}
        # run_id -> {state, log, status, subscribers}
        self.runs: Dict[str, Dict[str, Any]] = {}

    # -------- Graph definition --------
    def create_graph(self, nodes: Dict[str, str], edges: Dict[str, Any]) -> str:
        graph_id = str(uuid.uuid4())
        self.graphs[graph_id] = {"nodes": nodes, "edges": edges}
        return graph_id

    # -------- Run management --------
    async def run_graph(self, graph_id: str, initial_state: Dict[str, Any]) -> str:
        run_id = str(uuid.uuid4())
        self.runs[run_id] = {
            "state": dict(initial_state),
            "log": [],
            "status": "running",
            "subscribers": set(),  # type: ignore
        }
        # Fire-and-forget execution
        asyncio.create_task(self._execute(graph_id, run_id))
        return run_id

    async def _execute(self, graph_id: str, run_id: str):
        graph = self.graphs[graph_id]
        state = self.runs[run_id]["state"]
        nodes = graph["nodes"]
        edges = graph["edges"]

        # Start from the first defined node
        current = list(nodes.keys())[0] if nodes else None

        await self._log(run_id, f"Starting workflow with node: {current}")

        visited_guard = 0  # simple guard for runaway infinite loops

        while current:
            visited_guard += 1
            if visited_guard > 1000:
                await self._log(run_id, "Aborting: too many steps (possible infinite loop).")
                break

            await self._log(run_id, f"Running node: {current}")

            node_fn = NODE_REGISTRY.get(current)
            if node_fn is None:
                await self._log(run_id, f"Node '{current}' not found in registry. Stopping.")
                break

            # Execute node (sync function that mutates state)
            try:
                node_fn(state, TOOL_REGISTRY)
            except Exception as e:
                await self._log(run_id, f"Error in node '{current}': {e}")
                self.runs[run_id]["status"] = "error"
                return

            # Decide next edge
            edge = edges.get(current)
            if isinstance(edge, dict):
                # Conditional edge: {"condition": "state_expr", "true": "nodeA", "false": "nodeB"}
                condition_expr = edge.get("condition", "True")
                try:
                    cond_value = bool(eval(condition_expr, {}, state))
                except Exception as e:
                    await self._log(run_id, f"Condition eval error at node '{current}': {e}")
                    break
                current = edge["true"] if cond_value else edge["false"]
            else:
                current = edge

            if current in (None, "end"):
                break

        self.runs[run_id]["status"] = "completed"
        await self._log(run_id, "Workflow completed.")

    # -------- Logging & WebSocket helpers --------
    async def _log(self, run_id: str, message: str):
        run = self.runs.get(run_id)
        if not run:
            return
        run["log"].append(message)

        # Push to all active subscribers
        subscribers: Set[WebSocket] = run.get("subscribers", set())
        dead = []
        for ws in subscribers:
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            subscribers.discard(ws)

    def get_run_state(self, run_id: str) -> Dict[str, Any]:
        return self.runs.get(run_id, {})

    # -------- WebSocket registration --------
    async def register_ws(self, run_id: str, websocket: WebSocket):
        await websocket.accept()
        run = self.runs.setdefault(
            run_id,
            {"state": {}, "log": [], "status": "pending", "subscribers": set()},  # type: ignore
        )
        subscribers: Set[WebSocket] = run.setdefault("subscribers", set())  # type: ignore
        subscribers.add(websocket)

        # On connect, replay existing logs
        for line in run.get("log", []):
            await websocket.send_text(line)

    def unregister_ws(self, run_id: str, websocket: WebSocket):
        run = self.runs.get(run_id)
        if not run:
            return
        subscribers: Set[WebSocket] = run.get("subscribers", set())
        if websocket in subscribers:
            subscribers.discard(websocket)
