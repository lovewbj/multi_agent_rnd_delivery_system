from .base import BaseAgent


class RequirementAgent(BaseAgent):
    agent_name = "requirement"
    title = "需求理解 Agent"
    retrieval_query = "PRD 需求 用户路径 业务目标 约束 风险 issue 会议纪要 灰度 验收"
