from suiteai_mcp.compat import Server as FastMCP
from suiteai_mcp.runtime import archive, sync
from suiteai_mcp.analysis import analyze


def register(server: FastMCP) -> None:
    @server.tool()
    def liquidations_status() -> dict[str, str]:
        """Describe the liquidations transparency module."""
        return {"module": "liquidations", "source": "Comune di Bitonto - archivio atti"}

    @server.tool()
    def liquidations_search(query: str = "", limit: int = 20) -> dict[str, object]:
        """Synchronize and search the acts of liquidation (their own register, distinct from determinations)."""
        sync_result = sync.ensure(["liquidations"])
        rows = archive.search(query, category="liquidations", limit=limit)
        results = [analyze(row) for row in rows]
        return {"sync": sync_result, "results": results, "count": len(results),
                "coverage": "Bounded search; classification is provisional and includes non-confirmed matches."}

    @server.tool()
    def liquidations_analyze(document_id: int) -> dict:
        """Classify an indexed act and distinguish future liquidation from operative candidates."""
        return analyze(archive.get(document_id))
