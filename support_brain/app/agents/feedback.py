'''
this agent returns the feedback of the resolver agent.
if approved, then the answer came from memory; there is nothing new to store
so logs the trace entry : "fix_confirmed" and stops.
However, if approved on fresh answer, build a Fix from the ticket and the answer,
with verified_by="human" and call `store.write_fix()`
if there's a correction, saves the corrected resolution as the new Fix instead,
and logs a "human_correction" trace with the old and new answers (as strings)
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
):
    if approved :
        if resolver_result.source == "memory":
            store.log_trace(
                ticket_id,
                "fix_confirmed",{}
            )
        else:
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
                "approved_by_human",
                {"fix_id": fix.ticket_id},
            )
    elif correction:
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
            "corrected_by_human",
            {"fix_id": new_fix.ticket_id}
        )
    else :
        store.log_trace(
            ticket_id,
            "rejected",{}
        )