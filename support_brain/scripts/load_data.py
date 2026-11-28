'''
This file reads the dataset and keeps the Resolved tickets.
Loops over the rows and build a `Fix` from each, mapping ticket_id,
category, issue_description and resolution. 
call store.write_fix() for each, then print how many were loaded
'''

from app.store.local import LocalStore
from app.store.base import Fix
import pandas as pd
from pathlib import Path

dataset_path = (
    Path(__file__).resolve().parent.parent.parent
    /"helpdesk_dataset.csv"
)

df = pd.read_csv(dataset_path)
loaded = 0

def load_store()-> LocalStore:
    store = LocalStore()

    for _, row in df.iterrows():
        if row["status"] != "Resolved":
            continue

        fix = Fix(
            ticket_id=row["ticket_id"],
            category=row["category"],
            issue_description=row["issue_description"],
            resolution=row["resolution"]
        )

        store.write_fix(fix)
        loaded += 1

    return store


if __name__ == "__main__":
    print(f"Loaded {loaded} resolved tickets")