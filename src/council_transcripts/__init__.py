from suiteai_mcp.compat import Server as FastMCP
from suiteai_mcp.runtime import archive, sync
from suiteai_mcp.analysis import compare


def register(server: FastMCP) -> None:
    @server.tool()
    def transcripts_status() -> dict[str, str]:
        """Describe the council transcript module and its strict source rule."""
        return {"module": "council_transcripts", "source": "Verbale C. C."}

    @server.tool()
    def transcripts_search(query: str, limit: int = 20) -> dict[str, object]:
        """Search only documents explicitly identified as council minutes."""
        sync_result = sync.ensure(["council_transcripts"])
        rows = archive.search(query, category="council_transcripts", limit=limit)
        return {"source_rule": "Verbale C. C.", "sync": sync_result, "results": rows, "count": len(rows)}

    @server.tool()
    def transcripts_compare_act(minutes_id: int, act_id: int, query: str) -> dict:
        """Compare sourced passages from a strict council minute and an indexed act.

        Returns evidence for semantic review, never an automatic contradiction accusation.
        """
        return compare(archive.get(minutes_id), archive.get(act_id), query)
