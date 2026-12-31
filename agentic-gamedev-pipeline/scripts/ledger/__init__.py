"""Optional local work ledger. No server, project indexing or background workers."""

from functools import partial

from . import workflow

OPERATIONS = {
    "plan_get_active": workflow.active,
    "plan_update_step": workflow.change,
    "handoffs": workflow.events,
    "evidence_summary": workflow.evidence,
}


def operations(ws):
    return {name: partial(handler, ws) for name, handler in OPERATIONS.items()}
