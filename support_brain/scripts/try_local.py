'''
This test file does a heath check of the LocalStore component
'''

from app.store.local import LocalStore
from app.store.base import Fix

store = LocalStore()
store.write_fix(
    Fix(
        ticket_id = "TKT0001",
        category="VPN",
        issue_description="Cannot connect to VPN",
        resolution="Reset VPN credentials and sync directory"
    )
)

store.write_fix(
    Fix(
        ticket_id = "TKT0003",
        category="Software",
        issue_description="Teams crashes on startup",
        resolution="Reinstall Teams"
    )
)

query = "VPN connection failing"
for h in store.search(query=query):
    print(round(h.score, 2), h.fix.ticket_id, h.fix.resolution)

