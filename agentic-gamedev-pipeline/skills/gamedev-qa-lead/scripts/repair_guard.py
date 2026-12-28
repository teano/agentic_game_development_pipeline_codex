#!/usr/bin/env python3
"""Reserve repairs in a shared local evidence directory.

Lead: issue with --source VERSION. Engineer: claim with --current VERSION,
then finish with --current RESULT. All three use the same immutable --packet
file, --resource and --owner. Only CLAIMED starts a write under existing
authority. Use status for recovery. Cancel only after reconciling stopped work.
Across chats, bind a quiescent resource with --session and --epoch (expected
current generation, zero on first adoption). For bound resources every write
requires the matching --session and --epoch. Read scope to reconcile a handoff.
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
    for action in ("scope", "bind", "issue", "claim", "finish", "status", "cancel"):
        sub = commands.add_parser(action)
        sub.add_argument("store", type=Path, help="shared path to a local SQLite file")
        sub.add_argument("store_key", type=identifier,
                         metavar="resource" if action in ("bind", "scope") else "id")
        if action not in ("scope", "status"):
            sub.add_argument("--session", type=identifier, required=action == "bind")
            sub.add_argument("--epoch", type=int, required=action == "bind")
        if action == "bind":
            sub.add_argument("--quiescent", action="store_true", required=True,
                             help="confirm prior work and external jobs have stopped")
        if action not in ("scope", "bind", "status"):
            sub.add_argument("--owner", required=True, type=identifier, help="assigned engineer handle")
            sub.add_argument("--resource", required=True, type=identifier, help="canonical exclusive resource ID")
            sub.add_argument("--packet", required=True, type=Path, help="immutable repair request file")
        if action == "issue":
            sub.add_argument("--source", required=True, type=identifier)
        if action in ("claim", "finish"):
            sub.add_argument("--current", required=True, type=identifier, help="observed candidate identity")
    args = parser.parse_args()
    if args.action in ("bind", "scope"):
        args.resource = args.store_key
    else:
        args.id = args.store_key
    if args.action not in ("status", "scope"):
        if (args.session is None) != (args.epoch is None) or (args.epoch is not None and args.epoch < 0):
            parser.error("Supply --session and a nonnegative --epoch together")
    return args


def scope(db, resource):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='qa_owners'").fetchone():
        return None, 0
    row = db.execute("SELECT session, epoch FROM qa_owners WHERE resource=?", (resource,)).fetchone()
    return tuple(row) if row else (None, 0)


def enable_scopes(db):
    """Upgrade on first bind only. Old clients cannot mutate bound resources."""
    db.execute("""CREATE TABLE IF NOT EXISTS qa_owners (
        resource TEXT PRIMARY KEY, session TEXT NOT NULL, epoch INTEGER NOT NULL)""")
    columns = {r["name"] for r in db.execute("PRAGMA table_info(qa_repairs)")}
    if "epoch" not in columns:
        db.execute("ALTER TABLE qa_repairs ADD COLUMN epoch INTEGER NOT NULL DEFAULT 0")
    if "revision" not in columns:
        db.execute("ALTER TABLE qa_repairs ADD COLUMN revision INTEGER NOT NULL DEFAULT 0")
    # Old clients omit epoch on insert and never advance revision on update.
    db.execute("""CREATE TRIGGER IF NOT EXISTS qa_bound_insert BEFORE INSERT ON qa_repairs
        WHEN EXISTS (SELECT 1 FROM qa_owners WHERE resource=NEW.resource AND epoch<>NEW.epoch)
        BEGIN SELECT RAISE(ABORT, 'Bound resource requires a current client and session'); END""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS qa_bound_update BEFORE UPDATE ON qa_repairs
        WHEN NEW.revision<>OLD.revision+1
         AND EXISTS (SELECT 1 FROM qa_owners WHERE resource=OLD.resource)
        BEGIN SELECT RAISE(ABORT, 'Bound resource requires a current client and session'); END""")


def change_state(db, key, epoch, state, candidate=None):
    if epoch:
        db.execute("""UPDATE qa_repairs SET state=?, candidate=?, revision=revision+1
                      WHERE id=? AND epoch=?""", (state, candidate, key, epoch))
    else:
        db.execute("UPDATE qa_repairs SET state=?, candidate=? WHERE id=?", (state, candidate, key))


def bind(db, args, owner, epoch):
    if args.session == owner:
        return dict(status="UNCHANGED", epoch=epoch)
    if db.execute("SELECT 1 FROM qa_repairs WHERE resource=? AND state='ACTIVE'",
                  (args.resource,)).fetchone():
        return dict(status="BUSY")
    # Retire undelivered attempts in the same transaction. Never recycle their IDs.
    retired = db.execute("""UPDATE qa_repairs SET state='CANCELLED', revision=revision+1
                            WHERE resource=? AND state='ISSUED'""", (args.resource,)).rowcount
    db.execute("""INSERT INTO qa_owners(resource, session, epoch) VALUES(?,?,?)
                  ON CONFLICT(resource) DO UPDATE SET session=excluded.session, epoch=excluded.epoch""",
               (args.resource, args.session, epoch + 1))
    return dict(status="BOUND", session=args.session, epoch=epoch + 1, retired=retired)


def transition(db, args, digest):
    if args.action in ("issue", "bind"):
        db.execute("""CREATE TABLE IF NOT EXISTS qa_repairs (
            id TEXT PRIMARY KEY, resource TEXT NOT NULL, owner TEXT NOT NULL,
            packet TEXT NOT NULL, source TEXT NOT NULL, candidate TEXT,
            state TEXT NOT NULL CHECK(state IN ('ISSUED','ACTIVE','DONE','CANCELLED')))""")
        db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS qa_one_writer
                      ON qa_repairs(resource) WHERE state='ACTIVE'""")

    if args.action != "status":
        owner, epoch = scope(db, args.resource)
        if args.action == "scope":
            return dict(status="SCOPE", session=owner, epoch=epoch)
        if args.action == "bind":
            if args.epoch != epoch:
                return dict(status="STALE_SCOPE")
            enable_scopes(db)
            return bind(db, args, owner, epoch)
        if (owner, epoch if owner is not None else None) != (args.session, args.epoch):
            return dict(status="STALE_SCOPE")

    row = db.execute("SELECT * FROM qa_repairs WHERE id=?", (args.id,)).fetchone()
    if args.action == "status":
        return dict(status="STATUS", **dict(row)) if row else dict(status="UNKNOWN")

    identity = (args.resource, args.owner, digest)
    if row is None:
        if args.action != "issue":
            return dict(status="UNKNOWN")
        if epoch:
            db.execute("""INSERT INTO qa_repairs(id,resource,owner,packet,source,state,epoch)
                          VALUES(?,?,?,?,?,'ISSUED',?)""", (args.id, *identity, args.source, epoch))
        else:
            db.execute("""INSERT INTO qa_repairs(id,resource,owner,packet,source,state)
                          VALUES(?,?,?,?,?,'ISSUED')""", (args.id, *identity, args.source))
        return dict(status="ISSUED")

    if identity != (row["resource"], row["owner"], row["packet"]):
        return dict(status="CONFLICT")
    if epoch and row["epoch"] != epoch:
        return dict(status="STALE_SCOPE")
    state = row["state"]
    if state == "CANCELLED":
        return dict(status="INVALID_STATE")
    if args.action == "issue":
        return dict(status="DUPLICATE" if args.source == row["source"] else "CONFLICT")
    if args.action == "cancel":
        if state == "DONE":
            return dict(status="INVALID_STATE")
        change_state(db, args.id, epoch, "CANCELLED")
        return dict(status="CANCELLED")
    if state == "DONE":
        if args.current != row["candidate"]:
            return dict(status="STALE")
        return dict(status="ALREADY_DONE", candidate=row["candidate"])
    if args.action == "finish":
        if state != "ACTIVE":
            return dict(status="INVALID_STATE")
        change_state(db, args.id, epoch, "DONE", args.current)
        return dict(status="DONE", candidate=args.current)

    if state == "ACTIVE":
        return dict(status="IN_PROGRESS")
    if args.current != row["source"]:
        return dict(status="STALE")
    if db.execute("SELECT 1 FROM qa_repairs WHERE resource=? AND state='ACTIVE'", (args.resource,)).fetchone():
        return dict(status="BUSY")
    change_state(db, args.id, epoch, "ACTIVE")
    return dict(status="CLAIMED", source=row["source"])


def main():
    args = arguments()
    key = {"resource" if args.action in ("scope", "bind") else "id": args.store_key}
    try:
        digest = None
        if args.action not in ("status", "bind", "scope"):
            data = args.packet.read_bytes()
            if not data.strip():
                raise ValueError("Empty packet")
            digest = hashlib.sha256(data).hexdigest()
        mode = {"issue": "rwc", "bind": "rwc", "status": "ro", "scope": "ro"}.get(args.action, "rw")
        uri = args.store.resolve().as_uri() + "?mode=" + mode
        with closing(sqlite3.connect(uri, uri=True, timeout=10)) as db:
            db.row_factory = sqlite3.Row
            with db:
                if mode != "ro":
                    # Serialize the current-state check and the reservation across processes.
                    db.execute("BEGIN IMMEDIATE")
                result = transition(db, args, digest)
    except (OSError, ValueError, sqlite3.Error) as error:
        print(json.dumps(dict(**key, status="ERROR", detail=str(error))))
        return 2
    print(json.dumps({**key, **result}))
    accepted = {"SCOPE", "BOUND", "UNCHANGED", "STATUS", "ISSUED", "CLAIMED", "DONE",
                "ALREADY_DONE", "CANCELLED"}
    return 0 if result["status"] in accepted else 3


if __name__ == "__main__":
    raise SystemExit(main())
