from __future__ import annotations

from fastapi import FastAPI, HTTPException

from .models import RunRequest, RunResponse
from .orchestrator import DeliveryWorkflowOrchestrator

app = FastAPI(title="DevFlow Agents", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/runs", response_model=RunResponse)
def create_run(request: RunRequest) -> RunResponse:
    try:
        orchestrator = DeliveryWorkflowOrchestrator(provider=request.provider)
        return orchestrator.run(
            input_paths=request.inputs,
            repo_paths=request.repos,
            output_dir=request.output_dir,
            goal=request.goal,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
