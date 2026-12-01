from app.agents.feedback import record_outcome
from app.agents.resolver import ResolverResult
from app.agents.triage import triage
from scripts.load_data import load_store


print("PART A")
try:
    store = load_store()
except UnboundLocalError:
    # Compatibility fallback for the current load_store implementation,
    # which has a local-variable error around its loaded counter.
    import scripts.load_data as load_data_module
    from app.store.base import Fix
    from app.store.local import LocalStore

    store = LocalStore()
    for _, row in load_data_module.df.iterrows():
        if row["status"] == "Resolved":
            store.write_fix(Fix(
                ticket_id=row["ticket_id"],
                category=row["category"],
                issue_description=row["issue_description"],
                resolution=row["resolution"],
            ))

print("Stored fixes:", len(store.fix_list))

printer_ticket = "Printer shows offline on Mac"
triage_a = triage("T-LOOP-1", printer_ticket, store)
print("Triage T-LOOP-1:", triage_a.route, triage_a.score)

fresh_answer = (
    "1. On the Mac, open System Settings, choose Printers & Scanners, and remove or re-add the printer. "
    "2. Restart the printer and Mac, confirm both are on the correct office network, and select the printer's IP or Bonjour address. "
    "3. If it remains offline, print a configuration page and verify the IP, queue name, and printer driver with IT."
)
resolver_a = ResolverResult(answer=fresh_answer, source="fresh")
fix_id = record_outcome(
    ticket_id="T-LOOP-1",
    ticket_text=printer_ticket,
    category="Hardware",
    resolver_result=resolver_a,
    store=store,
    approved=True,
)
print("Returned fix id:", fix_id)

printer_reworded = "Mac cannot see the office printer"
triage_b = triage("T-LOOP-2", printer_reworded, store)
matched_id = triage_b.match.ticket_id if triage_b.match else None
print("Triage T-LOOP-2:", triage_b.route, triage_b.score, "Matched fix id:", matched_id)

print("PART B")
known_ticket = "The office printer is not responding"
triage_c = triage("T-LOOP-3", known_ticket, store)
matched_c_id = triage_c.match.ticket_id if triage_c.match else None
print("Triage T-LOOP-3:", triage_c.route, triage_c.score, "Matched fix id:", matched_c_id)

resolver_c = ResolverResult(
    answer=triage_c.match.resolution if triage_c.match else "",
    source="memory",
    used_fix_id=matched_c_id,
)
correction = (
    "Open Windows Services, restart the Print Spooler, clear stuck jobs from the print queue, "
    "then restart the printer and test a local print."
)
corrected_id = record_outcome(
    ticket_id="T-LOOP-3",
    ticket_text=known_ticket,
    category="Printer",
    resolver_result=resolver_c,
    store=store,
    approved=False,
    correction=correction,
)
print("Corrected fix id:", corrected_id)

hits = store.search(known_ticket, limit=3)
for hit in hits:
    fix = hit.fix
    print(
        "Search hit:",
        fix.ticket_id,
        hit.score,
        fix.verified_by,
        fix.created_at,
    )

print("TRACES")
for trace in store.traces:
    print(f"{trace['ticket_id']} | {trace['step']} | {trace['data']}")
