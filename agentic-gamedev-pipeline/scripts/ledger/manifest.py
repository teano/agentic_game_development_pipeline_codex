"""Reconcile submitted files with the owner's explicit paths, within workspace scope."""

import os
import stat

from .workspace import Rejected, hidden_or_link, linked, normalize, require


def inventory(ws, areas, *, opening=False):
    """List regular files only. A future path may be absent until the first submission."""
    ws.check_root()
    files = set()
    for area in areas:
        require(ws.allows(area), "Area outside configured scope")
        # Inspect each ancestor before descending, including the root of a declared tree.
        path = ws.root
        try:
            for part in area.split("/"):
                path /= part
                info = path.lstat()
                require(not hidden_or_link(info) and not linked(path), "Hidden or linked area")
                if stat.S_ISDIR(info.st_mode):
                    require(not (path / ".git").exists(), "Nested checkout refused")
        except FileNotFoundError:
            if opening:
                continue
            raise Rejected(f"Missing declared area: {area}") from None
        pending = [path]
        found = False
        while pending:
            current = pending.pop()
            rel = normalize(current.relative_to(ws.root).as_posix())
            info = current.lstat()
            require(not hidden_or_link(info) and not linked(current), "Hidden or linked area")
            if stat.S_ISDIR(info.st_mode):
                require(not (current / ".git").exists(), "Nested checkout refused")
                pending.extend(current.iterdir())
            else:
                # Apply the same alias, link, scope and checkout checks as for explicit files.
                source = ws.path(rel)
                files.add(source.relative_to(ws.root).as_posix())
                require(len(files) <= 500, "More than 500 inputs. Narrow the declared areas")
                found = True
        require(opening or found, f"Empty declared area: {area}")
    return sorted(files)


def complete(ws, task, files):
    # Keep additions outside declared areas pinned across repairs. Never infer that
    # dropping a path from a subsequent submission constitutes approval to delete it.
    # Legacy areas were informational. Exact file entries will be verified by
    # hash and canonical path, so only directories and missing entries need a scan.
    pending = [area for area in task["areas"] if area not in files]
    required = set(inventory(ws, pending)) if "baseline" in task and pending else set()
    if pending and "baseline" in task and hasattr(ws, "watch_inventory"):
        ws.watch_inventory(pending, required.copy())
    required.update(task.get("baseline", ()))
    required.update(task["files"])
    missing = required.difference(files)
    if missing:
        raise Rejected(
            f"Incomplete candidate: {min(missing)}. Include all inputs or reconcile deletions "
            "in a new authorized run"
        )


def parents(paths):
    """Include every component above a file, not just its immediate directory."""
    result = set()
    for path in paths:
        while (path := os.path.dirname(path)) and path not in result:
            result.add(path)
    return result


def shared_conflict(state, files):
    """An independent task may read the same bytes, but cannot supersede an acceptance."""
    proposed = {os.path.normcase(p): (p, sha) for p, sha in files.items()}
    folders = parents(proposed)
    for name, earlier in state["tasks"].items():
        if earlier["phase"] != "ACCEPTED":
            continue
        previous = {os.path.normcase(p): (p, sha) for p, sha in earlier["files"].items()}
        directories = (
            tuple(os.path.normcase(area + "/") for area in earlier["areas"])
            if "baseline" in earlier
            else ()
        )
        # A file replacing an ancestor directory (or vice versa) also drops an input.
        conflict = (
            not folders.isdisjoint(previous)
            or not parents(previous).isdisjoint(proposed)
            or any(proposed[k] != previous[k] for k in proposed.keys() & previous.keys())
            or any(k.startswith(directories) for k in proposed.keys() - previous.keys())
        )
        if conflict:
            return name
    return None


def check_shared(state, files):
    name = shared_conflict(state, files)
    require(
        name is None,
        f"Shared input changed for {name}. Restore the accepted version or combine "
        "the changes and recheck both tasks in a new authorized run",
    )
