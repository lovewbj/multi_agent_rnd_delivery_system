from .base import BaseAgent


class TestingAgent(BaseAgent):
    agent_name = "testing"
    title = "测试 Agent"
    retrieval_query = "测试 单元测试 接口测试 边界 case 权限异常 空数据 并发 失败重试"
