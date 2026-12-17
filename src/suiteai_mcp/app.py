from __future__ import annotations

import os
import sys

from .compat import Server as FastMCP, create, run_http, run_stdio

from orchestrator import register as register_orchestrator
from council_deliberations import register as register_deliberations
from council_transcripts import register as register_transcripts
from liquidations import register as register_liquidations
from determinations import register as register_determinations


def create_server() -> FastMCP:
    server = create(
        "SuiteAI",
        instructions=(
            "SuiteAI analizza documenti pubblici del Comune di Bitonto. "
            "Usa sempre le fonti originali e distingui dati, evidenze e valutazioni."
        ),
    )

    @server.tool()
    def health() -> dict[str, str]:
        """Return the server health and version."""
        return {"status": "ok", "service": "suiteai-mcp", "version": os.getenv("APP_VERSION", "dev")}

    register_orchestrator(server)
    register_deliberations(server)
    register_transcripts(server)
    register_liquidations(server)
    register_determinations(server)
    return server


def use_stdio(argv: list[str] | None = None) -> bool:
    """stdio for Claude Desktop (--stdio or SUITEAI_TRANSPORT=stdio), HTTP otherwise."""
    args = sys.argv[1:] if argv is None else argv
    return "--stdio" in args or os.getenv("SUITEAI_TRANSPORT", "").lower() == "stdio"


def main(argv: list[str] | None = None) -> None:
    server = create_server()
    if use_stdio(argv):
        run_stdio(server)
    else:
        run_http(server)


if __name__ == "__main__":
    main()
