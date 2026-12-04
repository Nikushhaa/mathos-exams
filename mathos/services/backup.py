"""Backups, export / import and reset.

* **Automatic snapshots** — on start-up, if the newest snapshot is older than
  24 h, the database is copied with SQLite's online-backup API into
  ``backups/auto-YYYYMMDD-HHMMSS.db``; the newest 14 are kept.
* **Export** — one human-readable JSON file (``math_profile_backup.json``) with
  every user table, the settings and the schema version.
* **Import** — the file is fully validated *before* anything is touched; a
  snapshot is taken; then all tables are replaced inside ONE transaction, so a
  bad file can never leave half-imported data.
* **Reset** — snapshot first, then clear all user tables.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from mathos import __version__
from mathos.core.clock import Clock
from mathos.core.config import Settings, SettingsStore
from mathos.core.errors import MathOSError
from mathos.data.db import Database
from mathos.data.migrations import LATEST_VERSION, USER_TABLES

log = logging.getLogger(__name__)

FORMAT = "mathos-backup"
KEEP_AUTO = 14
AUTO_INTERVAL_HOURS = 24
MAX_IMPORT_BYTES = 50 * 1024 * 1024


class BackupError(MathOSError):
    code = "backup_error"


class BackupService:
    def __init__(self, db: Database, settings_store: SettingsStore, backups_dir: Path, clock: Clock) -> None:
        self.db = db
        self.settings_store = settings_store
        self.backups_dir = backups_dir
        self.clock = clock

    # ---------------------------------------------------------- snapshots
    def snapshot(self, reason: str = "auto") -> Path:
        stamp = self.clock.now().strftime("%Y%m%d-%H%M%S")
        target = self.backups_dir / f"{reason}-{stamp}.db"
        n = 1
        while target.exists():
            n += 1
            target = self.backups_dir / f"{reason}-{stamp}-{n}.db"
        self.db.backup_to(target)
        log.info("Snapshot written: %s", target.name)
        if reason == "auto":
            self._prune()
        return target

    def snapshots(self) -> list[Path]:
        return sorted(self.backups_dir.glob("*.db"), key=lambda p: p.stat().st_mtime, reverse=True)

    def _autos(self) -> list[tuple[datetime, Path]]:
        """Automatic snapshots, newest first. The time comes from the file name
        (written with the app clock), not from file-system timestamps."""
        found = []
        for path in self.backups_dir.glob("auto-*.db"):
            stamp = path.stem[len("auto-"):len("auto-") + 15]
            try:
                when = datetime.strptime(stamp, "%Y%m%d-%H%M%S")
            except ValueError:
                when = datetime.min
            found.append((when, path))
        return sorted(found, key=lambda pair: (pair[0], pair[1].name), reverse=True)

    def auto_snapshot_if_due(self) -> Path | None:
        autos = self._autos()
        if autos and autos[0][0] != datetime.min:
            now = self.clock.now().replace(tzinfo=None)
            age_h = (now - autos[0][0]).total_seconds() / 3600
            if 0 <= age_h < AUTO_INTERVAL_HOURS:
                return None
        if self.db.scalar("SELECT COUNT(*) FROM profile") == 0:
            return None  # nothing worth saving yet
        return self.snapshot("auto")

    def _prune(self) -> None:
        for _, old in self._autos()[KEEP_AUTO:]:
            try:
                old.unlink()
            except OSError as exc:
                log.warning("Could not delete old snapshot %s: %s", old.name, exc)

    # ------------------------------------------------------------- export
    def export_data(self) -> dict[str, Any]:
        tables = {}
        for table in USER_TABLES:
            rows = self.db.query(f"SELECT * FROM {table}")
            tables[table] = [dict(r) for r in rows]
        return {
            "format": FORMAT,
            "schema_version": self.db.version,
            "app_version": __version__,
            "exported_at": self.clock.now_iso(),
            "settings": self.settings_store.load().to_dict(),
            "tables": tables,
        }

    def export_to(self, path: Path) -> Path:
        data = self.export_data()
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(path)
        log.info("Exported progress to %s", path)
        return path

    # ------------------------------------------------------------- import
    def validate_import(self, text: str) -> dict[str, Any]:
        if len(text.encode("utf-8")) > MAX_IMPORT_BYTES:
            raise BackupError("too large", message_ka="ფაილი ზედმეტად დიდია.")
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            raise BackupError("bad json", message_ka="ფაილი დაზიანებულია ან არ არის MathOS-ის სარეზერვო ასლი.") from None
        if not isinstance(data, dict) or data.get("format") != FORMAT:
            raise BackupError("bad format", message_ka="ეს ფაილი MathOS-ის სარეზერვო ასლი არ არის.")
        version = data.get("schema_version")
        if not isinstance(version, int) or version < 1:
            raise BackupError("bad version", message_ka="სარეზერვო ასლის ვერსია უცნობია.")
        if version > LATEST_VERSION:
            raise BackupError("newer", message_ka="ასლი MathOS-ის უფრო ახალი ვერსიითაა შექმნილი. ჯერ განაახლე აპლიკაცია.")
        tables = data.get("tables")
        if not isinstance(tables, dict):
            raise BackupError("no tables", message_ka="ასლში მონაცემები ვერ მოიძებნა.")
        unknown = set(tables) - set(USER_TABLES)
        if unknown:
            raise BackupError(f"unknown tables {unknown}", message_ka="ასლი შეიცავს უცნობ მონაცემებს.")
        for table, rows in tables.items():
            if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
                raise BackupError(f"bad rows in {table}", message_ka="ასლის სტრუქტურა დაზიანებულია.")
            allowed = set(self.db.columns(table))
            for row in rows:
                extra = set(row) - allowed
                if extra:
                    raise BackupError(f"unknown columns {extra} in {table}",
                                      message_ka="ასლის სტრუქტურა არ ემთხვევა ამ ვერსიას.")
        profile_rows = tables.get("profile", [])
        if len(profile_rows) > 1:
            raise BackupError("multiple profiles", message_ka="ასლი შეიცავს რამდენიმე პროფილს.")
        return data

    def import_text(self, text: str) -> dict[str, Any]:
        data = self.validate_import(text)
        safety = self.snapshot("pre-import")
        tables = data["tables"]
        try:
            with self.db.transaction() as tx:
                for table in reversed(USER_TABLES):
                    tx.execute(f"DELETE FROM {table}")
                for table in USER_TABLES:
                    for row in tables.get(table, []):
                        cols = ", ".join(row)
                        marks = ", ".join("?" * len(row))
                        tx.execute(f"INSERT INTO {table} ({cols}) VALUES ({marks})", tuple(row.values()))
        except Exception as exc:  # constraint violations etc. → nothing was changed (rolled back)
            log.error("Import failed and was rolled back: %s", exc)
            raise BackupError(str(exc), message_ka="ასლის აღდგენა ვერ მოხერხდა — შენი მონაცემები უცვლელია.") from exc
        if isinstance(data.get("settings"), dict):
            self.settings_store.save(Settings.from_dict(data["settings"]))
        counts = {t: len(tables.get(t, [])) for t in USER_TABLES}
        log.info("Imported backup (%s); safety snapshot %s", counts, safety.name)
        return {"imported": counts, "safety_snapshot": safety.name}

    # -------------------------------------------------------------- reset
    def reset(self) -> dict[str, Any]:
        safety = self.snapshot("pre-reset")
        with self.db.transaction() as tx:
            for table in reversed(USER_TABLES):
                tx.execute(f"DELETE FROM {table}")
        log.warning("Progress reset; safety snapshot %s", safety.name)
        return {"safety_snapshot": safety.name}

    @staticmethod
    def default_export_name(now: datetime) -> str:
        return f"math_profile_backup_{now.strftime('%Y-%m-%d')}.json"
