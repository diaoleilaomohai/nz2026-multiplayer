"""Reversible mature-level comparison for the stopped private COOP26 test DB.

No source save, credential table, inventory or other player state is modified.
The selected level is an experimental baseline, not a proven tutorial flag.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
INSTANCE = ROOT / "sandbox" / "host-pve-01"
DB = INSTANCE / "Data" / "save.sqlite3"
SOURCE = Path(r"E:\夸克\NZ2026\本体\NZ26\Data\save.sqlite3")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("apply", "restore"))
    parser.add_argument("--stopped-confirmed", action="store_true", required=True)
    parser.add_argument("--manifest", type=Path)
    args = parser.parse_args()
    if not DB.resolve().is_relative_to(INSTANCE.resolve()) or DB.is_symlink():
        raise ValueError("Private database must be a physical workspace file")
    source_before = sha(SOURCE)
    connection = sqlite3.connect("file:" + str(DB) + "?mode=rw", uri=True)
    account = connection.execute("SELECT uin FROM account WHERE name=?", ("COOP26_baseline",)).fetchone()
    if account != (100001,):
        raise ValueError("The reviewed dedicated test account mapping changed")
    current = connection.execute("SELECT level,experience FROM player_level WHERE uin=?", account).fetchone()
    if args.action == "apply":
        if current is not None:
            raise ValueError("Expected the reviewed account to have no prior player_level row")
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        directory = INSTANCE / "Backups" / ("mature-level-" + stamp)
        directory.mkdir(parents=True)
        backup = directory / "before.sqlite3"
        with sqlite3.connect(backup) as target:
            connection.backup(target)
        counts_before = {name: connection.execute('SELECT count(*) FROM "' + name + '"').fetchone()[0]
                         for name, in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        connection.execute("BEGIN IMMEDIATE")
        cursor = connection.execute("INSERT INTO player_level(uin,level,experience) VALUES(?,?,?)", (100001,100,9574910))
        if cursor.rowcount != 1:
            raise ValueError("The comparison must insert exactly one row")
        for name, count in counts_before.items():
            actual = connection.execute('SELECT count(*) FROM "' + name + '"').fetchone()[0]
            if actual != count + (1 if name == "player_level" else 0):
                raise ValueError("An unrelated table row count changed")
        connection.commit()
        result = dict(project="COOP26", level="Mature-level controlled comparison; tutorial gate not proven",
                      account="COOP26_baseline", uin=100001, database_private=str(DB), backup_private=str(backup),
                      before=None, after=[100,9574910], affected_rows=1,
                      source_save_sha256_before=source_before, source_save_unchanged=sha(SOURCE)==source_before,
                      credential_columns_read=False, credential_tables_modified=False,
                      other_game_state_modified=False, runtime_gate_cleared_verified=False,
                      rollback="Run this tool restore --stopped-confirmed --manifest <this private manifest>; it deletes only the exact inserted row if unchanged.")
        manifest = directory / "manifest.json"
        manifest.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8")
        result["manifest_private"] = str(manifest)
    else:
        if args.manifest is None or not args.manifest.resolve().is_relative_to((INSTANCE / "Backups").resolve()):
            raise ValueError("An existing private backup manifest is required")
        previous = json.loads(args.manifest.read_text(encoding="utf8"))
        if previous["uin"] != 100001 or previous["before"] is not None or current != (100,9574910):
            raise ValueError("State no longer matches the exact reversible comparison")
        connection.execute("BEGIN IMMEDIATE")
        cursor = connection.execute("DELETE FROM player_level WHERE uin=? AND level=? AND experience=?", (100001,100,9574910))
        if cursor.rowcount != 1:
            raise ValueError("Rollback must remove exactly the inserted row")
        connection.commit()
        result = dict(project="COOP26", action="restored", affected_rows=1,
                      source_save_unchanged=sha(SOURCE)==source_before)
    connection.close()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
