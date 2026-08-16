# Agents

`catalog.json` is the path table. This file is only the popularity map — which hosts matter and why they collide.

## Hosts people actually pile extras into

| Host | Vendor | Skills | Plugins | MCP |
| --- | --- | --- | --- | --- |
| Claude Code | Anthropic | `~/.claude/skills`, project `.claude/skills`, plugin skills, claude.ai sync | Marketplaces (`/plugin`) | `~/.claude.json`, `.mcp.json`, plugin `.mcp.json`, Desktop import |
| Grok Build | xAI | `~/.grok/skills`, `.agents/skills`, Claude/Cursor compat dirs | `grok plugin`, `~/.grok/plugins` | `~/.grok/config.toml`, `.grok/config.toml`, Claude/Cursor compat |
| GitHub Copilot | GitHub | `~/.copilot/skills`, `~/.agents/skills`, `.github/skills` | `~/.copilot/installed-plugins` | `~/.copilot/mcp-config.json` **and** VS Code `%APPDATA%\Code\User\mcp.json` (different files) |
| Cursor | Anysphere | `~/.cursor/skills`, `.agents/skills` | — | `~/.cursor/mcp.json` |
| Codex | OpenAI | `~/.codex/skills`, `.agents/skills` | — | `~/.codex/config.toml` |
| Gemini CLI / Antigravity | Google | `~/.gemini/skills`, `~/.gemini/antigravity/skills` | — | `~/.gemini/settings.json` |
| OpenCode | anomalyco | `~/.config/opencode/skills`, also reads `.claude/skills` and `.agents/skills` | — | `opencode.json` |
| Cline / Warp / Amp / Universal | various | **share** `~/.agents/skills` and project `.agents/skills` | — | host-specific |
| Windsurf | Codeium | `~/.codeium/windsurf/skills` | — | `mcp_config.json` |
| Goose | LF / Block | `~/.config/goose/skills` | recipes | `~/.config/goose/config.yaml` |
| Kiro CLI | AWS | `~/.kiro/skills` | — | — |
| OpenClaw | OpenClaw | `~/.openclaw/skills` | `~/.openclaw` | `openclaw.json` |
| Continue, Roo, Kilo, Junie, Qwen, Trae, Droid, Crush, Pi | various | own `~/.<vendor>/skills` | rare | occasional |

OpenCode, Grok, and Copilot all **read other vendors' folders**. That is the main duplicate amplifier: one `npx skills add -a '*'` plus Claude compat plus `.agents` yields three loaded copies of the same `SKILL.md`.

## Shared project directory

`gh skill install` documents that Copilot, Cursor, Codex, Gemini CLI, Antigravity, Amp, Cline, OpenCode, and Warp share **project** `.agents/skills`. User-scope destinations still split (Copilot → `~/.copilot/skills`, Cursor → `~/.cursor/skills`, Codex → `~/.codex/skills`, …).

## Full list

Every `gh skill --agent` id and Vercel install path lives in `catalog.json` → `agents`. Do not copy that list here.
