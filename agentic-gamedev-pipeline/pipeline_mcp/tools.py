"""Shared command and MCP contracts. All operations stay bound to the startup checkout."""

from . import navigation, workflow
from .catalog import refresh
from .workspace import require


def operations(ws):
    def workspace_status() -> dict:
        """Check the exact root, configured scope, tool capabilities and last index before use."""
        with ws.connect() as db:
            row = db.execute("SELECT version,checked FROM snapshot").fetchone()
        return dict(
            root=str(ws.root),
            scope=ws.includes,
            project=ws.key[:16],
            snapshot=dict(row) if row else None,
            product_edits=ws.edits,
            storage="local",
            format=1,
        )

    def refresh_index(strict: bool = False) -> dict:
        """Refresh after edits. Strict hashes all supported inputs, including unchanged timestamps."""
        return refresh(ws, strict)

    def repo_map(
        view: str = "modules",
        focus: str = "",
        path: str = "",
        role: str = "engineer",
        offset: int = 0,
        limit: int = 12,
        depth: int = 1,
        version: str = "",
    ) -> dict:
        """View modules/dependencies/entrypoints/files/symbols/assets/tests/gaps by focus or links/objects/impact by file path.
        Impact follows incoming references up to depth 3. Hints are not runtime evidence.
        Use version on subsequent pages. Check freshness after writes."""
        return navigation.project_map(ws, view, focus, path, role, offset, limit, depth, version)

    def inspect_skeleton(path: str, offset: int = 0, limit: int = 30) -> dict:
        """Return declarations and spans in one source. Use repo_map symbols for other parts."""
        return navigation.project_map(ws, "symbols", path=path, offset=offset, limit=limit)

    def read_source(
        path: str, first: int = 1, count: int = 60, symbol: str = "", sha: str = ""
    ) -> dict:
        """Read bounded UTF-8 lines or a single unambiguous declaration and its byte range."""
        return navigation.source(ws, path, first, count, symbol, sha)

    def trace_terms(terms: list[str], limit: int = 24, offset: int = 0) -> dict:
        """Batch up to twelve literal searches with enclosing declarations. Hints only."""
        return navigation.trace(ws, terms, limit, offset)

    def patch_byte_range(path: str, sha: str, start: int, stop: int, replace: str) -> dict:
        """Replace one UTF-8 span in authorized source, with an exclusive writer and expected SHA."""
        return navigation.patch(ws, path, sha, start, stop, replace)

    def plan_get_active(run: str, task: str = "", limit: int = 5, offset: int = 0) -> dict:
        """Get eligible tasks or one current task with evidence status and dependency blockers."""
        return workflow.active(ws, run, task, limit, offset)

    def plan_update_step(
        run: str,
        request_id: str,
        role: str,
        action: str,
        task: str = "",
        rev: int = 0,
        generation: int = 1,
        note: str = "",
        files: list[str] | None = None,
        observed: str = "",
        reports: list[dict] | None = None,
        steps: list[dict] | None = None,
        plan: str = "",
        event: int = 0,
        plan_sha: str = "",
    ) -> dict:
        """Record an authorized decision with stable request_id. owner: open/recover/accept/return,
        dev: begin/submit/retest, qa: review. Receiver: ack. Never grants authority.
        File-backed open requires approved plan_sha. Open steps [{id,goal,after,areas,checks}]. Review reports [{id,status,observation,files,automated}].
        Submit files bind the candidate. Review, return and accept require observed=candidate. Machine receipts must include the current trial."""
        return workflow.change(
            ws,
            run,
            request_id,
            role,
            action,
            task,
            rev,
            generation,
            note,
            files,
            observed,
            reports,
            steps,
            plan,
            event,
            plan_sha,
        )

    def handoffs(
        run: str, role: str = "", after: int = 0, limit: int = 10, detail: bool = False
    ) -> dict:
        """Read history after a sequence or pending current deliveries for dev/qa/owner.
        Use on handoff or recovery, never for polling. Does not send a message."""
        return workflow.events(ws, run, role, after, limit, detail)

    def evidence_summary(
        run: str, task: str, detail: bool = False, offset: int = 0, limit: int = 20
    ) -> dict:
        """Revalidate submitted files. Detail adds versioned checks, observations and proof paths."""
        return workflow.evidence(ws, run, task, detail, offset, limit)

    def task_context(run: str, task: str, role: str = "engineer", limit: int = 6) -> dict:
        """One handoff packet with current work and a role-specific local map of declared areas."""
        require(1 <= limit <= 12 and role in navigation.ROLES, "Invalid role or limit")
        state = workflow.active(ws, run, task)
        row = state["items"][0]
        paths = row["areas"] or row["files"]

        def verify_snapshot():
            if not row["candidate"]:
                return True
            from pathlib import PurePosixPath

            from .languages import SUPPORTED

            with ws.connect() as db:
                t = workflow.load(db, run)["tasks"][task]
                for path, sha in t["files"].items():
                    if PurePosixPath(path).suffix.lower() in SUPPORTED:
                        indexed = db.execute(
                            "SELECT sha FROM files WHERE path=?", (path,)
                        ).fetchone()
                        if not indexed or indexed["sha"] != sha:
                            return False
                return True

        if row["phase"] in {"QA", "HOLD", "ACCEPTED"}:
            require(row["current"], "Candidate drift. Reconcile before using task context")
            if not verify_snapshot():
                refresh(ws, True)
                require(verify_snapshot(), "Candidate missing from map. Check index scope")
        defaults = {
            "engineer": "symbols",
            "qa": "links",
            "reviewer": "impact",
            "dev_lead": "links",
            "qa_lead": "impact",
            "orchestrator": "modules",
        }
        view = defaults[role]
        maps = []
        for p in paths[:3]:
            try:
                if view == "modules":
                    maps.append(navigation.project_map(ws, view, role=role, limit=limit))
                    break
                maps.append(
                    navigation.project_map(ws, view, path=p, role=role, limit=limit, depth=2)
                )
            except (ValueError, OSError) as exc:
                maps.append(dict(path=p, unavailable=str(exc)[:150]))
        snapshots = {x["version"] for x in maps if "version" in x}
        require(len(snapshots) <= 1, "Map changed while assembling task context")
        if row["phase"] in {"QA", "HOLD", "ACCEPTED"}:
            require(verify_snapshot(), "STALE_INDEX. Retry task context")
        latest = workflow.active(ws, run, task)
        require(
            latest["items"] == state["items"] and latest["plan_current"] == state["plan_current"],
            "Assignment changed. Read the current task again",
        )
        return dict(state=latest, maps=maps, remaining_areas=paths[3:])

    tools = [
        workspace_status,
        refresh_index,
        repo_map,
        inspect_skeleton,
        read_source,
        trace_terms,
        plan_get_active,
        plan_update_step,
        handoffs,
        evidence_summary,
        task_context,
    ]
    if ws.edits:
        tools.append(patch_byte_range)
    return {f.__name__: f for f in tools}
