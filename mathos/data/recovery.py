"""Phase 12: start-up integrity check.

If ``mathos.db`` is damaged (power loss during a disk failure, a bad copy …)
the app must not crash or silently start empty. The damaged file is kept
(renamed ``mathos.db.damaged-<time>``) and the newest snapshot from
``backups/`` that passes the integrity check is restored. The student is told
what happened and from which date the progress was restored.
"""

from __future__ import annotations

import logging
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

log = logging.getLogger(__name__)


def is_healthy(path: Path) -> bool:
    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        try:
            row = conn.execute("PRAGMA quick_check").fetchone()
            conn.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()
        finally:
            conn.close()
        return bool(row) and row[0] == "ok"
    except sqlite3.DatabaseError:
        return False


def check_and_recover(db_file: Path, backups_dir: Path, now: datetime) -> str | None:
    """Return a Georgian notice if a recovery happened, else None."""
    if not db_file.exists() or db_file.stat().st_size == 0 or is_healthy(db_file):
        return None
    stamp = now.strftime("%Y%m%d-%H%M%S")
    damaged = db_file.with_name(f"{db_file.name}.damaged-{stamp}")
    for suffix in ("", "-wal", "-shm"):
        src = Path(str(db_file) + suffix)
        if src.exists():
            src.rename(Path(str(damaged) + suffix))
    log.error("Database failed the integrity check; moved to %s", damaged.name)
    candidates = sorted((p for p in backups_dir.glob("*.db") if p.is_file()), key=lambda p: p.stat().st_mtime, reverse=True)
    for snap in candidates:
        if is_healthy(snap):
            shutil.copy2(snap, db_file)
            log.warning("Restored progress from snapshot %s", snap.name)
            when = datetime.fromtimestamp(snap.stat().st_mtime).strftime("%d.%m.%Y %H:%M")
            return (f"მონაცემთა ფაილი დაზიანებული აღმოჩნდა. პროგრესი აღდგენილია ავტომატური ასლიდან ({when}). "
                    f"დაზიანებული ფაილი შენახულია სახელით {damaged.name}.")
    return ("მონაცემთა ფაილი დაზიანებული აღმოჩნდა და აღსადგენი ასლი ვერ მოიძებნა — პროგრამა ახალი ფაილით დაიწყო. "
            f"დაზიანებული ფაილი შენახულია სახელით {damaged.name}; თუ ექსპორტის ფაილი გაქვს, აღადგინე პარამეტრებიდან („აღდგენა ფაილიდან“).")
