"""Observation snapshot writer + UI-side diagnostic log.

The observation file is the UI's *own* projection of what it displayed.  It is
NOT truth and MUST NOT be fed back into the product chain.  The verifier and
human closeout use it as the third observation channel (O4).
"""

from __future__ import annotations

import datetime
import json
import os
import time
from pathlib import Path
from typing import Any

from .engine import Snapshot


def _now_iso() -> str:
    return datetime.datetime.now().astimezone().isoformat(timespec="milliseconds")


def atomic_write_json(path: str | Path, data: dict[str, Any]) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + f".tmp{os.getpid()}")
    text = json.dumps(data, ensure_ascii=False, indent=2)
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, p)


class ObservationRecorder:
    def __init__(
        self,
        path: str | Path | None,
        *,
        run_id: str | None = None,
        mock: bool = False,
        render_epoch: int = 1,
        log_path: str | Path | None = None,
    ) -> None:
        self.path = Path(path) if path else None
        self.run_id = run_id
        self.mock = mock
        self.render_epoch = render_epoch
        self.first_render_ts: str | None = None
        self.last_render_ts: str | None = None
        self.renders = 0
        self.log_path = Path(log_path) if log_path else None

    def log(self, message: str) -> None:
        if self.log_path is None:
            return
        try:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with self.log_path.open("a", encoding="utf-8") as fh:
                fh.write(f"{_now_iso()} {message}\n")
        except OSError:
            pass

    def record(
        self,
        snapshot: Snapshot,
        *,
        extra: dict[str, Any] | None = None,
        auto_closed: bool = False,
    ) -> dict[str, Any]:
        now = _now_iso()
        if self.first_render_ts is None:
            self.first_render_ts = now
        self.last_render_ts = now
        self.renders += 1
        if snapshot.run_id:
            self.run_id = snapshot.run_id

        data: dict[str, Any] = {
            "schema": "eureka-bringup-ui-observation/v0.1",
            "mock": self.mock,
            "render_epoch": self.render_epoch,
            "first_render_ts": self.first_render_ts,
            "last_render_ts": now,
            "renders": self.renders,
            "auto_closed": auto_closed,
            "run_id": self.run_id,
            "snapshot": snapshot.as_dict(),
            "displayed_phases": [
                {
                    "phase_id": p.phase_id,
                    "label": p.label,
                    "status": p.status,
                    "seq": p.terminal_seq if p.terminal_seq is not None else p.started_seq,
                    "detail": p.detail,
                    "degraded": p.degraded,
                    "error_code": p.error_code,
                }
                for p in snapshot.phases
                if p.status != "pending"
            ],
        }
        if extra:
            data.update(extra)
        if self.path is not None:
            atomic_write_json(self.path, data)
        return data


def default_observation_path(events_path: str | Path | None, explicit: str | None = None) -> Path | None:
    if explicit:
        return Path(explicit)
    if not events_path:
        return None
    return Path(events_path).parent / "ui" / "observation.json"


def default_log_path(events_path: str | Path | None, explicit: str | None = None) -> Path | None:
    if explicit:
        return Path(explicit)
    if not events_path:
        return None
    return Path(events_path).parent / "ui" / "ui.log"
