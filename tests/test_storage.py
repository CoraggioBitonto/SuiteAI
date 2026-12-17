from suiteai_mcp.storage import Archive


def add(archive, n, category, act_date):
    archive.upsert({"url": f"https://example.org/{n}", "category": category, "title": f"Atto {n}",
                    "act_number": str(n), "act_date": act_date, "subject": "", "local_path": None,
                    "sha256": None, "text": "", "attachments": []})


def test_category_filter_is_applied_before_limit(tmp_path):
    archive = Archive(tmp_path)
    for n in range(10):
        add(archive, n, "determinations", "17/12/2026")
    add(archive, 100, "executive_deliberations", "10/12/2026")
    add(archive, 101, "council_deliberations", "15/12/2026")
    rows = archive.search(category=["council_deliberations", "executive_deliberations"], limit=5)
    assert [r["act_number"] for r in rows] == ["101", "100"]


def test_results_are_ordered_by_real_date(tmp_path):
    archive = Archive(tmp_path)
    add(archive, 1, "determinations", "17/11/2026")
    add(archive, 2, "determinations", "01/12/2026")
    add(archive, 3, "determinations", "31/12/2025")
    rows = archive.search(category="determinations", limit=10)
    assert [r["act_date"] for r in rows] == ["01/12/2026", "17/11/2026", "31/12/2025"]


def test_data_dir_placeholder_falls_back_to_documents(monkeypatch, tmp_path, capsys):
    from suiteai_mcp import storage
    monkeypatch.setattr(storage.Path, "home", classmethod(lambda cls: tmp_path))
    for value in ("${DOCUMENTS}/SuiteAI", "${user_config.data_dir}", "", "   "):
        monkeypatch.setenv("SUITEAI_DATA_DIR", value)
        assert storage.configured_data_dir() == tmp_path / "Documents" / "SuiteAI"
    assert "not a usable path" in capsys.readouterr().err
    root = storage.data_root()
    assert root == (tmp_path / "Documents" / "SuiteAI").resolve()
    assert (root / "documents").is_dir()


def test_data_dir_explicit_and_unset(monkeypatch, tmp_path):
    from suiteai_mcp import storage
    monkeypatch.setenv("SUITEAI_DATA_DIR", str(tmp_path / "dati"))
    assert storage.configured_data_dir() == tmp_path / "dati"
    monkeypatch.delenv("SUITEAI_DATA_DIR")
    assert storage.configured_data_dir() == storage.Path(".suiteai-data")
