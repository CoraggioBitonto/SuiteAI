"""Entry point of the Claude Desktop extension: SuiteAI over stdio."""
from suiteai_mcp.app import main

if __name__ == "__main__":
    main(["--stdio"])
