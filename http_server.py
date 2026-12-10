"""Streamable HTTP entry point with fail-closed Bearer auth and per-request Yandex OAuth."""

import hashlib
import hmac
import os
import re
from contextlib import asynccontextmanager

import uvicorn
from mcp.server import Server
from mcp.server.transport_security import TransportSecuritySettings
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from mcp.types import CallToolResult, TextContent
from starlette.applications import Starlette
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

import server


def create_authorizer(raw_token: str):
    token = raw_token.strip() if isinstance(raw_token, str) else ""
    if not token:
        raise ValueError("MCP_AUTH_TOKEN must be set")
    expected_hash = hashlib.sha256(token.encode("utf-8")).digest()

    def is_authorized(header_values: list[str]) -> bool:
        if len(header_values) != 1:
            return False
        match = re.fullmatch(r"Bearer\s+(\S+)", header_values[0].strip(), flags=re.IGNORECASE)
        if match is None:
            return False
        candidate_hash = hashlib.sha256(match.group(1).encode("utf-8")).digest()
        return hmac.compare_digest(candidate_hash, expected_hash)

    return is_authorized


class _BearerAuthASGI:
    def __init__(self, app, is_authorized):
        self.app = app
        self.is_authorized = is_authorized

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            headers = [
                value.decode("latin-1")
                for key, value in scope.get("headers", ())
                if key.lower() == b"authorization"
            ]
            if not self.is_authorized(headers):
                response = JSONResponse(
                    {"error": "unauthorized"},
                    status_code=401,
                    headers={"WWW-Authenticate": "Bearer"},
                )
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)


def create_app(public_host: str, auth_token: str) -> Starlette:
    is_authorized = create_authorizer(auth_token)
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
        routes=[
            Route("/mcp", _BearerAuthASGI(manager.asgi_app, is_authorized)),
            Route("/healthz", health),
        ],
        lifespan=lifespan,
    )


if __name__ == "__main__":
    public_host = os.environ.get("PUBLIC_HOST")
    if not public_host:
        raise SystemExit("PUBLIC_HOST must be set")
    auth_token = os.environ.get("MCP_AUTH_TOKEN", "").strip()
    if not auth_token:
        raise SystemExit("MCP_AUTH_TOKEN must be set")
    uvicorn.run(create_app(public_host, auth_token), host="0.0.0.0", port=8765, access_log=False)
