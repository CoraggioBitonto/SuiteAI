from suiteai_mcp.compat import Server as FastMCP
from suiteai_mcp.runtime import sync


def register(server: FastMCP) -> None:
    @server.tool()
    def orchestrator_status() -> dict[str, str]:
        """Return the orchestrator status. Deletion is never automatic."""
        return {"module": "orchestrator", "status": "ready", "deletion_policy": "user_authorization_required"}

    @server.tool()
    def orchestrator_storage_status() -> dict[str, object]:
        """Synchronize official records and report the local archive status."""
        result = sync.ensure(["determinations", "council_deliberations", "executive_deliberations"])
        return {
            "backend": "oracle_local_archive",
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
