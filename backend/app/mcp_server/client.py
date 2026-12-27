"""Real MCP Client connecting to the Helpdesk MCP Server over stdio."""

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.core.auth import create_mcp_auth_token

BACKEND_DIR = str(Path(__file__).resolve().parents[2])


class MCPUnavailableError(RuntimeError):
    """Raised when the MCP server cannot be reached or returns a transport error."""


class MCPHelpdeskClient:
    """Client wrapper for invoking authenticated employee tools via the MCP server."""

    def __init__(
        self,
        command: Optional[str] = None,
        args: Optional[List[str]] = None,
        env: Optional[Dict[str, str]] = None,
    ) -> None:
        self.command = command or sys.executable
        self.args = args if args is not None else ["-m", "app.mcp_server.server"]
        base_env = os.environ.copy()
        base_env["PYTHONPATH"] = BACKEND_DIR
        if env:
            base_env.update(env)
        self.env = base_env

    def _server_params(self) -> StdioServerParameters:
        return StdioServerParameters(
            command=self.command,
            args=self.args,
            env=self.env,
        )

    async def list_tools(self) -> List[str]:
        """Connect to the MCP server and return available tool names."""
        try:
            async with stdio_client(self._server_params()) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    result = await session.list_tools()
                    return [t.name for t in result.tools]
        except Exception as exc:
            raise MCPUnavailableError(f"Failed to connect to MCP server: {exc}") from exc

    async def call_tool(
        self,
        tool_name: str,
        authenticated_employee_id: str,
        requested_employee_id: Optional[str] = None,
        extra_args: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Invoke an MCP tool with a cryptographically signed backend auth_token."""
        token = create_mcp_auth_token(authenticated_employee_id)
        arguments: Dict[str, Any] = {"auth_token": token}
        if requested_employee_id is not None:
            arguments["requested_employee_id"] = requested_employee_id
        if extra_args:
            arguments.update(extra_args)

        try:
            async with stdio_client(self._server_params()) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    result = await session.call_tool(tool_name, arguments=arguments)
                    if not result.content:
                        return {"error": "EMPTY_RESPONSE", "message": "Empty MCP tool response."}
                    text_payload = getattr(result.content[0], "text", "{}")
                    return json.loads(text_payload)
        except MCPUnavailableError:
            raise
        except Exception as exc:
            raise MCPUnavailableError(f"MCP tool '{tool_name}' failed: {exc}") from exc

    async def get_employee_details(
        self, authenticated_employee_id: str, requested_employee_id: Optional[str] = None
    ) -> Dict[str, Any]:
        return await self.call_tool(
            "get_employee_details",
            authenticated_employee_id=authenticated_employee_id,
            requested_employee_id=requested_employee_id,
        )

    async def get_leave_balance(
        self, authenticated_employee_id: str, requested_employee_id: Optional[str] = None
    ) -> Dict[str, Any]:
        return await self.call_tool(
            "get_leave_balance",
            authenticated_employee_id=authenticated_employee_id,
            requested_employee_id=requested_employee_id,
        )

    async def get_leave_history(
        self,
        authenticated_employee_id: str,
        requested_employee_id: Optional[str] = None,
        limit: int = 10,
    ) -> Dict[str, Any]:
        return await self.call_tool(
            "get_leave_history",
            authenticated_employee_id=authenticated_employee_id,
            requested_employee_id=requested_employee_id,
            extra_args={"limit": limit},
        )
