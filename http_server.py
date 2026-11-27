"""Streamable HTTP entry point, served behind the deployment's TLS and Basic Auth."""

import os
import re
from contextlib import asynccontextmanager

import uvicorn
from mcp.server import Server
from mcp.server.transport_security import TransportSecuritySettings
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from mcp.types import CallToolResult, TextContent
from starlette.applications import Starlette
from starlette.responses import Response
from starlette.routing import Route

import server


def create_app(public_host: str) -> Starlette:
    app_server = Server("yandex-ads")

    @app_server.list_tools()
    async def list_tools():
        return await server.list_tools(remote=True)

    @app_server.call_tool()
    async def call_tool(name: str, arguments: dict):
        request = app_server.request_context.request
        values = request.headers.getlist("X-Yandex-OAuth-Token") if request is not None else []
        if len(values) != 1 or not re.fullmatch(r"[A-Za-z0-9_-]+", values[0]):
            return CallToolResult(isError=True, content=[TextContent(
                type="text", text="Send one valid X-Yandex-OAuth-Token header with this tool call."
            )])
        context = server._request_oauth.set(values[0])
        try:
            return await server.call_tool(name, arguments)
        finally:
            server._request_oauth.reset(context)

    manager = StreamableHTTPSessionManager(
        app_server,
        json_response=True,
        stateless=True,
        security_settings=TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=[public_host, f"{public_host}:*"],
            allowed_origins=[f"https://{public_host}"],
        ),
    )

    @asynccontextmanager
    async def lifespan(app):
        async with manager.run():
            yield

    async def health(request):
        return Response(status_code=204)

    return Starlette(
        routes=[Route("/mcp", manager.asgi_app), Route("/healthz", health)],
        lifespan=lifespan,
    )


if __name__ == "__main__":
    public_host = os.environ.get("PUBLIC_HOST")
    if not public_host:
        raise SystemExit("PUBLIC_HOST must be set")
    uvicorn.run(create_app(public_host), host="0.0.0.0", port=8765, access_log=False)
