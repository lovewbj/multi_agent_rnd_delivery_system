from .base import BaseAgent


class ImplementationAgent(BaseAgent):
    agent_name = "implementation"
    title = "实现 Agent"
    retrieval_query = "代码 实现 service controller repository config migration 接口说明"
