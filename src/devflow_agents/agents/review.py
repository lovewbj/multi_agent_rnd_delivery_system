from .base import BaseAgent


class ReviewAgent(BaseAgent):
    agent_name = "review"
    title = "评审 Agent"
    retrieval_query = "PR review 代码规范 性能 安全 可维护性 rollback 回滚 监控 风险"
