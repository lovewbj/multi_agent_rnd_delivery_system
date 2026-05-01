from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import Any

import httpx

from .config import Settings


class LLMProvider(ABC):
    """Minimal chat-completion provider interface."""

    @abstractmethod
    def complete(self, system: str, user: str, *, temperature: float = 0.2) -> str:
        raise NotImplementedError


class OpenAICompatibleProvider(LLMProvider):
    """Provider for OpenAI-compatible Chat Completions APIs."""

    def __init__(self, settings: Settings):
        self.settings = settings
        if not settings.llm_api_key:
            raise ValueError("LLM_API_KEY is required for openai_compatible provider")

    def complete(self, system: str, user: str, *, temperature: float = 0.2) -> str:
        url = self.settings.llm_base_url.rstrip("/") + "/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.settings.llm_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.settings.llm_model,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "response_format": {"type": "json_object"},
        }
        with httpx.Client(timeout=self.settings.request_timeout_seconds) as client:
            response = client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
        return data["choices"][0]["message"]["content"]


class MockLLMProvider(LLMProvider):
    """Deterministic provider for local development and tests."""

    def complete(self, system: str, user: str, *, temperature: float = 0.2) -> str:
        agent = self._extract_agent(user)
        payload = self._payload_for(agent)
        return json.dumps(payload, ensure_ascii=False, indent=2)

    @staticmethod
    def _extract_agent(user: str) -> str:
        marker = "AgentType:"
        if marker in user:
            return user.split(marker, 1)[1].splitlines()[0].strip()
        return "unknown"

    def _payload_for(self, agent: str) -> dict[str, Any]:
        common = {
            "evidence": [
                "从输入文档和代码上下文中抽取到需求、接口、异常路径和历史约束。",
                "下游 Agent 可以继续复核 blockers、uncertainties 和 dependencies。",
            ],
            "dependencies": ["PRD", "历史 issue", "会议纪要", "代码仓库上下文"],
            "uncertainties": ["灰度策略、监控指标和回滚窗口需要业务与研发确认。"],
            "blockers": [],
            "self_check": ["已检查输出是否包含依据、不确定点、风险和下一步动作。"],
        }
        if agent == "requirement":
            return {
                "title": "需求理解结果",
                "summary": "识别出用户路径、核心约束、异常场景和交付风险。",
                "observations": [
                    "需求涉及用户配置读取、权限校验、空数据兜底和失败重试。",
                    "历史资料提示旧版本客户端兼容性是关键风险。",
                ],
                **common,
                "blockers": ["PRD 未明确灰度策略和验收指标。"],
                "output": {
                    "business_goal": "缩短需求从 PRD 到技术方案和开发启动的周期。",
                    "user_paths": ["用户进入功能页", "系统读取配置", "后端校验权限", "返回聚合结果"],
                    "constraints": ["兼容旧客户端", "失败可重试", "敏感字段不可泄漏"],
                    "edge_cases": ["无权限", "空数据", "并发请求", "下游服务超时"],
                    "risks": ["灰度策略缺失", "接口字段变更影响旧版本"],
                },
            }
        if agent == "architecture":
            return {
                "title": "架构规划结果",
                "summary": "给出模块拆分、接口改造、数据变更和优先级。",
                "observations": [
                    "建议采用 adapter 层隔离旧接口，避免直接破坏客户端兼容性。",
                    "数据库变更需要先添加 nullable 字段，再灰度写入。",
                ],
                **common,
                "output": {
                    "modules": [
                        {"name": "api", "change": "新增 v2 聚合接口，保留 v1"},
                        {"name": "service", "change": "增加权限校验和重试策略"},
                        {"name": "storage", "change": "新增 feature_flags 表字段"},
                    ],
                    "api_changes": ["GET /api/v2/config-summary", "POST /api/v2/config-refresh"],
                    "db_changes": ["ALTER TABLE feature_flags ADD COLUMN rollout_strategy JSON NULL"],
                    "priorities": ["兼容性适配", "核心接口实现", "测试补齐", "灰度与监控"],
                },
            }
        if agent == "implementation":
            return {
                "title": "实现草稿",
                "summary": "生成服务层、接口层、配置和迁移脚本草稿。",
                "observations": [
                    "实现应分为读取、校验、聚合、兜底四个步骤。",
                    "迁移脚本需要可重复执行，避免环境差异导致失败。",
                ],
                **common,
                "output": {
                    "files": {
                        "app/api/config_summary.py": "定义 v2 查询接口和错误响应。",
                        "app/services/config_summary_service.py": "聚合配置、权限和降级逻辑。",
                        "migrations/20260501_add_rollout_strategy.sql": "新增灰度策略字段。",
                    },
                    "code_sketch": "class ConfigSummaryService:\n    def get_summary(self, user_id: str) -> dict:\n        # validate permission, load config, apply fallback\n        return {}",
                    "config_changes": ["新增 retry.max_attempts", "新增 rollout.default_strategy"],
                },
            }
        if agent == "testing":
            return {
                "title": "测试计划",
                "summary": "覆盖单元测试、接口测试、边界条件、并发和失败重试。",
                "observations": [
                    "需要覆盖权限异常、空数据、旧客户端字段缺失和下游超时。",
                    "并发测试要验证缓存击穿和重复刷新问题。",
                ],
                **common,
                "output": {
                    "unit_tests": [
                        "test_permission_denied_returns_403",
                        "test_empty_config_returns_default_summary",
                        "test_retry_after_downstream_timeout",
                    ],
                    "api_tests": [
                        "GET /api/v2/config-summary returns stable schema",
                        "old client header receives backward-compatible response",
                    ],
                    "boundary_cases": ["无权限", "空数据", "并发请求", "失败重试", "旧版本客户端"],
                },
            }
        if agent == "review":
            return {
                "title": "PR 预审报告",
                "summary": "从规范、性能、安全、可维护性和回滚方案给出修改建议。",
                "observations": [
                    "接口返回字段需要显式 schema 校验，避免灰度期间字段漂移。",
                    "新增 DB 字段需要配套回滚脚本和监控告警。",
                ],
                **common,
                "output": {
                    "review_items": [
                        {"level": "high", "item": "补充旧客户端兼容测试"},
                        {"level": "high", "item": "明确灰度策略和回滚触发条件"},
                        {"level": "medium", "item": "缓存 key 加入用户权限维度，避免串数据"},
                        {"level": "medium", "item": "迁移脚本增加幂等判断"},
                    ],
                    "rollback_plan": ["关闭 feature flag", "回退路由到 v1", "停止写入新字段", "执行兼容回滚脚本"],
                    "merge_recommendation": "block_until_high_risks_resolved",
                },
            }
        return {
            "title": "Unknown agent output",
            "summary": "No agent matched.",
            "observations": [],
            **common,
            "output": {},
        }


def build_llm_provider(settings: Settings, provider: str | None = None) -> LLMProvider:
    selected = provider or settings.llm_provider
    if selected == "mock":
        return MockLLMProvider()
    if selected == "openai_compatible":
        return OpenAICompatibleProvider(settings)
    raise ValueError(f"Unsupported provider: {selected}")
