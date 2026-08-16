# MCP health

Broken MCP is usually worse than extra skills: a server that needs auth or cold-starts via `npx` can stall the whole turn.

## Do not launch servers

Never probe by running the configured `command`. Especially never run:

- `npx -y …`
- `uvx …`
- `bunx …`
- `docker run …`
- `mcp-remote …`

Those are the hangs. Classify from config + `PATH` + native doctor/list CLIs + existing logs.

## Native status (prefer these)

| Host | Command | Useful states |
| --- | --- | --- |
| Claude Code | `claude mcp list` / `claude mcp get <name>` | Connected, Needs authentication, Failed to connect, Pending approval, cached |
| Grok | `grok mcp list --json`, `grok mcp doctor --json` | enabled/disabled, connect errors |
| Copilot CLI | look at `~/.copilot/mcp-config.json` (no reliable doctor) | — |
| Codex | `codex mcp` / session `/mcp` if the CLI is present | — |

Claude also writes `~/.claude/mcp-needs-auth-cache.json`. Treat names in that file as `needs-auth` until proven otherwise.

Grok logs stdio stderr at `~/.grok/logs/mcp/<server>.stderr.log`. Timeouts and missing modules there are evidence.

## Static checks (`mcp_probe.py`)

| Finding | Status |
| --- | --- |
| `enabled: false` / in a disabled list | `disabled` |
| HTTP/SSE/WS missing `url`, or url present without `type` where the host requires it | `misconfigured` |
| `${VAR}` or `${VAR:-}` whose `VAR` is unset and has no default | `needs-auth` |
| `command` not on `PATH` and not an existing file | `missing-command` |
| `command` is `npx`/`npm`/`uvx`/`bunx`/`pnpm`/`yarn`/`docker` | `timeout-risk` |
| Header/env values empty, or `Authorization` is a placeholder (`YOUR_`, `changeme`, `TODO`) | `needs-auth` |
| Same fingerprint already kept for this host | `duplicate` |
| Leading/trailing whitespace in command/url/headers | `misconfigured` |

## Fingerprint

Strip secrets (`Authorization`, tokens, `env` values) then:

- Remote: `lower(scheme + host + path)` with trailing slash stripped
- Stdio: `basename(command) + args` with `-y`/`--yes` removed

## Auth files (report only, do not delete)

- `~/.grok/mcp_credentials.json`
- Claude OAuth / keychain entries (use `claude mcp logout` only if the user is removing that server)
- Desktop `claude_desktop_config.json` env blobs

## Removal

Use the host CLI so disabled-lists and project maps stay consistent:

```bash
claude mcp remove <name>
grok mcp remove <name> --scope user
```

If both user and project define the same Grok name, Grok requires `--scope`.

For VS Code user MCP, edit `%APPDATA%\Code\User\mcp.json` (`servers` key) after backup. For Copilot CLI, edit `~/.copilot/mcp-config.json` (`mcpServers` key). They are **not** the same file.

## Plugin MCP

Uninstalling the plugin removes its servers. Toggling a plugin server off in `/mcp` only disables it. If the plugin is the slop, uninstall the plugin.
