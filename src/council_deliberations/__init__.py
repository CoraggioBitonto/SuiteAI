from suiteai_mcp.compat import Server as FastMCP
from suiteai_mcp.runtime import archive, sync
from suiteai_mcp.analysis import analyze


def register(server: FastMCP) -> None:
    @server.tool()
    def deliberations_analyze(document_id: int) -> dict:
        """Extract structured operation and motivation candidates from an indexed act."""
        return analyze(archive.get(document_id))

    @server.tool()
    def deliberations_status() -> dict[str, str]:
        """Describe the deliberations and council decisions module."""
        return {"module": "council_deliberations", "source": "Comune di Bitonto - archivio atti"}

    @server.tool()
    def deliberations_search(query: str, limit: int = 20) -> dict[str, object]:
        """Synchronize and search Giunta and Consiglio deliberations."""
        sync_result = sync.ensure(["council_deliberations", "executive_deliberations"])
        rows = archive.search(query, category=["council_deliberations", "executive_deliberations"], limit=limit)
        return {"sync": sync_result, "results": rows, "count": len(rows)}
