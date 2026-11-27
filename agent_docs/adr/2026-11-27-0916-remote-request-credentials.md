# Request-scoped credentials for remote MCP

## Status

Accepted. This supersedes the HTTP transport decision in the
[Dokploy deployment ADR](2026-11-13-2234-http-bridge-dokploy.md).

## Context

The stdio bridge started the server with a single environment for all clients.
Codex now needs its Yandex OAuth token to apply only to the current HTTP call.

## Decision

Use the MCP SDK's stateless Streamable HTTP transport at `/mcp`. Dokploy
continues to provide TLS and Basic Auth. Each tool call requires
`X-Yandex-OAuth-Token`. The tool dispatcher uses the token for Direct, Metrica
and Audience, and redacts it from logs and results for the duration of the call.
All Wordstat tools use the existing server Cloud API key and folder.

## Consequences

Codex clients configure the OAuth header in addition to Basic Auth. Existing
`/sse` clients switch to `/mcp`. Local stdio retains environment-backed
credentials and account discovery. Remote Wordstat requests use the shared
server Cloud quota and billing settings.
