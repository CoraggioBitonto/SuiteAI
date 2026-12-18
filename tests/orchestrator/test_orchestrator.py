from suiteai_mcp.app import create_server


def test_project_storage_is_not_faked(monkeypatch):
    import orchestrator
    monkeypatch.setattr(orchestrator.sync, "ensure", lambda categories: {"errors": []})
    server = create_server()
    tool = server._tool_manager._tools["orchestrator_storage_status"]
    result = tool.fn()
    assert result["backend"] == "local_archive"
    assert result["status"] in {"ok", "partial"}
    assert result["deletion_policy"] == "user_authorization_required"


def test_acts_links_tool_reads_the_archive(monkeypatch):
    import orchestrator
    docs = {
        1: {"id": 1, "category": "council_deliberations", "act_number": "47", "act_date": "22/09/2026",
            "subject": "Debito fuori bilancio", "text": "", "url": "u1"},
        2: {"id": 2, "category": "determinations", "act_number": "1345", "act_date": "29/09/2026",
            "subject": "Impegno", "text": "con deliberazione n. 47 del 22.09.2026 il Consiglio Comunale ha riconosciuto",
            "url": "u2"},
    }

    def get(document_id):
        if document_id not in docs:
            raise ValueError("Document not found")
        return docs[document_id]

    monkeypatch.setattr(orchestrator.archive, "get", get)
    tool = create_server()._tool_manager._tools["acts_links"]
    result = tool.fn(document_ids=[1, 2, 2, 99])
    assert [sorted(d["id"] for d in c["documents"]) for c in result["cases"]] == [[1, 2]]
    assert result["not_found"] == [99]
    assert "text" not in result["cases"][0]["documents"][0]
