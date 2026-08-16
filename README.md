# skills

One global [Agent Skill](https://agentskills.io) that finds the slop: duplicate skills, leftover plugins, and MCP servers that are broken, unauthenticated, or hanging your coding agents.

Install it once. Tell any agent: **clean up my skills**. It inventories your machine, writes a removal plan, and deletes only what you approve.

## Why this exists

Coding agents from Anthropic, xAI, GitHub, OpenAI, Google, Cursor, OpenCode, AWS, and a dozen others all load **skills**, **plugins**, and **MCP servers** from different folders:

| Kind | Typical locations |
| --- | --- |
| Skills | `~/.claude/skills`, `~/.grok/skills`, `~/.copilot/skills`, `~/.agents/skills`, `~/.cursor/skills`, plus 60+ vendor folders |
| Plugins | Claude marketplaces, Grok marketplaces, Copilot `installed-plugins`, Claude Desktop `.dxt` extensions |
| MCP | `~/.claude.json`, `~/.grok/config.toml`, `~/.copilot/mcp-config.json`, `%APPDATA%\Code\User\mcp.json`, `.mcp.json`, Cursor/Gemini/Codex/OpenCode configs |

The same skill often lands three times because `npx skills` copied it, `gh skill` installed it, and a plugin bundled it. MCP servers get pasted into every tool and then sit unauthenticated, timing out every session.

This skill treats that as one cleanup problem.

## Install (use `gh skill`, not `npx skills`)

```bash
# Grok
gh skill install pjmagee/skills agent-cleanup --agent grok --scope user

# Claude Code
gh skill install pjmagee/skills agent-cleanup --agent claude-code --scope user

# GitHub Copilot
gh skill install pjmagee/skills agent-cleanup --agent github-copilot --scope user

# Shared path used by Cursor, Codex, Gemini CLI, Amp, Cline, OpenCode, Warp (project)
# and several user-scope hosts via ~/.agents/skills
gh skill install pjmagee/skills agent-cleanup --agent universal --scope user
```

Then, in the agent:

```text
Run agent-cleanup on this machine. Plan first. Do not delete anything until I approve the plan.
```

`gh skill` is the single installer this repo standardizes on. Do not also install this skill with `npx skills add` into every vendor folder. See [consolidate.md](skills/agent-cleanup/references/consolidate.md).

## What it does

1. **Find** skills, plugins, MCP servers, lock files, and installer metadata across user homes (Windows, macOS, Linux, and WSL as a second home).
2. **Classify** who installed each item (`gh skill`, `npx skills`, Claude/Grok plugin, Copilot plugin, manual copy, bundled, managed).
3. **Health-check MCP** for missing binaries, missing auth, and startup timeouts — without launching `npx`/`uvx` servers (those hangs are the bug).
4. **Plan** keep vs remove vs consolidate. Default scope is **user-owned** extras. Bundled, managed, and project-committed files stay unless you opt in.
5. **Delete** only after you approve the plan. Official uninstall commands first; leftover directories moved to a trash folder, not `rm -rf`d in place.

## What it will not do

- Delete Grok bundled skills, Claude bundled skills, or enterprise/managed config
- Delete this skill, or leave an agent unable to load it
- Start MCP servers via `npx -y` / `uvx` during the scan
- Touch project repos until you name them
- Skip the plan and "just clean it"

## Repo layout

```text
skills/agent-cleanup/
  SKILL.md                 # procedure the agent follows
  references/catalog.json  # source of truth for agent paths
  references/*.md          # provenance, MCP health, safety, consolidate
  scripts/inventory.py     # scan -> JSON
  scripts/mcp_probe.py     # classify MCP health from that JSON
```

## Run the scanner yourself

```bash
python skills/agent-cleanup/scripts/inventory.py --json > report.json
python skills/agent-cleanup/scripts/mcp_probe.py report.json
```

## Sources

Path tables are compiled from vendor docs and the install maps published by:

- [Agent Skills spec](https://agentskills.io/specification)
- [GitHub CLI `gh skill`](https://cli.github.com/manual/gh_skill_install)
- [GitHub Copilot skills](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills)
- [Claude Code skills](https://code.claude.com/docs/en/skills) and [plugins](https://code.claude.com/docs/en/discover-plugins)
- [Vercel Labs `npx skills`](https://github.com/vercel-labs/skills) (use it only to *read* its path map; do not keep it as your installer)

## License

MIT
