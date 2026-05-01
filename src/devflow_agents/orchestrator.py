from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .agents import ArchitectureAgent, ImplementationAgent, RequirementAgent, ReviewAgent, TestingAgent
from .config import get_settings
from .llm import build_llm_provider
from .models import InputDocument, RunResponse, WorkflowState, safe_read_text
from .retrieval import LocalRetriever
from .token_meter import TokenMeter


class DeliveryWorkflowOrchestrator:
    """Coordinates retrieval, five agents, token accounting, and artifact generation."""

    def __init__(self, provider: str = "mock") -> None:
        self.settings = get_settings()
        self.llm = build_llm_provider(self.settings, provider=provider)
        self.token_meter = TokenMeter(model=self.settings.llm_model)
        self.retriever = LocalRetriever()
        self.agents = [
            RequirementAgent(self.llm, self.token_meter, self.settings.max_agent_reflections),
            ArchitectureAgent(self.llm, self.token_meter, self.settings.max_agent_reflections),
            ImplementationAgent(self.llm, self.token_meter, self.settings.max_agent_reflections),
            TestingAgent(self.llm, self.token_meter, self.settings.max_agent_reflections),
            ReviewAgent(self.llm, self.token_meter, self.settings.max_agent_reflections),
        ]

    def run(
        self,
        *,
        input_paths: list[str],
        repo_paths: list[str] | None = None,
        output_dir: str = "runs/default",
        goal: str | None = None,
    ) -> RunResponse:
        repo_paths = repo_paths or []
        output = Path(output_dir)
        artifacts = output / "artifacts"
        artifacts.mkdir(parents=True, exist_ok=True)

        docs: list[InputDocument] = []
        for path in input_paths:
            docs.append(InputDocument(path=path, kind="document", content=safe_read_text(path)))
        self.retriever.add_documents(docs)
        repo_docs = self.retriever.ingest_paths(repo_paths, kind="repo") if repo_paths else []

        state = WorkflowState(
            goal=goal or "Generate delivery artifacts from requirement to PR pre-review",
            inputs=docs + repo_docs[:20],
            repo_roots=repo_paths,
        )

        for agent in self.agents:
            combined_query = self._agent_query(agent.retrieval_query, state)
            state.retrieved_context[agent.agent_name] = self.retriever.search(combined_query, top_k=10)
            result = agent.run(state)
            state.add_result(result)
            self._write_json(artifacts / f"{len(state.agent_results):02d}_{agent.agent_name}.json", result.model_dump(mode="json"))

        state.completed_at = datetime.now(timezone.utc)
        self._write_json(output / "workflow_state.json", state.artifact_payload())
        final_report_path = output / "final_report.md"
        final_report_path.write_text(self.render_report(state), encoding="utf-8")

        blockers = [blocker for result in state.agent_results.values() for blocker in result.blockers]
        return RunResponse(
            request_id=state.request_id,
            output_dir=str(output),
            final_report_path=str(final_report_path),
            token_usage=state.token_usage,
            blockers=blockers,
        )

    @staticmethod
    def _agent_query(base: str, state: WorkflowState) -> str:
        upstream_text = " ".join([r.summary + " " + " ".join(r.uncertainties + r.blockers) for r in state.agent_results.values()])
        return f"{base} {upstream_text}".strip()

    @staticmethod
    def _write_json(path: Path, payload: dict) -> None:
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    @staticmethod
    def render_report(state: WorkflowState) -> str:
        lines: list[str] = []
        lines.append("# 多 Agent 研发交付报告\n")
        lines.append(f"- Request ID: `{state.request_id}`")
        lines.append(f"- Goal: {state.goal}")
        lines.append(f"- Total tokens: {state.token_usage.total_tokens}")
        lines.append(f"- Prompt tokens: {state.token_usage.prompt_tokens}")
        lines.append(f"- Completion tokens: {state.token_usage.completion_tokens}\n")

        for result in state.agent_results.values():
            lines.append(f"## {result.title}\n")
            lines.append(f"**Summary:** {result.summary}\n")
            if result.observations:
                lines.append("### Observations")
                lines.extend([f"- {item}" for item in result.observations])
                lines.append("")
            if result.blockers:
                lines.append("### Blockers")
                lines.extend([f"- {item}" for item in result.blockers])
                lines.append("")
            if result.uncertainties:
                lines.append("### Uncertainties")
                lines.extend([f"- {item}" for item in result.uncertainties])
                lines.append("")
            if result.output:
                lines.append("### Structured Output")
                lines.append("```json")
                lines.append(json.dumps(result.output, ensure_ascii=False, indent=2))
                lines.append("```\n")
            lines.append(
                f"_Token usage: prompt={result.token_usage.prompt_tokens}, "
                f"completion={result.token_usage.completion_tokens}, "
                f"total={result.token_usage.total_tokens}_\n"
            )
        return "\n".join(lines)
