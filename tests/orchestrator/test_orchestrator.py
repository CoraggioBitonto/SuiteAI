from suiteai_mcp.app import create_server


def test_project_storage_is_not_faked(monkeypatch):
    import orchestrator
    monkeypatch.setattr(orchestrator.sync, "ensure", lambda categories: {"errors": []})
    server = create_server()
    tool = server._tool_manager._tools["orchestrator_storage_status"]
    result = tool.fn()
    assert result["backend"] == "oracle_local_archive"
    assert result["status"] in {"ok", "partial"}
    assert result["deletion_policy"] == "user_authorization_required"
