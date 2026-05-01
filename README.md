# Multi-Agent R&D Delivery Automation System

这是一个面向研发交付流程的 **多 Agent 自动化协作系统参考实现**，覆盖从 PRD / issue / 会议纪要 / 代码仓库上下文中提取需求，到生成技术方案、实现草稿、测试用例、PR 预审报告的完整链路。

> 说明：这不是你们内部项目的私有代码，而是一个可运行、可扩展、可接入真实模型和真实研发数据源的工程模板。你可以把它接到公司内部的文档库、Issue 系统、Git 仓库和 CI/CD 流程中。

## 核心能力

- 5 个协作 Agent：
  - `RequirementAgent`：需求理解、业务目标、用户路径、约束、风险、阻塞项。
  - `ArchitectureAgent`：模块拆分、接口改造点、DB 变更、兼容性、任务优先级。
  - `ImplementationAgent`：代码草稿、接口说明、配置变更、迁移脚本。
  - `TestingAgent`：单元测试、接口测试、边界 case、失败重试、并发、权限异常。
  - `ReviewAgent`：代码规范、性能、安全、可维护性、回滚方案、具体修改建议。
- 长链推理式编排：每个 Agent 输出依据、依赖、不确定点和阻塞项，下游 Agent 复核补全。
- 本地文档/代码检索：对 PRD、issue、会议纪要、代码文件做分块索引和关键词检索。
- Token 统计：按输入、输出和 Agent 维度统计 token 消耗。
- 支持 Mock 模型和 OpenAI-compatible API。
- 支持 CLI、FastAPI、Docker、pytest。

## 快速开始

```bash
cd multi_agent_rnd_delivery_system
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

使用 Mock 模型跑通完整链路：

```bash
python -m devflow_agents.cli run \
  --input data/sample_prd.md \
  --input data/sample_issue.md \
  --input data/sample_meeting.md \
  --repo data/sample_repo \
  --provider mock \
  --output runs/sample
```

接入真实大模型：

```bash
cp .env.example .env
# 修改 LLM_API_KEY、LLM_MODEL、LLM_BASE_URL
python -m devflow_agents.cli run --input data/sample_prd.md --repo data/sample_repo --provider openai_compatible
```

启动 API：

```bash
uvicorn devflow_agents.api:app --reload --port 8000
```

请求示例：

```bash
curl -X POST http://localhost:8000/runs \
  -H 'Content-Type: application/json' \
  -d '{"inputs":["data/sample_prd.md","data/sample_issue.md"],"repos":["data/sample_repo"],"provider":"mock","output_dir":"runs/api-demo"}'
```

## 产物

每次运行会生成：

```text
runs/sample/
  workflow_state.json
  final_report.md
  artifacts/
    01_requirement.json
    02_architecture.json
    03_implementation.json
    04_testing.json
    05_review.json
```

## 生产化建议

- 把文档源接入 PRD、Issue、会议纪要、事故复盘、历史技术方案。
- 把 `ReviewAgent` 接入 PR pipeline，把报告写回 PR 评论。
- 增加权限控制、数据脱敏、审计日志、模型输出防护和 token 预算。
- 将轻量关键词检索替换为 pgvector / Milvus / Elasticsearch。
- 增加 PR Writer，在评审通过后生成重构 PR。
