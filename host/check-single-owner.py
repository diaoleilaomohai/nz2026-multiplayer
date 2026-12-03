"""Read only the private account count and dedicated UIN for one-owner UI test."""
import json
from pathlib import Path
import sqlite3

root = Path(__file__).resolve().parents[1]
database = root / "sandbox/host-pve-01/Data/save.sqlite3"
if database.is_symlink():
    raise ValueError("Private database must be physical")
with sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True) as connection:
    count = connection.execute("SELECT COUNT(*) FROM account").fetchone()[0]
    account = connection.execute("SELECT uin FROM account WHERE name=?", ("COOP26_baseline",)).fetchone()
if count != 1 or account != (100001,):
    raise ValueError("UI experiment requires exactly the reviewed dedicated account")
print(json.dumps(dict(experimentalSingleOwnerUi=True, account_count=count, uin=account[0],
                      credential_columns_read=False, database_modified=False)))
