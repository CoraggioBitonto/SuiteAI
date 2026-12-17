import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from suiteai_mcp.app import create_server


def test_unified_server_registers_all_modules():
    tools = create_server()._tool_manager._tools
    assert {
        "health",
        "orchestrator_status",
        "deliberations_status",
        "transcripts_status",
        "liquidations_status",
        "determinations_status",
    } <= tools.keys()


def test_http_settings_default_to_localhost(monkeypatch):
    from suiteai_mcp.compat import http_settings
    monkeypatch.delenv("SUITEAI_HOST", raising=False)
    monkeypatch.delenv("SUITEAI_PORT", raising=False)
    assert http_settings() == ("127.0.0.1", 8000)


def test_http_settings_from_environment(monkeypatch):
    from suiteai_mcp.compat import MCP_V2, http_settings
    monkeypatch.setenv("SUITEAI_HOST", "0.0.0.0")
    monkeypatch.setenv("SUITEAI_PORT", "8080")
    assert http_settings() == ("0.0.0.0", 8080)
    if not MCP_V2:  # mcp 1.x takes the address when the server is created
        settings = create_server().settings
        assert (settings.host, settings.port) == ("0.0.0.0", 8080)


def test_transport_choice(monkeypatch):
    from suiteai_mcp.app import use_stdio
    monkeypatch.delenv("SUITEAI_TRANSPORT", raising=False)
    assert use_stdio([]) is False
    assert use_stdio(["--stdio"]) is True
    monkeypatch.setenv("SUITEAI_TRANSPORT", "stdio")
    assert use_stdio([]) is True
