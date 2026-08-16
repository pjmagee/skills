# Provenance

How a skill, plugin, or MCP got onto the machine. Use this to pick a keeper and the right uninstall command.

## Skills

Check in this order; first match wins.

| Signal | Installer |
| --- | --- |
| `gh skill list` includes the path, or frontmatter has `sourceURL` / `source_url` plus a git SHA/ref written by `gh skill` | `gh-skill` |
| Parent or home has `skills-lock.json` / `.skills.json` listing the skill, or the directory is a symlink into an `npx skills` cache | `npx-skills` |
| Path is under a plugin install (`~/.claude/plugins/**`, `~/.grok/plugins/**`, `~/.copilot/installed-plugins/**`, Claude Desktop `Claude Extensions`) | `plugin` |
| Path is `~/.claude/skills/synced/**` | `claude-ai-sync` |
| Path matches catalog bundled globs (`~/.grok/bundled/**`) or a known shipped name | `bundled` |
| Path is under a managed/enterprise prefix | `managed` |
| None of the above, user skill dir | `manual` |

`npx skills` often **symlinks** several agent folders to one canonical copy. Treat the symlink group as one install. Removing one symlink is not a full uninstall; use `npx skills remove <name> --global` and then drop the lockfile entry.

`gh skill` copies files (it does not symlink) and injects source metadata so `gh skill update` works. Prefer that copy as the keeper.

## Plugins

| Host | Evidence |
| --- | --- |
| Claude Code | `~/.claude/plugins/installed_plugins.json`, `known_marketplaces.json`, `enabledPlugins` in settings, `/plugin list` |
| Grok | `grok plugin list --json`, `~/.grok/plugins/`, `marketplace-cache/`, `[plugins]` in `config.toml` |
| Copilot | `~/.copilot/installed-plugins/` |
| Claude Desktop | `%APPDATA%\Claude\Claude Extensions`, `extensions-installations.json`, `.dxt` |

A plugin that ships skills **and** MCP counts as both. Do not also keep a manual skill copy of the same name.

Stale Claude plugin cache: leftover version dirs under `~/.claude/plugins/cache` can load a skill twice. If `installed_plugins.json` does not reference a cache dir, the cache dir is garbage.

## MCP

| Signal | Source |
| --- | --- |
| Entry in `~/.claude.json` `mcpServers` or `projects.<path>.mcpServers` | `claude-cli` (user vs local) |
| `.mcp.json` | `project-mcp` |
| Plugin `.mcp.json` / `plugin.json` `mcpServers` | `plugin-mcp` |
| `~/.grok/config.toml` `[mcp_servers.*]` | `grok` |
| `~/.copilot/mcp-config.json` | `copilot-cli` |
| `%APPDATA%\Code\User\mcp.json` or `.vscode/mcp.json` | `vscode` |
| `%APPDATA%\Claude\claude_desktop_config.json` | `claude-desktop` |
| `~/.cursor/mcp.json` | `cursor` |
| `~/.codex/config.toml` | `codex` |
| `~/.gemini/settings.json` | `gemini-cli` |
| `~/.config/opencode/opencode.json` | `opencode` |
| claude.ai connectors visible only in `/mcp` | `claude-ai` |

Same fingerprint in two files for **one** host is a duplicate. Same fingerprint in Claude and Cursor is expected sharing — keep both unless one is broken.
