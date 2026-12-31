"""Optional local work ledger. No server, project indexing or background workers."""

from functools import partial

from . import batch, brief, delivery, inspection, reads, snapshot, workflow, writer


OPERATIONS = {
    "read_batch": reads.read_batch,
    "role_brief": brief.role_brief,
    "decision_brief": brief.decision_brief,
    "record_decisions": brief.record_decisions,
    "input_snapshot": snapshot.input_snapshot,
    "prepare_delivery": delivery.prepare_delivery,
    "reconcile_delivery": delivery.reconcile_delivery,
    "resume_delivery": delivery.resume_delivery,
    "inspect_tasks": inspection.inspect_tasks,
    "role_inbox": inspection.role_inbox,
    "reconcile_requests": inspection.reconcile_requests,
    "write_ready": writer.write_ready,
    "batch_update": batch.batch_update,
    "plan_get_active": workflow.active,
    "plan_update_step": workflow.change,
    "handoffs": workflow.events,
    "evidence_summary": workflow.evidence,
}


def operations(ws):
    return {name: partial(handler, ws) for name, handler in OPERATIONS.items()}
