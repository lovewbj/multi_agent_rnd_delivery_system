from .base import BaseAgent


class ArchitectureAgent(BaseAgent):
    agent_name = "architecture"
    title = "架构规划 Agent"
    retrieval_query = "架构 模块 接口 API 数据库 schema 兼容性 迁移 回滚 服务 代码"
