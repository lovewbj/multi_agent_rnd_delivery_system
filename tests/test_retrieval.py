from devflow_agents.models import InputDocument
from devflow_agents.retrieval import LocalRetriever


def test_retriever_finds_relevant_chunk():
    retriever = LocalRetriever()
    retriever.add_documents([
        InputDocument(path="prd.md", kind="document", content="灰度策略 权限异常 空数据 失败重试"),
        InputDocument(path="code.py", kind="code", content="class PaymentService: pass"),
    ])
    results = retriever.search("权限异常 灰度", top_k=1)
    assert results
    assert results[0].source == "prd.md"
