"""Path resolution for the startup UI (dev + exe friendly, env overridable)."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

RUN_POINTER = "current.json"


def repo_root() -> Path:
    # .../modules/模块0_核适配层/startup_ui/paths.py -> repo root
    return Path(__file__).resolve().parents[3]


def default_tag() -> str:
    tag = os.environ.get("EUREKA_INSTANCE_TAG")
    if tag:
        return tag
    offset = os.environ.get("EUREKA_SPECTRUM_OFFSET")
    if offset:
        return f"dev-{offset}"
    return "dev-0"


def _user_data_dir() -> Path | None:
    raw = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
    return Path(raw).expanduser() if raw else None


def default_bringup_dir(tag: str | None = None) -> Path:
    env_dir = os.environ.get("EUREKA_BRINGUP_DIR")
    if env_dir:
        return Path(env_dir)
    tag = tag or default_tag()
    user_data = _user_data_dir()
    if user_data is not None:
        return user_data / "bringup" / tag
    return repo_root() / "runtime" / "instances" / tag / "bringup"


def default_runtime_dir(tag: str | None = None) -> Path:
    env_dir = os.environ.get("EUREKA_RUNTIME_EVENT_DIR")
    if env_dir:
        return Path(env_dir)
    tag = tag or default_tag()
    user_data = _user_data_dir()
    if user_data is not None:
        return user_data / "runtime" / tag
    return repo_root() / "runtime" / "instances" / tag / "runtime"


@dataclass
class EventSource:
    events_path: Path | None = None
    bringup_dir: Path | None = None
    runtime_dir: Path | None = None
    tag: str = "dev-0"
    pointer_path: Path | None = None

    @property
    def waits_for_pointer(self) -> bool:
        return self.events_path is None and self.pointer_path is not None

    def resolve_now(self) -> Path | None:
        """Return the current events file, following ``current.json`` if needed."""
        if self.events_path is not None:
            return self.events_path
        env_events = os.environ.get("EUREKA_BRINGUP_EVENTS")
        if env_events and self.pointer_path is None:
            return Path(env_events)
        if self.pointer_path is None:
            return None
        if not self.pointer_path.exists():
            return None
        try:
            data = json.loads(self.pointer_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        events = data.get("events")
        if not events:
            return None
        path = Path(events)
        if not path.is_absolute():
            path = self.pointer_path.parent / path
        return path

    def run_meta(self) -> dict:
        if self.pointer_path is None or not self.pointer_path.exists():
            return {}
        try:
            return json.loads(self.pointer_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}

    def _pointer_target(self) -> Path | None:
        if self.pointer_path is None or not self.pointer_path.exists():
            return None
        try:
            data = json.loads(self.pointer_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        events = data.get("events")
        if not events:
            return None
        path = Path(events)
        if not path.is_absolute():
            path = self.pointer_path.parent / path
        return path

    def resolve_runtime_now(
        self,
        ui_started_wall: float,
        stale_grace_s: float,
        *,
        prefer_main: bool = True,
        since_start_s: float = 0.0,
        main_wait_s: float = 12.0,
    ) -> Path | None:
        """Resolve the live runtime event file for this UI run.

        Robustness rules (f43):
        * only files touched *after* the UI started (minus ``stale_grace_s``)
          are eligible — never replay a previous run's finished chain;
        * prefer the ``main@*.jsonl`` producer (chatbox + prewarm) when the lazy
          runtime is expected; if it has not appeared within ``main_wait_s``,
          fall back to the pointer / newest file (chatbox-only path);
        * ``current.json`` is only a hint; the freshness filter is authoritative.
        """
        if self.events_path is not None:
            return self.events_path
        if self.runtime_dir is None:
            return self.resolve_now()
        cutoff = ui_started_wall - max(0.0, stale_grace_s)
        fresh: list[Path] = []
        try:
            for p in self.runtime_dir.glob("*.jsonl"):
                try:
                    if p.is_file() and p.stat().st_mtime >= cutoff:
                        fresh.append(p)
                except OSError:
                    continue
        except OSError:
            fresh = []

        target = self._pointer_target()
        target_fresh = bool(
            target is not None and target.exists() and target.stat().st_mtime >= cutoff
        )

        if prefer_main:
            mains = [p for p in fresh if p.name.startswith("main@")]
            if mains:
                return max(mains, key=lambda p: p.stat().st_mtime)
            if since_start_s < main_wait_s:
                # Expect a main producer; do not settle on the transient
                # chatbox-only writer yet.
                return None
        if target_fresh:
            return target
        if fresh:
            return max(fresh, key=lambda p: p.stat().st_mtime)
        return None


def build_source(
    *,
    events: str | None = None,
    bringup_dir: str | None = None,
    runtime_dir: str | None = None,
    tag: str | None = None,
) -> EventSource:
    tag = tag or default_tag()
    if events:
        return EventSource(events_path=Path(events), tag=tag)
    env_rdir = os.environ.get("EUREKA_RUNTIME_DIR") or os.environ.get(
        "EUREKA_RUNTIME_EVENT_DIR"
    )
    if runtime_dir or env_rdir:
        rdir = Path(runtime_dir or env_rdir)
        return EventSource(
            runtime_dir=rdir,
            tag=tag,
            pointer_path=rdir / RUN_POINTER,
        )
    env_events = os.environ.get("EUREKA_BRINGUP_EVENTS")
    if env_events:
        return EventSource(events_path=Path(env_events), tag=tag)
    bdir = Path(bringup_dir) if bringup_dir else default_bringup_dir(tag)
    return EventSource(
        bringup_dir=bdir,
        tag=tag,
        pointer_path=bdir / RUN_POINTER,
    )
