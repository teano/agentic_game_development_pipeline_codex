"""Answer compatible inspections and inbox pages in one verified read transaction."""

from contextlib import ExitStack
from copy import deepcopy
from functools import cache

from . import inspection, workflow
from .batch import HeldInputs
from .current import Audit
from .workspace import require


def _query(item):
    require(isinstance(item, dict), "Expected a read query")
    workflow.token(item.get("run"))
    query = item.copy()
    if "role" in query:
        require(query.keys() <= {"run", "role", "after", "limit"}, "Invalid inbox fields")
        inspection._validate_inbox(query["role"], query.get("after", 0), query.get("limit", 10))
    else:
        require(query.keys() <= {"run", "tasks"}, "Invalid inspection fields")
        if "tasks" in query:
            query["tasks"] = inspection._task_names(query["tasks"])
    return query


def read_batch(ws, items):
    """Keep caller order and isolate each answer, even for overlapping or repeated queries."""
    require(isinstance(items, list) and 1 <= len(items) <= 24, "Expected 1 to 24 read queries")
    queries = [_query(item) for item in items]
    run = queries[0]["run"]
    require(all(q["run"] == run for q in queries), "Expected one run")
    with ExitStack() as holds:
        inputs = HeldInputs(ws, holds)
        with ws.connect(before_commit=inputs.verify) as db:
            return _views(inputs, db, run, queries)


def _views(inputs, db, run, queries):
    state = workflow.load(db, run)
    cursors = [q.get("after", 0) for q in queries]
    require(max(cursors) <= state["seq"], "Cursor past the end of this run")
    wanted = {name for name, task in state["tasks"].items() if task["rev"]}
    latest = inspection._latest(db, run, wanted, min(cursors))
    selections = []
    targets = set()
    full = False
    for query in queries:
        if "role" in query:
            after = query.get("after", 0)
            names = inspection._pending(state, latest, query["role"], after)
            targets.update(names[: query.get("limit", 10)])
        else:
            names = query.get("tasks", state["order"])
            require(set(names) <= state["tasks"].keys(), "Unknown task")
            full |= "tasks" not in query
            targets.update(names)
        selections.append((query, names))

    audit = Audit(inputs, state, workflow.summary, None if full else targets, run=run)

    @cache
    def card(name):
        return inspection._card(inputs, state, name, audit, latest)

    rows = []
    for query, names in selections:
        if "role" in query:
            result = inspection._inbox_view(
                db, state=state, audit=audit, pending=names, card=card, **query
            )
        else:
            result = inspection._task_view(
                run, state, audit, names, "tasks" not in query, card
            )
        rows.append(dict(query=query, result=deepcopy(result)))
    return {"items": rows}
