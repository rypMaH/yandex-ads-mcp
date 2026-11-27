# 2026-11-27 09:33 UTC — Deploy request-scoped MCP OAuth

Published `db46e47` to `codex/custom` and deployed it to the production Dokploy
application with approval. Dokploy reported the deployment complete. All five
Python files in the running image matched the Git commit.

## Verification

- Container health was healthy and the internal `/healthz` returned 204.
- The public `/mcp` returned 401 without Basic Auth.
- MCP initialization and discovery succeeded inside the running container.
  A tool call missing the OAuth header was rejected. Direct returned API
  error 53 for a synthetic token.
- Wordstat `GetRegionsTree` returned data using the server's Cloud settings.
- A call through the public endpoint with valid client credentials remains
  unverified. Codex successfully called the same implementation in a local
  Docker Desktop smoke test with synthetic credentials.
