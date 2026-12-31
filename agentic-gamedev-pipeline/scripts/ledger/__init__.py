"""Optional local work ledger. No server, project indexing or background workers."""

from functools import partial

from . import batch, inspection, workflow

OPERATIONS = {
    "inspect_tasks": inspection.inspect_tasks,
    "role_inbox": inspection.role_inbox,
    "reconcile_requests": inspection.reconcile_requests,
    "batch_update": batch.batch_update,
    "plan_get_active": workflow.active,
    "plan_update_step": workflow.change,
    "handoffs": workflow.events,
    "evidence_summary": workflow.evidence,
}


def operations(ws):
    return {name: partial(handler, ws) for name, handler in OPERATIONS.items()}
