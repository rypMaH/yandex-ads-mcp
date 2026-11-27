# Request-scoped Yandex OAuth for remote MCP

File `agent_docs/specs/2026-11-27-request-scoped-yandex-oauth.md`

- **Date** 2026-11-27
- **Статус:** реализовано
- **Plan author** Repository owner

## Original plan

> Работаем с веткой codex/custom. Мне нужно, чтобы при обращении к удалённому yandex ads MCP oauth токены yandex передавались в запросе.

## Goal

Codex supplies one caller-owned Yandex OAuth token with each remote tool call.
Direct, Metrica and Audience use that token. Wordstat uses the Yandex Cloud API
key and folder ID configured in the MCP server's environment.

## Current behavior

Dokploy enforces Basic Auth. The Docker image bridges HTTP to a stdio server whose Yandex
credentials come from process settings. Direct, Metrica and Audience already resolve credentials
inside tool dispatch. Wordstat uses a separate Yandex Cloud authentication path.

## Questions and answers

1. Target client — Codex.
2. Credential — one Yandex OAuth token per request for all Yandex services, as requested.
3. Missing token — require the caller's OAuth header on every remote tool call.
4. Wordstat — include remote calls using `YC_API_KEY` and `YC_FOLDER_ID` from the
   MCP server's environment. The OAuth token is the only Yandex credential sent
   by the caller.
5. The revised protocol was approved on 2026-11-27.

## Proposed requirements

- Keep HTTPS and Basic Auth for endpoint access. Require one OAuth header on remote
  tool calls. Keep credentials and folder IDs out of tool arguments, logs and
  responses. Send each credential only to its intended Yandex API.
- Keep credentials scoped to the current call, including for concurrent callers on the
  same server. Apply configured read-only, confirmation and Direct login restrictions.
- Use the supplied OAuth token exclusively for remote Direct, Metrica and Audience
  calls. Keep server-configured account registries private, including from remote
  account discovery tools.
- Preserve the current local stdio workflow.

## Proposed scope

Use Streamable HTTP at `/mcp` for Direct, Metrica and Audience. The Cloud Wordstat API
used by this repository requires a Cloud IAM token or an API key. Yandex Cloud no
longer exchanges newly issued Yandex ID OAuth tokens for Cloud IAM tokens.

Include all five Wordstat tools over the same Streamable HTTP endpoint, including
`yd_wordstat_user_info`. Wordstat calls use the configured `YC_API_KEY` and
`YC_FOLDER_ID`. Yandex's guide specifies the API-key scope
`yc.search-api.execute` and the folder role `search-api.webSearch.user`.
If either server setting is missing, Wordstat returns a configuration error before
contacting Yandex Cloud.

## Prototype

Illustrative Codex configuration using environment-backed headers:

```toml
[mcp_servers.yandex_ads]
url = "https://mcp.example.com/mcp"

[mcp_servers.yandex_ads.env_http_headers]
Authorization = "YANDEX_ADS_MCP_BASIC_AUTH"
"X-Yandex-OAuth-Token" = "YANDEX_OAUTH_TOKEN"
```

`YANDEX_ADS_MCP_BASIC_AUTH` contains the full Basic authorization header value.
Codex attaches configured values as HTTP headers. MCP initialization and tool discovery
require endpoint authentication. Remote tool calls require the Yandex OAuth header.

Illustrative headers for any remote tool call:

```http
Authorization: Basic <mcp-credentials>
X-Yandex-OAuth-Token: <yandex-oauth-token>
```

Dokploy authorizes endpoint access. A missing, empty or repeated OAuth header
produces a tool error before contacting Yandex. For Wordstat, MCP checks the
header before using the server's Cloud settings. The OAuth token is not sent to
or validated by Wordstat. Wordstat usage is attributed to the server's Cloud
configuration. Provider errors omit credential values.

## Open questions

None.

## Implementation plan and acceptance criteria

1. Verify Codex initialization, tool discovery and invocation with synthetic credentials
   against a local test HTTP endpoint.
2. Verify that Direct, Metrica and Audience receive the request token, and that concurrent
   callers and successive calls from the same client cannot inherit each other's credentials.
3. Verify all five Wordstat tools send the server's API key and folder to Yandex
   Cloud, omit the caller token from Cloud requests, and fail locally when required
   server settings are missing.
4. Verify that missing, empty and duplicate OAuth headers cause no Yandex requests,
   even when server credentials are configured. Verify credential redaction and
   safe provider errors.
5. Run the existing stdio and safety suite.
6. Build the Docker image and start it with no server OAuth token. Check the health
   endpoint and tool rejection when the caller header is missing.

## Implementation deviations

Remote Direct requires an explicit allowed `client_login` when `YD_ALLOWED_LOGINS`
is set, so an unqualified caller token cannot bypass the configured cabinet list.

## References

- [Remote HTTP deployment ADR](../adr/2026-11-13-2234-http-bridge-dokploy.md)
- [Request-scoped HTTP credentials ADR](../adr/2026-11-27-0916-remote-request-credentials.md)
- [Implementation and verification](../development-history/2026-11-27-0916-remote-request-oauth.md)
- [Product invariants](../invariants.md)
- [Codex configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference)
- [Wordstat authentication example](https://aistudio.yandex.ru/en/docs/search-api/operations/wordstat-gettop)
- [Yandex Cloud OAuth token policy](https://yandex.cloud/en/docs/iam/concepts/authorization/oauth-token)
