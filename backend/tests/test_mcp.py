"""Phase 4 integration tests: Real MCP client-server communication over stdio."""

import sys
from pathlib import Path
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from app.database.models import Base
from app.mcp_server.client import MCPHelpdeskClient, MCPUnavailableError
from scripts.seed_database import seed_database


@pytest.fixture
def temp_sqlite_db(tmp_path: Path) -> str:
    """Create and seed a temporary SQLite database for real MCP subprocess tests."""
    db_file = tmp_path / "mcp_test.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine)
    with TestingSession() as db:
        seed_database(db)
    return db_url


@pytest.mark.asyncio
async def test_mcp_client_lists_all_three_tools(temp_sqlite_db: str) -> None:
    """Real MCP client connects over stdio and lists all 3 exposed tools."""
    client = MCPHelpdeskClient(env={"DATABASE_URL": temp_sqlite_db})
    tools = await client.list_tools()
    assert set(tools) >= {
        "get_employee_details",
        "get_leave_balance",
        "get_leave_history",
    }


@pytest.mark.asyncio
async def test_mcp_client_retrieves_authenticated_employee_data(temp_sqlite_db: str) -> None:
    """Real MCP server returns seeded data for authenticated employee E101."""
    client = MCPHelpdeskClient(env={"DATABASE_URL": temp_sqlite_db})

    details = await client.get_employee_details("E101")
    assert "employee" in details
    assert details["employee"]["full_name"] == "Aarav Sharma"
    assert "email" not in details["employee"]

    balance = await client.get_leave_balance("E101")
    assert balance["leave_balance"]["casual_leave_balance"] == 7.0

    history = await client.get_leave_history("E101")
    assert len(history["leave_history"]) == 2


@pytest.mark.asyncio
async def test_mcp_server_blocks_cross_employee_access(temp_sqlite_db: str) -> None:
    """Authenticated E101 requesting E102 is denied by the MCP server."""
    client = MCPHelpdeskClient(env={"DATABASE_URL": temp_sqlite_db})
    result = await client.get_leave_balance(
        authenticated_employee_id="E101",
        requested_employee_id="E102",
    )
    assert result["error"] == "FORBIDDEN"


@pytest.mark.asyncio
async def test_mcp_client_raises_unavailable_on_bad_server() -> None:
    """MCPUnavailableError is raised cleanly when MCP server command fails."""
    client = MCPHelpdeskClient(command="nonexistent_mcp_binary_xyz", args=[])
    with pytest.raises(MCPUnavailableError):
        await client.list_tools()
