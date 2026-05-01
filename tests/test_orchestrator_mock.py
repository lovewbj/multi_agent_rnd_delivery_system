from pathlib import Path

from devflow_agents.orchestrator import DeliveryWorkflowOrchestrator


def test_mock_workflow_runs(tmp_path: Path):
    prd = tmp_path / "prd.md"
    prd.write_text("需求：新增配置聚合接口。需要兼容旧客户端，处理无权限、空数据和下游超时。", encoding="utf-8")
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "service.py").write_text("class ConfigService: pass", encoding="utf-8")

    out = tmp_path / "runs"
    response = DeliveryWorkflowOrchestrator(provider="mock").run(
        input_paths=[str(prd)],
        repo_paths=[str(repo)],
        output_dir=str(out),
    )

    assert response.token_usage.total_tokens > 0
    assert Path(response.final_report_path).exists()
    assert (out / "artifacts" / "01_requirement.json").exists()
