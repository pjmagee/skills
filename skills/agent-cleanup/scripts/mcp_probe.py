#!/usr/bin/env python3
"""Classify MCP health from an inventory.json produced by inventory.py.

Does not start servers. Does not run npx/uvx/docker.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

TIMEOUT_LAUNCHERS = {"npx", "npm", "pnpm", "yarn", "bunx", "uvx", "docker", "npx.cmd", "npm.cmd"}
PLACEHOLDER_RE = re.compile(r"(YOUR_|CHANGEME|TODO|REPLACE_ME|<token>|<api[_-]?key>)", re.I)
VAR_RE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")


def fingerprint(entry: dict[str, Any]) -> str:
    url = entry.get("url")
    if url:
        parsed = urlparse(str(url).strip())
        path = (parsed.path or "").rstrip("/")
        return f"{(parsed.scheme or 'https').lower()}://{(parsed.netloc or '').lower()}{path}"
    command = Path(str(entry.get("command") or "")).name.lower()
    args = [str(a) for a in (entry.get("args") or []) if str(a) not in {"-y", "--yes"}]
    return "stdio:" + " ".join([command, *args]).strip()


def missing_vars(entry: dict[str, Any]) -> list[str]:
    blobs: list[str] = []
    for key in ("url", "command"):
        if entry.get(key):
            blobs.append(str(entry[key]))
    for arg in entry.get("args") or []:
        blobs.append(str(arg))
    missing: list[str] = []
    for blob in blobs:
        for match in VAR_RE.finditer(blob):
            name, default = match.group(1), match.group(2)
            if default is not None:
                continue
            if not os.environ.get(name):
                missing.append(name)
    return missing


def command_exists(command: str | None) -> bool | None:
    if not command:
        return None
    if os.path.sep in command or (os.name == "nt" and "/" in command):
        return Path(command).exists()
    return shutil.which(command) is not None


def classify(entry: dict[str, Any], seen_for_host: dict[str, str]) -> dict[str, Any]:
    reasons: list[str] = []
    status = "ok"
    if entry.get("enabled") is False:
        status = "disabled"
        reasons.append("enabled=false")

    url = entry.get("url")
    command = entry.get("command")
    mcp_type = entry.get("type")

    if url and not command and not mcp_type:
        status = "misconfigured"
        reasons.append("url present without type (Claude treats this as stdio)")

    if not url and not command:
        status = "misconfigured"
        reasons.append("no url and no command")

    if url and (str(url) != str(url).strip()):
        status = "misconfigured"
        reasons.append("whitespace in url")

    vars_missing = missing_vars(entry)
    if vars_missing:
        status = "needs-auth"
        reasons.append("unset env: " + ", ".join(vars_missing))

    if url and PLACEHOLDER_RE.search(str(url)):
        status = "needs-auth"
        reasons.append("placeholder in url")

    if command:
        exists = command_exists(str(command))
        if exists is False:
            status = "missing-command"
            reasons.append(f"command not found: {command}")
        launcher = Path(str(command)).name.lower()
        if launcher in TIMEOUT_LAUNCHERS:
            if status == "ok":
                status = "timeout-risk"
            reasons.append(f"cold-start launcher: {launcher}")

    fp = fingerprint(entry)
    host = entry.get("host") or ""
    prior = seen_for_host.get(f"{host}:{fp}")
    if prior:
        status = "duplicate"
        reasons.append(f"same fingerprint as {prior} on host {host}")
    else:
        seen_for_host[f"{host}:{fp}"] = entry.get("path") or entry.get("name") or ""

    out = dict(entry)
    out["fingerprint"] = fp
    out["status"] = status
    out["reasons"] = reasons
    return out


def summarize(rows: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        status = row.get("status") or "unknown"
        counts[status] = counts.get(status, 0) + 1
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path, help="JSON from inventory.py")
    parser.add_argument("--json", action="store_true", help="Print full annotated JSON")
    args = parser.parse_args()
    data = json.loads(args.inventory.read_text(encoding="utf-8"))
    seen: dict[str, str] = {}
    probed = [classify(entry, seen) for entry in data.get("mcp") or []]
    report = {
        "homes": data.get("homes"),
        "counts": summarize(probed),
        "mcp": probed,
    }
    if args.json:
        json.dump(report, sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 0
    print(f"MCP entries: {len(probed)}")
    for status, count in sorted(report["counts"].items()):
        print(f"  {status}: {count}")
    interesting = [row for row in probed if row["status"] != "ok"]
    if interesting:
        print("\nNeeds attention:")
        for row in interesting:
            why = "; ".join(row["reasons"])
            print(f"  [{row['status']}] {row['host']}/{row['name']} ({row['path']}) — {why}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
