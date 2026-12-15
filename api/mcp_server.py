"""MCP server: point-in-time SEC figures from the Restated graph.

Run: python api/mcp_server.py   (stdio). Claude Desktop / Code config:
  {"mcpServers": {"restated": {"command": "python", "args": ["<repo>/api/mcp_server.py"]}}}
get_figure reads through the same SelfGraph store as the live API (HydraDB when available, set RESTATED_STORE=sqlite
to force SQLite). what_changed, explain_change and pit_csv read the exported version histories.
"""
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from mcp.server.mcpserver import MCPServer  # noqa: E402

from api import main  # noqa: E402
from restated import pit  # noqa: E402

mcp = MCPServer("restated")


def _company(ticker: str) -> dict:
    return main.company(main.symbol(ticker), date.today())


@mcp.tool()
def get_figure(ticker: str, question: str, known_at: str | None = None) -> dict:
    """Value of a headline figure as known on a date (default today), with the filing it came from and every
    earlier version. Example: ticker="JNJ", question="FY2022 sales", known_at="2023-03-01"."""
    q = main.Question(ticker=ticker, question=question, known_at=date.fromisoformat(known_at) if known_at else None)
    return main.ask(q)


@mcp.tool()
def what_changed(ticker: str, since: str = "", limit: int = 5) -> list[dict]:
    """Later filings that revised core statement figures (above 0.5% and $1M), newest first, with before and
    after values, accessions and the filing's stated cause."""
    return pit.events(_company(ticker), since, limit)


@mcp.tool()
def explain_change(ticker: str, accession: str) -> dict:
    """The revision event for one filing accession: cause label, the filing's own sentence and every changed figure."""
    for e in pit.events(_company(ticker), "", 10_000):
        if e["accession"] == accession:
            return e
    return {"error": "No core revision event for that accession"}


@mcp.tool()
def pit_csv(ticker: str, known_at: str, core_only: bool = True) -> str:
    """CSV of every core figure as known on a date: value, filing, accession and the originally reported value."""
    return pit.to_csv(pit.snapshot(_company(ticker), known_at, core_only))


if __name__ == "__main__":
    mcp.run()
