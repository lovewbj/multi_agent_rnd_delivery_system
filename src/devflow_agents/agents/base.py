from __future__ import annotations

import json
from abc import ABC
from typing import Any

from ..llm import LLMProvider
from ..models import AgentName, AgentResult, WorkflowState
from ..prompts import AGENT_INSTRUCTIONS, SYSTEM_PROMPT
from ..retrieval import format_chunks
from ..token_meter import TokenMeter


class BaseAgent(ABC):
    agent_name: AgentName
    title: str
    retrieval_query: str

    def __init__(self, llm: LLMProvider, token_meter: TokenMeter, max_reflections: int = 1):
        self.llm = llm
        self.token_meter = token_meter
        self.max_reflections = max_reflections

    def run(self, state: WorkflowState) -> AgentResult:
        prompt = self._build_prompt(state)
        completion = self.llm.complete(SYSTEM_PROMPT, prompt)
        payload = self._parse_json(completion)

        for _ in range(max(0, self.max_reflections)):
            if self._looks_complete(payload):
                break
            reflection_prompt = self._build_reflection_prompt(payload)
            reflected = self.llm.complete(SYSTEM_PROMPT, reflection_prompt, temperature=0.1)
            payload = self._merge_payload(payload, self._parse_json(reflected))
            completion += "\n" + reflected

        return AgentResult(
            agent=self.agent_name,
            title=payload.get("title") or self.title,
            summary=payload.get("summary") or "",
            observations=list(payload.get("observations") or []),
            evidence=list(payload.get("evidence") or []),
            dependencies=list(payload.get("dependencies") or []),
            uncertainties=list(payload.get("uncertainties") or []),
            blockers=list(payload.get("blockers") or []),
            output=dict(payload.get("output") or {}),
            self_check=list(payload.get("self_check") or []),
            token_usage=self.token_meter.usage(prompt, completion),
        )

    def _build_prompt(self, state: WorkflowState) -> str:
        upstream = {name: result.model_dump(mode="json") for name, result in state.agent_results.items()}
        chunks = state.retrieved_context.get(self.agent_name, [])
        context = format_chunks(chunks)
        inputs = [{"path": doc.path, "kind": doc.kind, "preview": doc.content[:1200]} for doc in state.inputs[:12]]
        return f"""
AgentType: {self.agent_name}
Goal: {state.goal}

Agent instruction:
{AGENT_INSTRUCTIONS[self.agent_name]}

Input previews:
{json.dumps(inputs, ensure_ascii=False, indent=2)}

Retrieved context:
{context}

Upstream agent results:
{json.dumps(upstream, ensure_ascii=False, indent=2)}

Return strict JSON only.
""".strip()

    def _build_reflection_prompt(self, payload: dict[str, Any]) -> str:
        return f"""
AgentType: {self.agent_name}
You previously produced this JSON:
{json.dumps(payload, ensure_ascii=False, indent=2)}

Check whether it includes observations, evidence, dependencies, uncertainties, blockers, output, and self_check.
If any important field is missing, return a corrected full JSON object.
Return strict JSON only.
""".strip()

    @staticmethod
    def _parse_json(text: str) -> dict[str, Any]:
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            start = text.find("{")
            end = text.rfind("}")
            if start >= 0 and end > start:
                return json.loads(text[start:end + 1])
            raise

    @staticmethod
    def _looks_complete(payload: dict[str, Any]) -> bool:
        required = ["summary", "observations", "evidence", "dependencies", "uncertainties", "output", "self_check"]
        return all(payload.get(key) for key in required)

    @staticmethod
    def _merge_payload(old: dict[str, Any], new: dict[str, Any]) -> dict[str, Any]:
        merged = dict(old)
        for key, value in new.items():
            if value:
                merged[key] = value
        return merged
