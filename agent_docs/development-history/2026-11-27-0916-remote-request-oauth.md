# 2026-11-27 09:16 UTC — Remote MCP OAuth from the request

Added stateless Streamable HTTP for Codex on `codex/custom`. Direct, Metrica
and Audience use the token supplied with a call. Wordstat uses the configured
server Cloud key and folder. The existing stdio entry point is preserved.

## Verification

- All 310 offline safety checks passed. Coverage includes concurrent caller
  isolation, missing and duplicate headers, redaction, Wordstat routing, and
  read-only, confirmation and Direct allowlist checks.
- A Docker build and network-isolated container smoke test passed. Startup
  required no server Yandex OAuth token, `/healthz` returned 204, and a call
  without a caller token returned an MCP error.
- The installed Codex client initialized, discovered tools and called the local
  HTTP service with synthetic environment-backed headers and a mock Yandex API.
- Live Yandex and Dokploy checks are pending publication and deployment.

## References

- [Approved spec](../specs/2026-11-27-request-scoped-yandex-oauth.md)
- [Transport decision](../adr/2026-11-27-0916-remote-request-credentials.md)
