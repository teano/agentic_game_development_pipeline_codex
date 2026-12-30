"""Incremental, checkout-scoped source inventory. Resolve only explicit or labelled hints."""

import json
import posixpath
import time
from collections import defaultdict
from pathlib import PurePosixPath

from .languages import CODE, MEDIA, SUPPORTED, UNITY, parse
from .workspace import MAX_TEXT, digest, encode, fingerprint, require

PARSER_VERSION = 3


def family(path):
    ext = PurePosixPath(path).suffix.lower()
    return ext if ext in {".cs", ".py"} else "web"


def kind(path):
    ext = PurePosixPath(path).suffix.lower()
    if ext in CODE:
        return "source"
    if ext in UNITY:
        return "scene" if ext == ".unity" else ext[1:]
    if ext in MEDIA:
        return "media"
    return {".md": "document", ".meta": "meta", ".asmdef": "assembly", ".asmref": "assembly"}.get(
        ext, "config"
    )


def file_stamp(s):
    return f"{s.st_mtime_ns}:{s.st_size}:{s.st_ctime_ns}"


def inventory(ws):
    ws.gaps.clear()
    return {path: (p, file_stamp(st)) for path, p, st in ws.walk() if p.suffix.lower() in SUPPORTED}


def store_file(ws, db, rel, p, stamp, old):
    warning, data, symbols, lines = "", {}, [], 0
    if kind(rel) == "media" or p.stat().st_size > MAX_TEXT:
        checksum = ws.hash_file(rel)
        if kind(rel) != "media":
            warning = "too large for text index"
    else:
        raw = p.read_bytes()
        checksum = digest(raw)
        if old is None or old["sha"] != checksum:
            lines = raw.count(b"\n") + int(bool(raw) and not raw.endswith(b"\n"))
            try:
                symbols, data, warning = parse(rel, raw)
                encode(data).encode("utf-8")
            except (ValueError, SyntaxError, RecursionError, UnicodeError):
                data, symbols = {}, []
                warning = "unsupported or invalid format"
    require(file_stamp(p.stat()) == stamp, "Source changed while indexing. Refresh again")
    if old and old["sha"] == checksum:
        db.execute("UPDATE files SET stamp=? WHERE path=?", (stamp, rel))
        return False
    db.execute("DELETE FROM files WHERE path=?", (rel,))
    db.execute(
        "INSERT INTO files VALUES (?,?,?,?,?,?,?,?)",
        (rel, stamp, checksum, kind(rel), "", encode(data), lines, warning),
    )
    db.executemany("INSERT INTO symbols VALUES(?,?,?,?,?,?,?,?,?)", [(rel, *s) for s in symbols])
    return True


def rebuild_graph(db):
    data = {x["path"]: json.loads(x["info"]) for x in db.execute("SELECT path,info FROM files")}
    guids, assemblies, resources, names = (defaultdict(set) for _ in range(4))
    owner_dirs = defaultdict(set)
    gaps = []
    for path, info in data.items():
        p = PurePosixPath(path)
        if path.endswith(".meta") and "guid" in info:
            guids[info["guid"]].add(path[:-5])
        if "assembly" in info:
            if p.suffix == ".asmdef":
                assemblies[info["assembly"]].add(path)
            owner_dirs[str(p.parent)].add(path)
        if p.name in {"package.json", "pyproject.toml", "project.godot"}:
            owner_dirs[str(p.parent)].add(path)
        if "Resources" in p.parts[:-1] and not path.endswith(".meta"):
            key = PurePosixPath(*p.parts[p.parts.index("Resources") + 1 :]).with_suffix("")
            resources[str(key)].add(path)
    for r in db.execute("SELECT path,name FROM symbols WHERE kind='type'"):
        names[(family(r["path"]), r["name"])].add(r["path"])
    modules = {}
    for path in data:
        p = PurePosixPath(path)
        marker = next((owner_dirs[str(d)] for d in p.parents if str(d) in owner_dirs), None)
        if marker and len(marker) == 1:
            owner = next(iter(marker))
            module = data[owner].get("assembly", str(PurePosixPath(owner).parent))
            if module.startswith("GUID:"):
                targets = guids.get(module[5:].lower(), set())
                if len(targets) == 1:
                    module = data.get(next(iter(targets)), {}).get("assembly", module)
        elif "Modules" in p.parts and p.parts.index("Modules") + 1 < len(p.parts) - 1:
            module = next(
                (part for part in reversed(p.parts[:-1]) if part.endswith("Module")),
                p.parts[p.parts.index("Modules") + 1],
            )
        else:
            module = p.parts[0] if len(p.parts) > 1 else "."
        modules[path] = module
    db.executemany("UPDATE files SET module=? WHERE path=?", ((m, p) for p, m in modules.items()))
    partial = defaultdict(set)
    for r in db.execute("SELECT path,owner,name,signature FROM symbols WHERE kind='type'"):
        if "partial" in r["signature"].split():
            partial[(modules[r["path"]], r["owner"])].add(r["path"])
    db.execute("DELETE FROM edges")
    edges = set()
    grouped_types = {frozenset(parts) for parts in partial.values() if len(parts) > 1}
    for (_, owner), pieces in partial.items():
        for path in pieces:
            for other in pieces - {path}:
                edges.add((path, other, "partial_hint", owner, 0))
    for path, info in data.items():
        for owner, field, target, where in info.get("local", []):
            if target not in info.get("objects", {}):
                edges.add((path, "", "unresolved_fileID", f"#{owner} {field} -> {target}", where))
        for k, token, line, *more in info.get("links", []):
            found = set()
            if k == "serialized":
                found = guids.get(token, set())
            elif k == "assembly":
                found = (
                    guids.get(token[5:].lower(), set())
                    if token.startswith("GUID:")
                    else assemblies.get(token, set())
                )
            elif k == "type_hint":
                found = names.get((family(path), token), set())
                if not found or path in found:
                    continue
                if len(found) > 1 and frozenset(found) in grouped_types:
                    for part in found:
                        edges.add((path, part, "type_hint", token, line))
                    continue
            elif k == "resource_hint":
                if token.startswith("res://"):
                    found = {token[6:]}
                elif more and more[0] == "Resources.LoadAll":
                    matches = [
                        dest
                        for key, paths in resources.items()
                        if key == token or key.startswith(token.rstrip("/") + "/")
                        for dest in paths
                    ]
                    if matches:
                        edges.update(
                            (path, dest, k, more[0] + " " + token[:150], line)
                            for dest in matches
                            if dest != path
                        )
                        continue
                elif more and more[0].startswith("Resources."):
                    found = resources.get(token, set())
            elif k in {"import", "python", "python_submodule_hint"}:
                folder = posixpath.dirname(path)
                if k.startswith("python"):
                    n = len(token) - len(token.lstrip("."))
                    token = "../" * max(n - 1, 0) + token[n:].replace(".", "/")
                    if not n:
                        folder = ""
                stem = posixpath.normpath(posixpath.join(folder, token))
                suffixes = (
                    (".py", "/__init__.py")
                    if k.startswith("python")
                    else (
                        "",
                        ".js",
                        ".jsx",
                        ".tsx",
                        ".ts",
                        ".mjs",
                        "/index.js",
                        "/index.ts",
                        "/index.tsx",
                    )
                )
                found = {stem + s for s in suffixes if stem + s in data}
                if k == "python_submodule_hint" and not found:
                    continue
            detail = ((more[0] + " ") if more else "") + token[:150]
            if len(found) == 1 and next(iter(found)) in data:
                dst = next(iter(found))
                if dst != path:
                    edges.add((path, dst, k, detail, line))
            else:
                code = "ambiguous" if len(found) > 1 else "unresolved"
                edges.add((path, "", code + "_" + k, detail, line))
    db.executemany("INSERT INTO edges VALUES(?,?,?,?,?)", sorted(edges))
    for guid, paths in guids.items():
        if len(paths) > 1:
            gaps.append("duplicate GUID " + guid)
    gaps.extend("ambiguous module " + d for d, owners in owner_dirs.items() if len(owners) > 1)
    return gaps


def refresh(ws, strict=False):
    started = time.perf_counter()
    with ws.connect(True) as db:
        prev = db.execute("SELECT * FROM snapshot").fetchone()
        prior = json.loads(prev["gaps"]) if prev else {}
        if prior.get("parser") != PARSER_VERSION:
            db.execute("DELETE FROM files")
            prev = None
        old = {r["path"]: r for r in db.execute("SELECT path,stamp,sha FROM files")}
        current = inventory(ws)
        changed = 0
        for rel, (p, stamp) in current.items():
            row = old.pop(rel, None)
            if strict or not row or row["stamp"] != stamp:
                changed += store_file(ws, db, rel, p, stamp, row)
        db.executemany("DELETE FROM files WHERE path=?", [(p,) for p in old])
        if changed or old or not prev or strict:
            issues = rebuild_graph(db)
            inventory_id = fingerprint(
                [tuple(r) for r in db.execute("SELECT path,sha FROM files ORDER BY path")]
            )
        else:
            issues = prior["issues"]
            inventory_id = prior["inventory_id"]
        excluded = sorted(ws.gaps)
        version = fingerprint([PARSER_VERSION, inventory_id, sorted(issues), excluded])
        gaps = {
            "issues": sorted(issues),
            "excluded": excluded,
            "excluded_count": len(excluded),
            "inventory_id": inventory_id,
            "parser": PARSER_VERSION,
            "unresolved": db.execute("SELECT COUNT(*) FROM edges WHERE dst=''").fetchone()[0],
            "warnings": db.execute("SELECT COUNT(*) FROM files WHERE warning!=''").fetchone()[0],
        }
        if strict or changed or old:
            require(
                inventory(ws) == current and sorted(ws.gaps) == excluded,
                "Project changed during scan. Refresh again",
            )
        db.execute(
            "INSERT OR REPLACE INTO snapshot VALUES (1,?,?,?)", (version, encode(gaps), time.time())
        )
        stats = dict(
            version=version,
            files=db.execute("SELECT COUNT(*) FROM files").fetchone()[0],
            changed=changed,
            removed=len(old),
            symbols=db.execute("SELECT COUNT(*) FROM symbols").fetchone()[0],
            relations=db.execute("SELECT COUNT(*) FROM edges WHERE dst!=''").fetchone()[0],
            unresolved=db.execute("SELECT COUNT(*) FROM edges WHERE dst=''").fetchone()[0],
            warnings=db.execute("SELECT COUNT(*) FROM files WHERE warning!=''").fetchone()[0],
            gaps=len(issues) + len(ws.gaps),
            strict=strict,
        )
    ws.last_scan = time.monotonic()
    ws.last_version = version
    return dict(**stats, elapsed_ms=round((time.perf_counter() - started) * 1000, 1))


def ensure(ws):
    if time.monotonic() - ws.last_scan >= 2 or not ws.last_version:
        refresh(ws)
