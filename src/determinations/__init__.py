from suiteai_mcp.compat import Server as FastMCP
from suiteai_mcp.runtime import archive, sync
from suiteai_mcp.analysis import analyze


def register(server: FastMCP) -> None:
    @server.tool()
    def determinations_analyze(document_id: int) -> dict:
        """Extract beneficiary, amount and motivation candidates with page evidence."""
        return analyze(archive.get(document_id))

    @server.tool()
    def determinations_status() -> dict[str, str]:
        """Describe the determinations transparency module."""
        return {"module": "determinations", "source": "Comune di Bitonto - archivio atti"}

    @server.tool()
    def determinations_search(query: str = "", limit: int = 20) -> dict[str, object]:
        """Synchronize and search official administrative determinations."""
        sync_result = sync.ensure(["determinations"])
        rows = archive.search(query, category="determinations", limit=limit)
        return {"sync": sync_result, "results": rows, "count": len(rows)}
