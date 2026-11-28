'''
This file contains the triage agent.
this defines the TriageResult model and the triage agent itself.

the triage agent takes the ticket_text and the ContextStore
and returns TriageResult
'''

from typing import Literal
from pydantic import BaseModel
from app.store.base import ContextStore, Fix

threshold = 0.8

class TriageResult(BaseModel):
    route: Literal["reuse", "investigate"]
    score: float
    match: Fix | None = None

def triage(ticket_id: str, ticket_text: str, store: ContextStore) -> TriageResult:

    hits = store.search(ticket_text, limit=1)
    if hits and hits[0].score > threshold:
        store.log_trace(
                ticket_id,
                "triage_search",
                {
                    "query": ticket_text,
                    "route": "reuse"
                }
            )
        hit = hits[0]
        return TriageResult(
            route = "reuse",
            score =  hit.score,
            match = hit.fix
        )
    else:
        # store.log_trace(
        #     ticket_id,
        #     "triage_search",
        #     {
        #         "query": ticket_text,
        #         "route": "investigate"
        #     }
        # )
        return TriageResult(
            route = "investigate",
            score = hits[0].score if hits else 0.0,
            match = None
        )
