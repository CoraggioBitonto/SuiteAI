from suiteai_mcp.compat import Server as FastMCP
from suiteai_mcp.links import find_links
from suiteai_mcp.runtime import archive, sync


def register(server: FastMCP) -> None:
    @server.tool()
    def orchestrator_status() -> dict[str, str]:
        """Return the orchestrator status. Deletion is never automatic."""
        return {"module": "orchestrator", "status": "ready", "deletion_policy": "user_authorization_required"}

    @server.tool()
    def orchestrator_storage_status() -> dict[str, object]:
        """Synchronize official records and report the local archive status."""
        result = sync.ensure(["determinations", "liquidations", "council_deliberations", "executive_deliberations"])
        return {
            "backend": "local_archive",
            "status": "ok" if not result["errors"] else "partial",
            "sync": result,
            "deletion_policy": "user_authorization_required",
        }

    @server.tool()
    def orchestrator_deletion_candidates(older_than_days: int = 90, limit: int = 100) -> dict[str, object]:
        """List old files that may be deleted after explicit user authorization.

        This tool is read-only. It never removes or changes files.
        """
        return {"status": "not_implemented", "candidates": [], "count": 0, "requires_authorization": True}

    @server.tool()
    def acts_links(document_ids: list[int]) -> dict[str, object]:
        """Find links among archived acts (deliberations, determinations, liquidations, minutes).

        Pass the ids returned by the search tools. Strong links (explicit citation with type, number
        and year, or the same CIG or CUP) group acts into cases; weak links (same budget chapter,
        citation without year, citation of general acts such as budget, DUP or regulations) are only
        reported. Acts cited but not in the list are listed in cited_but_missing. Rules on the text
        only: every link carries its evidence and must be checked on the original act.
        """
        ids = list(dict.fromkeys(document_ids))
        if not 2 <= len(ids) <= 300:
            raise ValueError("document_ids: from 2 to 300 ids")
        documents, not_found = [], []
        for document_id in ids:
            try:
                documents.append(archive.get(document_id))
            except ValueError:
                not_found.append(document_id)
        result = find_links(documents)
        result["not_found"] = not_found
        return result
