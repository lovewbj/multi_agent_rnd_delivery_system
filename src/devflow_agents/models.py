from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


AgentName = Literal["requirement", "architecture", "implementation", "testing", "review"]


class InputDocument(BaseModel):
    path: str
    kind: str = "document"
    content: str


class RetrievedChunk(BaseModel):
    source: str
    kind: str
    chunk_id: str
    score: float
    content: str


class TokenUsage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0

    def add(self, other: "TokenUsage") -> None:
        self.prompt_tokens += other.prompt_tokens
        self.completion_tokens += other.completion_tokens
        self.total_tokens += other.total_tokens


class AgentResult(BaseModel):
    agent: AgentName
    title: str
    summary: str
    observations: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)
    blockers: list[str] = Field(default_factory=list)
    output: dict[str, Any] = Field(default_factory=dict)
    self_check: list[str] = Field(default_factory=list)
    token_usage: TokenUsage = Field(default_factory=TokenUsage)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class WorkflowState(BaseModel):
    request_id: str = Field(default_factory=lambda: str(uuid4()))
    goal: str = "Generate delivery plan from product requirement to review report"
    inputs: list[InputDocument] = Field(default_factory=list)
    repo_roots: list[str] = Field(default_factory=list)
    retrieved_context: dict[str, list[RetrievedChunk]] = Field(default_factory=dict)
    agent_results: dict[AgentName, AgentResult] = Field(default_factory=dict)
    token_usage: TokenUsage = Field(default_factory=TokenUsage)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: datetime | None = None

    def add_result(self, result: AgentResult) -> None:
        self.agent_results[result.agent] = result
        self.token_usage.add(result.token_usage)

    def artifact_payload(self) -> dict[str, Any]:
        return self.model_dump(mode="json")


class RunRequest(BaseModel):
    inputs: list[str]
    repos: list[str] = Field(default_factory=list)
    provider: Literal["mock", "openai_compatible"] = "mock"
    output_dir: str = "runs/api-run"
    goal: str | None = None


class RunResponse(BaseModel):
    request_id: str
    output_dir: str
    final_report_path: str
    token_usage: TokenUsage
    blockers: list[str]


def safe_read_text(path: str | Path, max_chars: int | None = None) -> str:
    p = Path(path)
    text = p.read_text(encoding="utf-8", errors="ignore")
    if max_chars is not None and len(text) > max_chars:
        return text[:max_chars] + "\n...[truncated]"
    return text
