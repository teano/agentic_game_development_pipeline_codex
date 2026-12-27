#!/usr/bin/env python3
"""Reserve repairs in a shared local evidence directory.

Lead: issue with --source VERSION. Engineer: claim with --current VERSION,
then finish with --current RESULT. All three use the same immutable --packet
file, --resource and --owner. Only CLAIMED starts a write under existing
authority. Use status for recovery. Cancel only after reconciling stopped work.
Identifiers and actual versions must be verified by the participants.
Exit 0: accepted operation or verified replay. Exit 3: blocked transition.
Exit 2: invalid arguments, inaccessible input or store error.
"""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3


def identifier(value):
    if not value.strip() or value != value.strip():
        raise argparse.ArgumentTypeError("Use a nonempty ID without surrounding whitespace")
    return value


def arguments():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("issue", "claim", "finish", "status", "cancel"):
        sub = commands.add_parser(action)
        sub.add_argument("store", type=Path, help="shared path to a local SQLite file")
        sub.add_argument("id", type=identifier, help="stable unique attempt ID")
        if action != "status":
            sub.add_argument("--owner", required=True, type=identifier, help="assigned engineer handle")
            sub.add_argument("--resource", required=True, type=identifier, help="canonical exclusive resource ID")
            sub.add_argument("--packet", required=True, type=Path, help="immutable repair request file")
        if action == "issue":
            sub.add_argument("--source", required=True, type=identifier)
        if action in ("claim", "finish"):
            sub.add_argument("--current", required=True, type=identifier, help="observed candidate identity")
    return parser.parse_args()


def transition(db, args, digest):
    if args.action == "issue":
        db.execute("""CREATE TABLE IF NOT EXISTS qa_repairs (
            id TEXT PRIMARY KEY, resource TEXT NOT NULL, owner TEXT NOT NULL,
            packet TEXT NOT NULL, source TEXT NOT NULL, candidate TEXT,
            state TEXT NOT NULL CHECK(state IN ('ISSUED','ACTIVE','DONE','CANCELLED')))""")
        db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS qa_one_writer
                      ON qa_repairs(resource) WHERE state='ACTIVE'""")

    row = db.execute("SELECT * FROM qa_repairs WHERE id=?", (args.id,)).fetchone()
    if args.action == "status":
        return dict(status="STATUS", **dict(row)) if row else dict(status="UNKNOWN")

    identity = (args.resource, args.owner, digest)
    if row is None:
        if args.action != "issue":
            return dict(status="UNKNOWN")
        db.execute("""INSERT INTO qa_repairs(id,resource,owner,packet,source,state)
                      VALUES(?,?,?,?,?,'ISSUED')""", (args.id, *identity, args.source))
        return dict(status="ISSUED")

    if identity != (row["resource"], row["owner"], row["packet"]):
        return dict(status="CONFLICT")
    state = row["state"]
    if state == "CANCELLED":
        return dict(status="INVALID_STATE")
    if args.action == "issue":
        return dict(status="DUPLICATE" if args.source == row["source"] else "CONFLICT")
    if args.action == "cancel":
        if state == "DONE":
            return dict(status="INVALID_STATE")
        db.execute("UPDATE qa_repairs SET state='CANCELLED' WHERE id=?", (args.id,))
        return dict(status="CANCELLED")
    if state == "DONE":
        if args.current != row["candidate"]:
            return dict(status="STALE")
        return dict(status="ALREADY_DONE", candidate=row["candidate"])
    if args.action == "finish":
        if state != "ACTIVE":
            return dict(status="INVALID_STATE")
        db.execute("UPDATE qa_repairs SET state='DONE', candidate=? WHERE id=?", (args.current, args.id))
        return dict(status="DONE", candidate=args.current)

    if state == "ACTIVE":
        return dict(status="IN_PROGRESS")
    if args.current != row["source"]:
        return dict(status="STALE")
    if db.execute("SELECT 1 FROM qa_repairs WHERE resource=? AND state='ACTIVE'", (args.resource,)).fetchone():
        return dict(status="BUSY")
    db.execute("UPDATE qa_repairs SET state='ACTIVE' WHERE id=?", (args.id,))
    return dict(status="CLAIMED", source=row["source"])


def main():
    args = arguments()
    try:
        digest = None
        if args.action != "status":
            data = args.packet.read_bytes()
            if not data.strip():
                raise ValueError("Empty packet")
            digest = hashlib.sha256(data).hexdigest()
        mode = {"issue": "rwc", "status": "ro"}.get(args.action, "rw")
        uri = args.store.resolve().as_uri() + "?mode=" + mode
        with closing(sqlite3.connect(uri, uri=True, timeout=10)) as db:
            db.row_factory = sqlite3.Row
            with db:
                if args.action != "status":
                    # Serialize the current-state check and the reservation across processes.
                    db.execute("BEGIN IMMEDIATE")
                result = transition(db, args, digest)
    except (OSError, ValueError, sqlite3.Error) as error:
        print(json.dumps(dict(id=args.id, status="ERROR", detail=str(error))))
        return 2
    print(json.dumps({"id": args.id, **result}))
    return 0 if result["status"] in {"STATUS", "ISSUED", "CLAIMED", "DONE", "ALREADY_DONE", "CANCELLED"} else 3


if __name__ == "__main__":
    raise SystemExit(main())
