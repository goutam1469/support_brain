'''
this agent returns the feedback of the resolver agent.
if there's a correction, it always wins: saves the corrected resolution as
the new Fix and logs "human_correction" with the old and new answers.
elif approved on a memory answer: nothing new to store, logs "fix_confirmed".
elif approved on a fresh answer: builds a Fix from the ticket and the answer
with verified_by="human", calls `store.write_fix()` and logs "fix_written".
else: logs "fix_rejected".
returns the id of the saved fix, or None if nothing was saved.
'''

from app.store.base import ContextStore, Fix
from app.agents.resolver import ResolverResult

def record_outcome(
        ticket_id: str,
        ticket_text: str,
        category: str,
        resolver_result: ResolverResult,
        store: ContextStore,
        approved: bool,
        correction: str | None=None
) -> str | None:
    if correction:
        new_fix = Fix(
            ticket_id = ticket_id,
            category = category,
            issue_description = ticket_text,
            resolution = correction,
            verified_by = "human",
        )
        store.write_fix(new_fix)
        store.log_trace(
            ticket_id,
            "human_correction",
            {
                "old_answer": resolver_result.answer,
                "new_answer": correction,
                "replaced_fix_id": resolver_result.used_fix_id,
            },
        )
        store.log_trace(
            ticket_id,
            "fix_written",
            {"fix_id": new_fix.ticket_id, "reason": "correction"},
        )
        return new_fix.ticket_id

    if approved:
        if resolver_result.source == "memory":
            store.log_trace(
                ticket_id,
                "fix_confirmed",
                {"fix_id": resolver_result.used_fix_id},
            )
            return None

        fix = Fix(
            ticket_id = ticket_id,
            category = category,
            issue_description = ticket_text,
            resolution = resolver_result.answer,
            verified_by = "human",
        )
        store.write_fix(fix)
        store.log_trace(
            ticket_id,
            "fix_written",
            {"fix_id": fix.ticket_id, "reason": "approved_fresh"},
        )
        return fix.ticket_id

    store.log_trace(ticket_id, "fix_rejected", {})
    return None