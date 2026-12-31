#!/usr/bin/env python3
"""Read or record an explicitly assigned work ledger. See ledger/README.md."""

import argparse
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

# Resolve the installed bundle, including isolated Python (-I) and skill links.
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from ledger import OPERATIONS, operations
from ledger.workspace import Workspace, encode, require


def unique_fields(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), "Duplicate argument in JSON")
    return data


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--root", required=True, type=Path, help="Absolute project checkout")
    cli.add_argument(
        "--include", action="append", default=[], help="Allowed relative path (repeatable)"
    )
    cli.add_argument("--cache", type=Path, help="Absolute external ledger directory")
    cli.add_argument(
        "--legacy-dir", type=Path, help="Absolute previous storage root (import-legacy only)"
    )
    cli.add_argument("operation", choices=[*OPERATIONS, "import-legacy", "dispatch", "facts_sha"])
    cli.add_argument("--params", default="{}", help="UTF-8 JSON object or '-' for stdin")
    args = cli.parse_args(argv)
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        if args.operation == "dispatch":
            from ledger.dispatch import dispatch

            require(args.params == "-", "dispatch requires --params -")
            require(args.legacy_dir is None, "--legacy-dir requires import-legacy")
            ws = Workspace(args.root, args.cache, args.include, create=False)
            return dispatch(ws, sys.stdin.buffer, sys.stdout)
        raw = sys.stdin.read() if args.params == "-" else args.params
        params = json.loads(raw, object_pairs_hook=unique_fields)
        require(isinstance(params, dict), "Expected a JSON object")
        encode(params).encode()  # Check JSON numbers and UTF-8 before any state is created.
        for key in ("rev", "generation", "event", "offset", "limit", "after"):
            if key in params:
                n = params[key]
                require(type(n) is int and 0 <= n < 2**63, f"Invalid nonnegative int64: {key}")
        if args.operation == "facts_sha":
            from ledger.proof import facts_sha

            require(args.legacy_dir is None, "--legacy-dir requires import-legacy")
            print(encode({"facts_sha": facts_sha(**params)}))
            return 0
        migrate = args.operation == "import-legacy"
        opening = args.operation == "plan_update_step" and params.get("action") == "open"
        require(migrate or args.legacy_dir is None, "--legacy-dir requires import-legacy")
        require(not migrate or not params, "import-legacy takes no operation arguments")
        ws = Workspace(
            args.root,
            args.cache,
            args.include,
            migrate=migrate,
            legacy_dir=args.legacy_dir,
            create=False,
            opening=params if opening else None,
        )
        if migrate:
            with ws.connect() as db:
                result = {
                    table: db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                    for table in ("runs", "requests", "events")
                }
        elif args.operation == "batch_update":
            from ledger.delivery import saved_batch

            result = saved_batch(ws, **params)
        else:
            result = operations(ws)[args.operation](**params)
        print(encode(result))
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        OverflowError,
        RecursionError,
        sqlite3.Error,
        subprocess.TimeoutExpired,
    ) as err:
        print(encode({"error": str(err)}), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
