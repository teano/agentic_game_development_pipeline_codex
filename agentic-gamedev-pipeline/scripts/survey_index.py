#!/usr/bin/env python3
"""Read one bounded, advisory map for a broad planning-only survey."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys


# Leave room for metadata in the server's 64,000-character reply.
PAGE_BUDGET = 9600
# Limit output per view independently so a large type list cannot hide resources.
VIEWS = {
    "modules": (10, 1000, "module files"),
    "types": (26, 5000, "owner unit first files methods fields ambiguous incomplete"),
    "prefabs": (18, 2200, "path objects sources missing warning"),
    "shared": (60, 2600, "name consumers occurrences"),
    "entrypoints": (12, 1500, "path line name"),
    "tests": (10, 1200, "path"),
}
MAX_CHARS = 16000


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def ask(root, cache, operation, params):
    launcher = Path(__file__).resolve().with_name("gamedev_mcp.py")
    process = subprocess.run(
        [sys.executable, "-IB", str(launcher), "--root", str(root), "--cache",
         str(cache), operation, "--params", "-"],
        input=json.dumps(params).encode("ascii"), capture_output=True, timeout=110,
    )
    if process.returncode:
        reason = process.stderr.decode("utf-8", errors="replace")[:240]
        raise ValueError(f"{operation} failed: {reason}")
    return json.loads(process.stdout.decode("utf-8"))


def project_page(page, view):
    limit, char_limit, fields = VIEWS[view]
    keys = fields.split()
    columns, rows = page["columns"], page["rows"]
    if not (
        page["view"] == view and isinstance(columns, list) and isinstance(rows, list)
        and len(rows) <= limit and all(isinstance(key, str) for key in columns)
        and len(set(columns)) == len(columns)
        and (not rows or set(keys) <= set(columns))
    ):
        raise ValueError(f"Unexpected {view} schema")
    result = {"view": view, "fields": keys, "rows": []}
    for key in ("truncated", "page_rows", "next", "omitted", "warning", "basis"):
        if page.get(key) is not None:
            result[key] = page[key]
    size = 0
    for row in rows:
        if not isinstance(row, list) or len(row) != len(columns):
            raise ValueError(f"Malformed {view} row")
        values = dict(zip(columns, row))
        selected = [values[key] for key in keys]
        size += len(encode(selected)) + 1
        if size <= char_limit:
            result["rows"].append(selected)
    if len(rows) != len(result["rows"]):
        result["clipped"] = len(rows) - len(result["rows"])
    return result


def external_cache(root, cache):
    # Lexical ancestry alone misses Windows device paths and volume aliases.
    resolved = cache.resolve()
    identity = root.stat()
    for parent in (resolved, *resolved.parents):
        try:
            actual = parent.stat()
        except FileNotFoundError:
            continue
        if os.path.samestat(identity, actual):
            raise ValueError("Cache must be outside the project")
    return resolved


def survey(root, cache, context):
    if not root.is_absolute() or not cache.is_absolute():
        raise ValueError("Use absolute paths to the authorized checkout and external cache")
    if os.name == "nt" and any(
        p.drive.startswith(("\\\\?\\", "\\\\.\\")) for p in (root, cache)
    ):
        raise ValueError("Use ordinary checkout and cache paths")
    root = root.resolve(strict=True)
    cache = external_cache(root, cache)
    if not root.is_dir() or cache.is_relative_to(root):
        raise ValueError("A directory and an external cache are required")
    if not (1 <= len(context) <= 160 and context.isprintable() and context == context.strip()):
        raise ValueError("Use a unique printable context of 1–160 characters")

    status = ask(root, cache, "workspace_status", {})
    if not (
        status["format"] == 1 and status["map_format"] == 2
        and status["product_edits"] is False and status["scope"] == []
        and status["storage_mode"] == "external" and Path(status["root"]) == root
        and isinstance(status["project"], str) and status["project"]
    ):
        raise ValueError("Expected read-only, whole-checkout MCP with external storage")
    queries = [{"view": view, "limit": spec[0]} for view, spec in VIEWS.items()]
    packet = ask(root, cache, "map_batch", {
        "context": context, "budget": PAGE_BUDGET, "queries": queries,
    })
    pages = packet["results"]
    if not (
        packet["project"] == status["project"] and isinstance(packet["version"], str)
        and packet["version"] and isinstance(pages, list) and len(pages) == len(queries)
    ):
        raise ValueError("Project changed or incomplete batch")
    # Keep page-level diagnostics, but never expand tickets or forward them to peers.
    summaries = []
    for page, view in zip(pages, VIEWS):
        item = project_page(page, view)
        for key in ("warnings", "unresolved"):
            if type(page[key]) is not int or page[key] < 0:
                raise ValueError(f"Invalid {key} count")
            item[key] = page[key]
        summaries.append(item)
    report = encode({
        "notice": "Leads only. Verify in source. For clipped/truncated pages narrow first, "
                  "then follow next. Empty results cannot exclude a consumer.",
        "project": packet["project"], "version": packet["version"], "views": summaries,
    })
    if len(report) > MAX_CHARS:
        raise ValueError("Oversized survey. Inspect focused sources instead")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--cache", required=True, type=Path)
    parser.add_argument("--context", required=True)
    opt = parser.parse_args()
    try:
        report = survey(opt.root, opt.cache, opt.context)
        sys.stdout.buffer.write(report.encode("utf-8") + b"\n")
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError,
            subprocess.TimeoutExpired) as error:
        print(f"Survey unavailable. Use primary sources. {ascii(str(error)[:320])}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
