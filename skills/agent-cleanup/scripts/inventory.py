#!/usr/bin/env python3
"""Inventory user-owned skills, plugins, MCP configs, and lockfiles."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path
from typing import Any, Iterable

SCRIPT_DIR = Path(__file__).resolve().parent
CATALOG_PATH = SCRIPT_DIR.parent / "references" / "catalog.json"

FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*(?:\n|$)", re.S)
KEY_RE = re.compile(r"^([A-Za-z0-9_.-]+)\s*:\s*(.*)$")


def load_catalog() -> dict[str, Any]:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def unique_paths(paths: Iterable[Path]) -> list[Path]:
    seen: set[str] = set()
    out: list[Path] = []
    for raw in paths:
        try:
            resolved = raw.expanduser()
            if not resolved.exists():
                continue
            key = str(resolved.resolve()).lower() if os.name == "nt" else str(resolved.resolve())
        except OSError:
            continue
        if key in seen:
            continue
        seen.add(key)
        out.append(resolved)
    return out


def discover_homes() -> list[Path]:
    candidates: list[Path] = []
    for key in ("HOME", "USERPROFILE"):
        value = os.environ.get(key)
        if value:
            candidates.append(Path(value))
    candidates.append(Path.home())

    wsl = _wsl_windows_home()
    if wsl:
        candidates.append(wsl)

    mnt = Path("/mnt/c/Users")
    if mnt.is_dir():
        env_user = os.environ.get("USERPROFILE")
        if env_user:
            win = Path("/mnt/c/Users") / Path(env_user).name
            if win.is_dir():
                candidates.append(win)
        else:
            for child in mnt.iterdir():
                name = child.name.lower()
                if name in {"public", "default", "default user", "all users"}:
                    continue
                if child.is_dir():
                    candidates.append(child)

    return unique_paths(candidates)


def _wsl_windows_home() -> Path | None:
    if os.name != "nt":
        return None
    try:
        linux_home = subprocess.check_output(
            ["wsl", "-e", "sh", "-c", "printf %s \"$HOME\""],
            text=True,
            timeout=5,
            stderr=subprocess.DEVNULL,
        ).strip()
        if not linux_home:
            return None
        win = subprocess.check_output(
            ["wsl", "-e", "wslpath", "-w", linux_home],
            text=True,
            timeout=5,
            stderr=subprocess.DEVNULL,
        ).strip()
        return Path(win) if win else None
    except (OSError, subprocess.SubprocessError):
        return None


def expand_template(template: str, home: Path) -> Path:
    mapping = {
        "HOME": str(home),
        "USERPROFILE": os.environ.get("USERPROFILE", str(home)),
        "APPDATA": os.environ.get("APPDATA", str(home / "AppData" / "Roaming")),
        "LOCALAPPDATA": os.environ.get("LOCALAPPDATA", str(home / "AppData" / "Local")),
        "XDG_CONFIG_HOME": os.environ.get("XDG_CONFIG_HOME", str(home / ".config")),
    }
    path = template
    for key, value in mapping.items():
        path = path.replace("{" + key + "}", value)
    if path.startswith("~/"):
        return home / path[2:]
    if path == "~":
        return home
    return Path(path)


def parse_frontmatter(text: str) -> dict[str, str]:
    match = FRONTMATTER_RE.match(text)
    if not match:
        return {}
    data: dict[str, str] = {}
    prefix = ""
    for line in match.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith("  ") and prefix:
            nested = KEY_RE.match(line.strip())
            if nested:
                data[f"{prefix}.{nested.group(1)}"] = nested.group(2).strip().strip("'\"")
            continue
        key_match = KEY_RE.match(line)
        if not key_match:
            continue
        key, value = key_match.group(1), key_match.group(2).strip()
        if value == "" or value == "|" or value == ">":
            prefix = key
            data[key] = ""
            continue
        prefix = key
        data[key] = value.strip("'\"")
    return data


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def is_symlink(path: Path) -> bool:
    try:
        return path.is_symlink() or bool(path.stat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)  # type: ignore[attr-defined]
    except (AttributeError, OSError):
        return path.is_symlink()


def classify_skill_scope(path: Path, catalog: dict[str, Any]) -> str:
    text = str(path).replace("\\", "/").lower()
    if "/bundled/" in text:
        return "bundled"
    if "/plugins/" in text or "/installed-plugins/" in text or "claude extensions" in text:
        return "plugin"
    if "/skills/synced/" in text:
        return "synced"
    if "/managed" in text:
        return "managed"
    return "user"


def classify_installer(path: Path, frontmatter: dict[str, str], lock_names: set[str]) -> str:
    text = str(path).replace("\\", "/").lower()
    name = frontmatter.get("name") or path.parent.name
    if any(k.lower() in {"sourceurl", "source_url", "metadata.sourceurl"} or "sourceurl" in k.lower() for k in frontmatter):
        return "gh-skill"
    if any("source" in k.lower() and "github" in (frontmatter[k] or "").lower() for k in frontmatter):
        return "gh-skill"
    if name in lock_names:
        return "npx-skills"
    if is_symlink(path.parent) or is_symlink(path):
        return "npx-skills"
    if "/plugins/" in text or "/installed-plugins/" in text:
        return "plugin"
    if "/skills/synced/" in text:
        return "claude-ai-sync"
    if "/bundled/" in text:
        return "bundled"
    return "manual"


def protected(path: Path, name: str, catalog: dict[str, Any]) -> bool:
    if name in catalog.get("protected_skill_names", []):
        return True
    text = str(path).replace("\\", "/")
    for glob in catalog.get("never_delete_globs", []):
        token = glob.replace("/**", "").replace("~", "")
        if token and token.replace("\\", "/") in text.replace("\\", "/"):
            if "bundled" in glob and "bundled" in text.replace("\\", "/"):
                return True
            if any(part in text for part in ("mcp_credentials.json", "auth.json", ".credentials.json")):
                return True
    return False


def iter_skill_md(root: Path, skip_names: set[str]) -> Iterable[Path]:
    if not root.exists():
        return
    if root.is_file() and root.name == "SKILL.md":
        yield root
        return
    if not root.is_dir():
        return
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in skip_names]
        if "SKILL.md" in filenames:
            yield Path(dirpath) / "SKILL.md"
            dirnames[:] = []


def host_for_path(path: Path, catalog: dict[str, Any]) -> str:
    text = str(path).replace("\\", "/").lower()
    for agent in catalog.get("agents", []):
        for key in ("skills_user", "skills_project", "skills_synced", "skills_bundled", "skills_compat"):
            for template in agent.get(key, []) or []:
                marker = template.replace("~/", "").replace("~", "").replace("\\", "/").lower()
                if marker and marker in text:
                    return agent["id"]
    if "/.agents/" in text or "/.github/skills" in text:
        return "shared"
    return "unknown"


def collect_lock_names(homes: list[Path], catalog: dict[str, Any], project: Path | None) -> set[str]:
    names: set[str] = set()
    candidates: list[Path] = []
    for home in homes:
        for entry in catalog.get("lockfiles", []):
            path = entry["path"]
            if path.startswith("~"):
                candidates.append(expand_template(path, home))
            elif project is not None and entry.get("scope") == "project":
                candidates.append(project / path)
    if project is not None:
        candidates.append(project / "skills-lock.json")
        candidates.append(project / ".skills.json")
    for path in candidates:
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        names.update(_lockfile_skill_names(data))
    return names


def _lockfile_skill_names(data: Any) -> set[str]:
    names: set[str] = set()
    if isinstance(data, dict):
        skills = data.get("skills") or data.get("lock") or data
        if isinstance(skills, dict):
            names.update(str(k) for k in skills.keys())
        elif isinstance(skills, list):
            for item in skills:
                if isinstance(item, dict):
                    name = item.get("name") or item.get("skill") or item.get("id")
                    if name:
                        names.add(str(name))
                elif isinstance(item, str):
                    names.add(item)
    return names


def scan_skills(
    homes: list[Path],
    catalog: dict[str, Any],
    lock_names: set[str],
    project: Path | None,
) -> list[dict[str, Any]]:
    skip = set(catalog.get("catch_all", {}).get("skip_dir_names", []))
    found: dict[str, dict[str, Any]] = {}

    roots: list[tuple[Path, str]] = []
    for home in homes:
        for agent in catalog.get("agents", []):
            for key in ("skills_user", "skills_synced", "skills_bundled", "skills_compat"):
                for template in agent.get(key, []) or []:
                    roots.append((expand_template(template, home), agent["id"]))
        for template in catalog.get("shared", {}).get("skills_user", []):
            roots.append((expand_template(template, home), "shared"))
    if project is not None:
        for agent in catalog.get("agents", []):
            for template in agent.get("skills_project", []) or []:
                roots.append((project / template, agent["id"]))
        for template in catalog.get("shared", {}).get("skills_project", []):
            roots.append((project / template, "shared"))

    for root, _hint in roots:
        for skill_md in iter_skill_md(root, skip):
            _record_skill(skill_md, catalog, lock_names, found)

    for home in homes:
        for pattern in ("*/skills/*/SKILL.md", ".config/*/skills/*/SKILL.md"):
            for skill_md in home.glob(pattern):
                _record_skill(skill_md, catalog, lock_names, found)

    return sorted(found.values(), key=lambda row: (row["name"], row["path"]))


def _record_skill(
    skill_md: Path,
    catalog: dict[str, Any],
    lock_names: set[str],
    found: dict[str, dict[str, Any]],
) -> None:
    try:
        text = skill_md.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return
    frontmatter = parse_frontmatter(text)
    name = frontmatter.get("name") or skill_md.parent.name
    key = str(skill_md.resolve()) if skill_md.exists() else str(skill_md)
    try:
        link_target = str(skill_md.parent.resolve()) if is_symlink(skill_md.parent) else None
    except OSError:
        link_target = None
    found[key] = {
        "kind": "skill",
        "name": name,
        "path": str(skill_md.parent),
        "skill_md": str(skill_md),
        "host": host_for_path(skill_md, catalog),
        "scope": classify_skill_scope(skill_md, catalog),
        "installer": classify_installer(skill_md, frontmatter, lock_names),
        "identity": file_sha256(skill_md),
        "symlink": bool(link_target),
        "symlink_target": link_target,
        "source_url": frontmatter.get("sourceURL")
        or frontmatter.get("source_url")
        or frontmatter.get("metadata.sourceURL")
        or frontmatter.get("metadata.source"),
        "description": (frontmatter.get("description") or "")[:200],
        "protected": protected(skill_md, name, catalog),
    }


def scan_plugins(homes: list[Path], catalog: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for home in homes:
        for agent in catalog.get("agents", []):
            for template in agent.get("plugin_manifests", []) or []:
                path = expand_template(template, home)
                if path.is_file():
                    rows.append(
                        {
                            "kind": "plugin-manifest",
                            "host": agent["id"],
                            "path": str(path),
                            "size": path.stat().st_size,
                        }
                    )
            for template in agent.get("plugin_cache", []) or []:
                root = expand_template(template, home)
                if root.is_dir():
                    rows.append(
                        {
                            "kind": "plugin-cache",
                            "host": agent["id"],
                            "path": str(root),
                            "entries": [p.name for p in root.iterdir()][:50],
                        }
                    )
            for template in agent.get("plugins_user", []) or []:
                root = expand_template(template, home)
                if not root.is_dir():
                    continue
                for child in root.iterdir():
                    if not child.is_dir():
                        continue
                    if child.name in {"cache", "data"}:
                        continue
                    rows.append(
                        {
                            "kind": "plugin",
                            "host": agent["id"],
                            "name": child.name,
                            "path": str(child),
                        }
                    )
    return rows


def extract_mcp_entries(path: Path, host: str, scope: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    try:
        raw = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return rows
    servers: dict[str, Any] = {}
    if path.suffix.lower() == ".toml":
        servers = _toml_mcp_servers(raw)
    else:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return rows
        servers = _json_mcp_servers(data)
        for project_path, proj in (data.get("projects") or {}).items() if isinstance(data.get("projects"), dict) else []:
            nested = (proj or {}).get("mcpServers") if isinstance(proj, dict) else None
            if not nested:
                continue
            for name, cfg in nested.items():
                rows.append(_mcp_row(name, cfg, path, host, "local", project_path))
    for name, cfg in servers.items():
        rows.append(_mcp_row(name, cfg, path, host, scope, None))
    return rows


def _json_mcp_servers(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        return {}
    for key in ("mcpServers", "servers", "mcp_servers"):
        value = data.get(key)
        if isinstance(value, dict):
            return value
    mcp = data.get("mcp")
    if isinstance(mcp, dict):
        for key in ("servers", "mcpServers"):
            value = mcp.get(key)
            if isinstance(value, dict):
                return value
    return {}


def _toml_mcp_servers(raw: str) -> dict[str, Any]:
    try:
        import tomllib
    except ImportError:  # pragma: no cover
        return {}
    try:
        data = tomllib.loads(raw)
    except Exception:
        return {}
    servers = data.get("mcp_servers") or data.get("mcpServers")
    if isinstance(servers, dict):
        return servers
    mcp = data.get("mcp")
    if isinstance(mcp, dict) and isinstance(mcp.get("servers"), dict):
        return mcp["servers"]
    return {}


def _mcp_row(
    name: str,
    cfg: Any,
    path: Path,
    host: str,
    scope: str,
    project_path: str | None,
) -> dict[str, Any]:
    cfg = cfg or {}
    command = cfg.get("command") if isinstance(cfg, dict) else None
    args = cfg.get("args") if isinstance(cfg, dict) else None
    url = cfg.get("url") if isinstance(cfg, dict) else None
    enabled = True
    if isinstance(cfg, dict) and "enabled" in cfg:
        enabled = bool(cfg.get("enabled"))
    return {
        "kind": "mcp",
        "name": name,
        "host": host,
        "scope": scope,
        "path": str(path),
        "project_path": project_path,
        "command": command,
        "args": args if isinstance(args, list) else None,
        "url": url,
        "type": cfg.get("type") if isinstance(cfg, dict) else None,
        "enabled": enabled,
        "has_headers": bool(isinstance(cfg, dict) and cfg.get("headers")),
        "env_keys": list((cfg.get("env") or {}).keys()) if isinstance(cfg, dict) and isinstance(cfg.get("env"), dict) else [],
    }


def scan_mcp(homes: list[Path], catalog: dict[str, Any], project: Path | None) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()
    files: list[tuple[Path, str, str]] = []
    for home in homes:
        for agent in catalog.get("agents", []):
            for template in agent.get("mcp_user", []) or []:
                files.append((expand_template(template, home), agent["id"], "user"))
        for template in catalog.get("shared", {}).get("mcp_user", []):
            files.append((expand_template(template, home), "shared", "user"))
    if project is not None:
        for agent in catalog.get("agents", []):
            for template in agent.get("mcp_project", []) or []:
                files.append((project / template, agent["id"], "project"))
        for template in catalog.get("shared", {}).get("mcp_project", []):
            files.append((project / template, "shared", "project"))
    for path, host, scope in files:
        if not path.is_file():
            continue
        key = (str(path.resolve()), host, scope)
        if key in seen:
            continue
        seen.add(key)
        rows.extend(extract_mcp_entries(path, host, scope))
    return rows


def scan_lockfiles(homes: list[Path], catalog: dict[str, Any], project: Path | None) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for home in homes:
        for entry in catalog.get("lockfiles", []):
            if not entry["path"].startswith("~"):
                continue
            path = expand_template(entry["path"], home)
            if path.is_file():
                rows.append({"kind": "lockfile", **entry, "resolved": str(path)})
    if project is not None:
        for entry in catalog.get("lockfiles", []):
            if entry.get("scope") != "project":
                continue
            path = project / entry["path"]
            if path.is_file():
                rows.append({"kind": "lockfile", **entry, "resolved": str(path)})
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Write JSON to stdout")
    parser.add_argument("--project", type=Path, help="Also scan this project root")
    args = parser.parse_args()
    catalog = load_catalog()
    homes = discover_homes()
    project = args.project.resolve() if args.project else None
    lock_names = collect_lock_names(homes, catalog, project)
    report = {
        "catalog_version": catalog.get("version"),
        "homes": [str(h) for h in homes],
        "project": str(project) if project else None,
        "skills": scan_skills(homes, catalog, lock_names, project),
        "plugins": scan_plugins(homes, catalog),
        "mcp": scan_mcp(homes, catalog, project),
        "lockfiles": scan_lockfiles(homes, catalog, project),
    }
    if args.json or True:
        json.dump(report, sys.stdout, indent=2)
        sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
