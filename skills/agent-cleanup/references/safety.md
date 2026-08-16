# Safety

These rules override convenience. The scanner marks `protected: true` for catalog `never_delete_globs`; still apply the human rules below.

## Never delete

- This skill (`agent-cleanup`) and its `references/` / `scripts/`
- Vendor-bundled skills, including `~/.grok/bundled/**` and Claude bundled skills
- Cursor shipped defaults (`shell`, `canvas`, `statusline`) even if they sit under `~/.cursor/skills`
- Enterprise / managed files (`managed-settings.json`, `managed_config.toml`, `/etc/claude-code/**`, `/etc/codex/**`)
- Auth and credential files (`auth.json`, `.credentials.json`, `mcp_credentials.json`, keychains, `*.lock`)
- Git-tracked project skills, `.mcp.json`, and plugin settings unless the user named that repo
- Anything the user did not list on an approved Remove table

## Default scope

User-owned extras only:

- `~/.claude/skills`, `~/.grok/skills`, `~/.copilot/skills`, `~/.agents/skills`, and other catalog **user** skill dirs
- User-scope plugins and marketplaces
- User-scope MCP in `~/.claude.json` (top-level `mcpServers`), `~/.grok/config.toml`, `~/.copilot/mcp-config.json`, `%APPDATA%\Code\User\mcp.json`, Claude Desktop config

Out of scope until asked:

- Project `.claude/`, `.grok/`, `.agents/`, `.github/skills`, `.mcp.json`
- WSL home when you are on Windows (and the reverse) — report, do not cross-delete
- Plugin internals that belong to an installed plugin you are keeping (uninstall the plugin instead of snipping files)

## Backup

Every approved removal is copied to `~/.agent-cleanup/trash/<UTC-timestamp>/` first. Write `MANIFEST.json`:

```json
{
  "created": "2026-08-17T00:00:00Z",
  "items": [
    { "original_path": "C:\\Users\\you\\.claude\\skills\\foo", "trash_path": "...", "kind": "skill" }
  ]
}
```

Prefer `move` into trash after the copy only when the official uninstall did not remove the files.

## Dual home (Windows + WSL)

`C:\Users\<win>\.claude` and `/home/<wsl>/.claude` are different installs. Cleaning Windows does not clean WSL. Ask before touching the other OS.
