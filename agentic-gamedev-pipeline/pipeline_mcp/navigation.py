"""Small projections of the same snapshot used by command line and MCP."""

import json
import os
import stat
import tempfile
import time
from pathlib import PurePosixPath

from .catalog import ensure
from .languages import CODE
from .workspace import MAX_TEXT, digest, normalize, require

ROLES = ("orchestrator", "dev_lead", "engineer", "qa_lead", "qa", "reviewer")
VIEWS = (
    "modules",
    "tests",
    "files",
    "symbols",
    "assets",
    "links",
    "objects",
    "gaps",
    "impact",
    "dependencies",
    "entrypoints",
)


def page(rows, offset, limit):
    return {"items": rows[:limit], "next": offset + limit if len(rows) > limit else None}


def sql_page(db, query, args, offset, limit):
    rows = db.execute(query + " LIMIT ? OFFSET ?", (*args, limit + 1, offset))
    return page([dict(r) for r in rows], offset, limit)


def file_info(db, path):
    f = db.execute("SELECT * FROM files WHERE path=?", (normalize(path),)).fetchone()
    require(f, "Unknown path. Refresh or check scope")
    return f


def project_map(
    ws, view="modules", focus="", path="", role="engineer", offset=0, limit=12, depth=1, version=""
):
    require(
        view in VIEWS
        and role in ROLES
        and 0 <= offset
        and 1 <= limit <= 60
        and len(focus) <= 200
        and 1 <= depth <= 3,
        "Invalid map request",
    )
    ensure(ws)
    with ws.connect() as db:
        snap = db.execute("SELECT * FROM snapshot").fetchone()
        require(not version or snap["version"] == version, "Map changed. Restart the query")
        gaps = json.loads(snap["gaps"])
        header = dict(
            project=ws.key[:16],
            version=snap["version"],
            role=role,
            age_s=round(time.time() - snap["checked"], 1),
            view=view,
            omitted=len(gaps["issues"]) + gaps["excluded_count"],
            unresolved=gaps.get("unresolved"),
            warnings=gaps.get("warnings"),
        )
        if path:
            path = normalize(path)
            ws.path(path, evidence=True)
            f = file_info(db, path)
            header.update(path=path, sha=f["sha"], module=f["module"], warning=f["warning"])

        def query(q, *args):
            return sql_page(db, q, args, offset, limit)

        filt = "instr(lower(path||' '||module),lower(?))"
        if view == "modules":
            result = query(
                f"""SELECT module,count(*) files,sum(kind='source') sources,
                sum(kind NOT IN ('source','document','config','assembly')) assets,
                sum(lines) lines,sum(warning!='') warnings,
                min(CASE WHEN kind IN ('assembly','document') THEN path END) guide
                FROM files WHERE kind!='meta' AND {filt} GROUP BY module
                ORDER BY files DESC,module""",
                focus,
            )
        elif view == "dependencies":
            result = query(
                """SELECT a.module src_module,b.module dst_module,e.kind,
                  count(DISTINCT e.src) consumers,min(e.src) example
                  FROM edges e JOIN files a ON e.src=a.path JOIN files b ON e.dst=b.path
                  WHERE a.module!=b.module AND instr(lower(a.module||' '||b.module),lower(?))
                  GROUP BY a.module,b.module,e.kind
                  ORDER BY e.kind LIKE '%hint',consumers DESC,a.module,b.module,e.kind""",
                focus,
            )
        elif view == "tests":
            result = query(
                """SELECT path,module,kind,lines FROM files
                      WHERE kind IN ('source','document','config') AND
                      (lower('/'||path) GLOB '*/test*' OR lower(path) LIKE '%.spec.%'
                       OR lower(path) LIKE '%.test.%' OR lower(path) LIKE '%tests.cs'
                       OR lower(path) LIKE '%_test.py' OR lower('/'||path) LIKE '%/qa/%')
                      AND instr(lower(path||module),lower(?)) ORDER BY path""",
                focus,
            )
            header["basis"] = "naming hints, verify the runner, inputs and assertions"
        elif view == "entrypoints":
            result = query(
                """SELECT path,owner,name,line,kind FROM symbols WHERE
                  name IN ('Main','main','Awake','OnEnable','Start','Initialize','Boot','Configure',
                  'Register','install','setup','run','mount','onload','_ready')
                  AND instr(lower(path||owner||name),lower(?))
                  ORDER BY path,line""",
                focus,
            )
            header["basis"] = "naming hints, verify actual registration"
        elif view in ("files", "assets"):
            subset = (
                "kind NOT IN ('meta','source','document','assembly')"
                if view == "assets"
                else "kind!='meta'"
            )
            result = query(
                f"""SELECT path,kind,module,lines,warning,json_extract(info,'$.title') title,
                (SELECT count(*) FROM edges WHERE dst=files.path) inbound,
                (SELECT count(*) FROM edges WHERE src=files.path AND dst='') unknown
                FROM files WHERE {subset} AND {filt} ORDER BY lines DESC,path""",
                focus,
            )
        elif view == "symbols":
            result = query(
                """SELECT path,owner,name,kind,line,last,signature FROM symbols
                WHERE (?='' OR path=?) AND instr(lower(owner||' '||name||' '||path),lower(?))
                ORDER BY name=? COLLATE NOCASE DESC,kind='type' DESC,path,line,name""",
                path,
                path,
                focus,
                focus,
            )
        elif view == "gaps":
            header["issues"] = gaps["issues"][:5]
            header["excluded"] = gaps["excluded"][:5]
            result = query("""SELECT path,warning FROM files WHERE warning!=''
                UNION ALL SELECT src,kind||' '||detail||' @'||min(line) FROM edges
                WHERE dst='' GROUP BY src,kind,detail ORDER BY 1,2""")
        else:
            require(path, "Pass an indexed project-relative path")
            if view == "objects":
                obj = json.loads(f["info"])
                names = obj.get("objects", {})
                rows = [
                    {"id": k, **v}
                    for k, v in names.items()
                    if focus in (k, "") or focus.casefold() in v.get("name", "").casefold()
                ]
                rows += [
                    dict(src=a, field=b, dst=c, line=d, known=c in names)
                    for a, b, c, d in obj.get("local", [])
                    if not focus or focus in (a, c, b)
                ]
                result = page(rows[offset : offset + limit + 1], offset, limit)
            elif view == "impact":
                result = impact(db, path, depth, offset, limit)
            else:
                first = "dst=?" if role in {"qa", "qa_lead", "reviewer"} else "src=?"
                result = query(
                    f"""SELECT src,dst,kind,detail,min(line) line,count(*) sites
                    FROM edges WHERE (src=? OR dst=?) AND instr(lower(src||dst||kind||detail),lower(?))
                    GROUP BY src,dst,kind,detail ORDER BY dst='',({first}) DESC,kind,src,dst,detail""",
                    path,
                    path,
                    focus,
                    path,
                )
        return {**header, **result}


def impact(db, path, depth, offset, limit):
    visited = {path}
    front = [path]
    rows = []
    for distance in range(1, depth + 1):
        next_front = []
        for dst in front:
            for r in db.execute(
                """SELECT src,kind,line FROM edges WHERE dst=?
                      ORDER BY kind LIKE '%hint',src,line""",
                (dst,),
            ):
                if r["src"] in visited:
                    continue
                visited.add(r["src"])
                next_front.append(r["src"])
                rows.append(
                    dict(path=r["src"], via=dst, kind=r["kind"], line=r["line"], distance=distance)
                )
                if len(rows) > offset + limit:
                    return page(rows[offset:], offset, limit)
        front = next_front
    return page(rows[offset:], offset, limit)


def trace(ws, terms, limit=24, offset=0):
    require(
        1 <= len(terms) <= 12
        and all(isinstance(s, str) and 1 <= len(s) <= 100 and "\n" not in s for s in terms)
        and 1 <= limit <= 60
        and offset >= 0,
        "Invalid terms or page",
    )
    ensure(ws)
    hits = []
    issues = []
    with ws.connect() as db:
        version = db.execute("SELECT version FROM snapshot").fetchone()[0]
        for row in db.execute("SELECT path,sha FROM files WHERE kind='source' ORDER BY path"):
            try:
                raw = ws.read(row["path"])
            except (ValueError, UnicodeError):
                issues.append(row["path"])
                continue
            require(digest(raw) == row["sha"], "STALE_INDEX. Refresh before continuing")
            lines = raw.decode("utf-8-sig").splitlines()
            for n, line in enumerate(lines, 1):
                matched = [s for s in terms if s in line]
                if not matched:
                    continue
                sym = db.execute(
                    """SELECT owner,name FROM symbols WHERE path=? AND line<=? AND last>=?
                            ORDER BY stop-start LIMIT 1""",
                    (row["path"], n, n),
                ).fetchone()
                hits.append(
                    dict(
                        path=row["path"],
                        line=n,
                        terms=matched,
                        inside=".".join(filter(None, sym)) if sym else "",
                    )
                )
                if len(hits) > offset + limit:
                    return dict(
                        version=version, skipped=issues[:5], **page(hits[offset:], offset, limit)
                    )
    return dict(version=version, skipped=issues[:5], **page(hits[offset:], offset, limit))


def source(ws, path, first=1, count=60, symbol="", sha=""):
    require(first >= 1 and 1 <= count <= 180, "Invalid source range")
    path = normalize(path)
    ensure(ws)
    with ws.connect() as db:
        row = file_info(db, path)
        raw = ws.read(path)
        key = digest(raw)
        require(key == row["sha"] and (not sha or key == sha), "Source changed. Refresh first")
        if symbol:
            results = db.execute(
                "SELECT * FROM symbols WHERE path=? AND name=?", (path, symbol)
            ).fetchall()
            require(len(results) == 1, "Missing or ambiguous name. Select lines from symbols")
            first = results[0]["line"]
            count = min(count, results[0]["last"] - first + 1)
        lines = raw.splitlines(keepends=True)
        require(first <= len(lines), "No such line")
        start = sum(map(len, lines[: first - 1]))
        data = b"".join(lines[first - 1 : first - 1 + count])
        require(len(data) <= 48000, "Reduce source range")
        return dict(
            path=path,
            sha=key,
            first=first,
            start=start,
            stop=start + len(data),
            text=data.decode("utf8"),
        )


def patch(ws, path, sha, start, stop, replace):
    require(ws.edits, "Server has no product write grant")
    require(
        PurePosixPath(path).suffix.lower() in CODE
        and isinstance(replace, str)
        and len(replace.encode()) <= 48000,
        "Only bounded source edits allowed",
    )
    with ws.connect(True):
        p = ws.path(path)
        raw = ws.read(path)
        require(
            digest(raw) == sha and 0 <= start <= stop <= len(raw) and stop - start <= 48000,
            "Invalid range or changed source",
        )
        before, after = raw[:start], raw[stop:]
        before.decode("utf8")
        after.decode("utf8")
        result = before + replace.encode("utf8") + after
        require(
            b"\x00" not in result
            and len(result) <= MAX_TEXT
            and raw.startswith(b"\xef\xbb\xbf") == result.startswith(b"\xef\xbb\xbf"),
            "Invalid encoding, BOM or size",
        )
        require(result != raw, "Empty edit")
        mode = p.stat().st_mode
        require(mode & stat.S_IWUSR, "Read-only source")
        fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=".pipeline-")
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(result)
                stream.flush()
                os.fsync(stream.fileno())
            os.chmod(tmp, stat.S_IMODE(mode))
            require(digest(ws.read(path)) == sha, "Changed source")
            os.replace(tmp, p)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
    ws.last_scan = 0.0
    return dict(path=path, sha=digest(result), refresh_required=True)
