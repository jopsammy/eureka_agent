"""Startup UI application (entry + single instance + lifecycle + polling).

Headless modes (``--replay`` / ``--mock-events ... --no-window``) are used by
tests and evidence generation.  The window mode is the product surface.

The app never writes the event file and never kills/starts dev.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable

from . import mock_events, phases, runtime_engine, runtime_events
from .engine import (
    DEGRADED_HOLD,
    FAILED_HOLD,
    READY_CLOSING,
    RUNNING,
    UNDECIDABLE,
    WAITING,
    Snapshot,
    evaluate,
    with_undecidable,
)
from .events import EventStream, TailReader, load_stream, read_jsonl_lines
from .observe import ObservationRecorder, atomic_write_json, default_observation_path
from .paths import EventSource, build_source, repo_root

BRINGUP_SCHEMA = "eureka-bringup-event/v0.1"
RUNTIME_SCHEMA = runtime_events.SCHEMA
from .single_instance import acquire as acquire_instance
from .single_instance import release as release_instance

STILL_ACTIVE = 259


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        try:
            import ctypes

            kernel32 = ctypes.windll.kernel32
            handle = kernel32.OpenProcess(0x1000, False, pid)  # QUERY_LIMITED_INFORMATION
            if not handle:
                return False
            code = ctypes.c_ulong(0)
            kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
            kernel32.CloseHandle(handle)
            return code.value == STILL_ACTIVE
        except Exception:
            return True
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Eureka Agent bringup startup window")
    p.add_argument("--events", help="path to a bringup/runtime JSONL event file (read-only)")
    p.add_argument(
        "--schema",
        choices=("auto", "bringup", "runtime"),
        default="auto",
        help="event schema routing (default: auto-detect from first record)",
    )
    p.add_argument("--bringup-dir", help="bringup dir containing current.json")
    p.add_argument("--runtime-dir", help="runtime events dir containing current.json (preferred)")
    p.add_argument("--tag", help="instance tag (default from EUREKA_INSTANCE_TAG / offset)")
    p.add_argument("--replay", help="replay a finished JSONL file then exit (no tail)")
    p.add_argument("--mock-events", choices=mock_events.SCENARIOS, help="MOCK demo/test stream")
    p.add_argument("--observe-out", help="observation.json output path (UI diagnostic, not truth)")
    p.add_argument("--ui-log", help="UI diagnostic log path")
    p.add_argument("--no-window", action="store_true", help="headless: no GUI (for tests/CI)")
    p.add_argument("--no-single-instance", action="store_true", help="disable per-tag mutex guard")
    p.add_argument("--always-on-top", action="store_true")
    p.add_argument("--borderless", action="store_true", help="frameless window (Esc closes, drag to move)")
    p.add_argument("--framed", action="store_true", help="opt into the OS title bar (default: frameless)")
    p.add_argument("--hold-degraded", action="store_true", help="keep window open on degraded instead of dwell-close")
    p.add_argument("--grace-ms", type=int, default=600, help="dwell before the ready splash fades out")
    p.add_argument(
        "--window-visible-timeout-ms",
        type=int,
        default=800,
        help="chatbox_ready 后等 window_visible 的兜底毫秒（超时即 crossfade 收束，绝不无窗可看）",
    )
    p.add_argument(
        "--degraded-dwell-ms",
        type=int,
        default=6000,
        help="(retained for CLI compatibility; degraded/failed/undecidable now hold, never auto-close)",
    )
    p.add_argument("--stall-s", type=float, default=20.0, help="no-progress banner threshold")
    p.add_argument(
        "--no-progress-timeout-s",
        type=float,
        default=25.0,
        help="no new runtime event for this long -> 'cannot confirm' page (never infinite)",
    )
    p.add_argument("--stale-grace-s", type=float, default=6.0, help="freshness window for runtime events")
    p.add_argument("--max-s", type=float, default=360.0, help="hard max wait before UNDECIDABLE")
    p.add_argument("--poll-ms", type=int, default=150)
    p.add_argument("--step-ms", type=int, default=120, help="per-event delay for mock window demo")
    p.add_argument("--quiet", action="store_true")
    return p


def _default_obs_path(args: argparse.Namespace, events_path: Path | None) -> Path | None:
    if args.observe_out:
        return Path(args.observe_out)
    if events_path is not None:
        return default_observation_path(events_path)
    # mock/replay without a file: keep evidence out of the module tree
    return repo_root() / "runtime" / "f43" / "show" / "_runs" / "startup_ui_observation.json"


def _load_synthetic(args: argparse.Namespace) -> list[dict[str, Any]] | None:
    if args.mock_events:
        return mock_events.build(args.mock_events)
    if args.replay:
        stream = load_stream(args.replay)
        return list(stream.events)
    return None


def _schema_from_file(path: str | Path | None) -> str | None:
    """Read the first parseable record and return its ``schema`` string."""
    if path is None:
        return None
    p = Path(path)
    if not p.exists():
        return None
    for _line_no, line in read_jsonl_lines(p):
        text = line.strip()
        if not text:
            continue
        try:
            obj = json.loads(text)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and isinstance(obj.get("schema"), str):
            return obj["schema"]
    return None


def _schema_kind(schema: str | None) -> str | None:
    if schema == RUNTIME_SCHEMA:
        return "runtime"
    if schema == BRINGUP_SCHEMA:
        return "bringup"
    return None


def _resolve_schema(args: argparse.Namespace) -> str:
    """Resolve the active schema kind (``bringup`` / ``runtime``) for this run."""
    forced = getattr(args, "schema", "auto")
    if forced in ("bringup", "runtime"):
        return forced
    if args.mock_events:
        return "bringup"
    if args.replay:
        return _schema_kind(_schema_from_file(args.replay)) or "bringup"
    if (
        getattr(args, "runtime_dir", None)
        or os.environ.get("EUREKA_RUNTIME_DIR")
        or os.environ.get("EUREKA_RUNTIME_EVENT_DIR")
    ):
        return "runtime"
    path: Path | None = Path(args.events) if args.events else None
    if path is None:
        try:
            path = build_source(
                events=args.events,
                bringup_dir=args.bringup_dir,
                runtime_dir=getattr(args, "runtime_dir", None),
                tag=args.tag,
            ).resolve_now()
        except Exception:
            path = None
    return _schema_kind(_schema_from_file(path)) or "bringup"


class App:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.synthetic = _load_synthetic(args)
        self.synthetic_index = 0
        self.mock = bool(args.mock_events) or (
            self.synthetic is not None and mock_events.is_mock_events(self.synthetic)
        )
        self.stream = EventStream()
        self.renderer = None
        self.source: EventSource | None = None
        self.tail = TailReader()
        self.current_events_path: Path | None = None
        self._tail_reset_seen = 0
        self.recorder: ObservationRecorder | None = None
        self.snapshot: Snapshot = Snapshot()
        self.schema_mode: str = getattr(args, "schema", "auto")
        self.active_schema: str = "runtime" if self.schema_mode == "runtime" else "bringup"
        self.runtime_stream = runtime_events.RuntimeEventStream()
        self.runtime_snapshot = runtime_engine.RuntimeSnapshot()
        if self.synthetic is not None:
            self.active_schema = "bringup"
        self.started_monotonic = time.monotonic()
        self.ui_started_wall = time.time()
        self.last_event_monotonic = time.monotonic()
        self.last_seq = 0
        self.ready_since: float | None = None
        self.degraded_since: float | None = None
        self.death_since: float | None = None
        # Blue-green hand-off timeline (observation evidence only).
        self.timeline: dict[str, float | None] = {
            "chatbox_ready_at": None,
            "window_visible_at": None,
            "fade_start_at": None,
        }
        self.closed_user = False
        self.finalized = False
        self.stalled = False
        self.timed_out = False
        self.render_epoch = int(time.time()) & 0x7FFFFFFF
        self.instance_tag = args.tag or _source_tag(args)
        self.prewarm_expected = os.environ.get("EUREKA_LAZY_RUNTIME", "1") != "0"
        self.terminating = False
        self.stop_done = threading.Event()
        self.stop_rc: int | None = None
        self._stop_started = False

    # -- setup -----------------------------------------------------------
    def _setup_source(self) -> None:
        if self.synthetic is not None:
            return
        self.source = build_source(
            events=self.args.events,
            bringup_dir=self.args.bringup_dir,
            runtime_dir=getattr(self.args, "runtime_dir", None),
            tag=self.args.tag,
        )
        self._follow_source()

    def _resolve_source_path(self) -> Path | None:
        assert self.source is not None
        rdir = getattr(self.source, "runtime_dir", None)
        if rdir is not None:
            prefer_main = self.prewarm_expected
            return self.source.resolve_runtime_now(
                self.ui_started_wall,
                self.args.stale_grace_s,
                prefer_main=prefer_main,
                since_start_s=time.monotonic() - self.started_monotonic,
            )
        return self.source.resolve_now()

    def _follow_source(self) -> None:
        assert self.source is not None
        path = self._resolve_source_path()
        if path is None:
            return
        if self.current_events_path is None or path != self.current_events_path:
            self.current_events_path = path
            if self.schema_mode == "runtime":
                self.active_schema = "runtime"
            elif self.schema_mode == "bringup":
                self.active_schema = "bringup"
            else:
                self.active_schema = _schema_kind(_schema_from_file(path)) or "bringup"
            if self.active_schema == "runtime":
                self.runtime_stream = runtime_events.RuntimeEventStream()
                self.runtime_snapshot = runtime_engine.RuntimeSnapshot()
            else:
                self.stream = EventStream()
            self.tail.set_path(path)
            self._tail_reset_seen = self.tail.reset_count
            self.last_seq = 0
            self.ready_since = None
            self.degraded_since = None
            self.death_since = None
            self._setup_recorder(path)

    def _setup_recorder(self, events_path: Path | None) -> None:
        obs_path = _default_obs_path(self.args, events_path)
        log_path = Path(self.args.ui_log) if self.args.ui_log else None
        self.recorder = ObservationRecorder(
            obs_path,
            mock=self.mock,
            render_epoch=self.render_epoch,
            log_path=log_path,
        )

    # -- event ingestion -------------------------------------------------
    def _ingest(self, lines: list[str]) -> bool:
        changed = False
        if self.active_schema == "runtime":
            for line in lines:
                if self.runtime_stream.feed_line(line) is not None:
                    changed = True
            return changed
        for line in lines:
            obj = self.stream.feed_line(line)
            if obj is not None:
                changed = True
        return changed

    def _read_window_batch(self) -> list[str]:
        if self.synthetic is not None:
            if self.synthetic_index >= len(self.synthetic):
                return []
            ev = self.synthetic[self.synthetic_index]
            self.synthetic_index += 1
            return [json.dumps(ev, ensure_ascii=False)]
        if self.source is not None:
            self._follow_source()
        lines = self.tail.read_new()
        if self.tail.reset_count != self._tail_reset_seen:
            # file truncated/rewritten -> start a fresh stream (new run)
            self._tail_reset_seen = self.tail.reset_count
            if self.active_schema == "runtime":
                self.runtime_stream = runtime_events.RuntimeEventStream()
            else:
                self.stream = EventStream()
            self.last_seq = 0
        return lines

    def _read_all_synthetic(self) -> list[str]:
        assert self.synthetic is not None
        return [json.dumps(ev, ensure_ascii=False) for ev in self.synthetic]

    def _recompute(self) -> None:
        if self.active_schema == "runtime":
            if not self.timed_out:
                self.runtime_snapshot = runtime_engine.evaluate(
                    self.runtime_stream.events, self.runtime_stream.anomalies
                )
            self.snapshot = runtime_engine.to_display_snapshot(
                self.runtime_snapshot, prewarm_expected=self.prewarm_expected
            )
            last = self.runtime_snapshot.last_seq
        else:
            self.snapshot = evaluate(
                self.stream.events, self.stream.anomalies, self.stream.phase_order
            )
            if not self.mock and mock_events.is_mock_events(self.stream.events):
                self.mock = True
                if self.renderer is not None:
                    self.renderer.set_mock(True)
                if self.recorder is not None:
                    self.recorder.mock = True
            last = self.snapshot.last_seq
        if last != self.last_seq:
            self.last_seq = last
            self.last_event_monotonic = time.monotonic()

    # -- producer liveness ----------------------------------------------
    def _producer_pid(self) -> int | None:
        if self.active_schema == "runtime":
            for ev in self.runtime_stream.events:
                detail = str(ev.get("detail", ""))
                if "producer_pid=" in detail:
                    try:
                        pid = int(detail.split("producer_pid=")[1].split()[0])
                        if pid > 0:
                            return pid
                    except (ValueError, IndexError):
                        pass
            if self.source is not None:
                pid = self.source.run_meta().get("producer_pid")
                if isinstance(pid, int) and pid > 0:
                    return pid
            return None
        for ev in self.stream.events:
            if ev.get("phase_id") == phases.RUN_PHASE and ev.get("status") == "started":
                pid = (ev.get("run") or {}).get("producer_pid")
                if isinstance(pid, int) and pid > 0:
                    return pid
        if self.source is not None:
            meta = self.source.run_meta()
            pid = meta.get("producer_pid")
            if isinstance(pid, int) and pid > 0:
                return pid
        return None

    def _is_terminal(self) -> bool:
        if self.active_schema == "runtime":
            rt = self.runtime_snapshot
            # f43 A+: the splash's only success endpoint is ``chatbox_ready``.
            # ``prewarm_*`` must NOT count as terminal: a prewarm event without a
            # chatbox_ready would otherwise disable the stall/producer safety nets
            # and leave the splash stuck on "正在构筑框架" forever (fail-silent).
            return bool(rt.ready or rt.chatbox_ready or rt.fatal_error or rt.cancelled)
        return self.snapshot.run_terminal_seq is not None

    def _force_undecidable(self, reason: str) -> None:
        if self.timed_out:
            return
        self.timed_out = True
        if self.active_schema == "runtime":
            self.runtime_snapshot = runtime_engine.with_undecidable(
                self.runtime_snapshot, reason
            )
            self.snapshot = runtime_engine.to_display_snapshot(
                self.runtime_snapshot, prewarm_expected=self.prewarm_expected
            )
        else:
            self.snapshot = with_undecidable(self.snapshot, reason)

    def _check_producer(self, now: float) -> None:
        if self.mock or self.synthetic is not None:
            return
        if self._is_terminal():
            return
        pid = self._producer_pid()
        if pid is None:
            return
        if _pid_alive(pid):
            self.death_since = None
            return
        if self.death_since is None:
            self.death_since = now
        elif now - self.death_since > 3.0:
            self._force_undecidable(f"启动器已退出（pid={pid}），无法确认状态")

    # -- main window loop ------------------------------------------------
    def run_window(self) -> int:
        from .render_tk import TkRenderer  # lazy: keep tkinter out of headless

        def on_close() -> None:
            self.closed_user = True
            self._finalize(auto_closed=False)

        self.renderer = TkRenderer(
            on_close=on_close,
            always_on_top=self.args.always_on_top,
            borderless=not self.args.framed,
            on_force_stop=self.request_force_stop,
            on_view_log=self.request_view_log,
            on_continue=self.request_continue,
            on_retry=self.request_retry,
        )
        self.renderer.set_mock(self.mock)
        self._setup_source()
        if self.recorder is None:
            self._setup_recorder(self.current_events_path)

        self._recompute()
        self.renderer.update_snapshot(self.snapshot)
        self._record()

        # drive loop
        self.renderer.schedule(self.args.poll_ms, self._on_poll)
        try:
            self.renderer.root.mainloop()
        finally:
            release_instance()
        return 0

    def _on_poll(self) -> None:
        if self.closed_user or self.renderer is None or not self.renderer.is_alive():
            return
        now = time.monotonic()
        lines = self._read_window_batch()
        if lines:
            self._ingest(lines)
            self._recompute()
        if self.terminating and self.stop_done.is_set():
            self._after_stop()
            return
        self._check_auto_close(now)
        self._update_timeline(now)
        self._check_producer(now)
        self._check_stall_and_max(now)
        self.renderer.update_snapshot(self.snapshot)
        self._record()
        if not self.finalized and self._should_destroy(now):
            # f43 无缝交接：grace 已过但主窗口尚未可见时 best-effort 激活 Electron，
            # 记录淡出时间线并冻结真实总用时；320–400ms crossfade 收束（绝不无窗可看）。
            if self.active_schema == "runtime":
                visible = bool(getattr(self.runtime_snapshot, "window_visible", False))
                if not visible:
                    self._activate_electron_window()
            self.timeline["fade_start_at"] = time.monotonic()
            try:
                self.renderer.freeze_seconds()
            except Exception:
                pass
            self._finalize(auto_closed=True)
            self.renderer.fade_out(360)
            return
        if not self.finalized:
            interval = self.args.poll_ms
            if self.synthetic is not None:
                interval = self.args.step_ms
            self.renderer.schedule(interval, self._on_poll)

    def _check_stall_and_max(self, now: float) -> None:
        if self.synthetic is not None:
            return
        if self._is_terminal():
            return
        no_progress = now - self.last_event_monotonic
        waited = now - self.started_monotonic
        self.stalled = bool(no_progress > self.args.stall_s)
        if self.timed_out:
            return
        if waited > self.args.max_s:
            self._force_undecidable(
                f"等待超过 {self.args.max_s:0.0f}s 仍无终态事件，无法确认状态"
            )
        elif self.last_seq > 0 and no_progress > self.args.no_progress_timeout_s:
            self._force_undecidable(
                f"无法确认状态（{no_progress:0.0f} 秒无新进展）"
            )
        elif self.last_seq == 0 and waited > self.args.no_progress_timeout_s:
            self._force_undecidable(
                f"无法确认状态（{waited:0.0f} 秒未检测到启动事件）"
            )

    # -- user actions (force stop / view log / continue / retry) ----------
    def _python_exe(self) -> str:
        exe = sys.executable or "python"
        if os.path.basename(exe).lower().startswith("pythonw"):
            cand = os.path.join(os.path.dirname(exe), "python.exe")
            if os.path.exists(cand):
                return cand
        return exe

    def _start_dev_log_path(self) -> Path:
        tag = self.instance_tag
        name = "start_dev_latest.log" if tag in ("dev-default", "dev-0") else f"start_dev_{tag}.log"
        return repo_root() / "runtime" / name

    def request_view_log(self) -> None:
        try:
            os.startfile(str(self._start_dev_log_path()))  # type: ignore[attr-defined]
        except Exception:
            pass

    def request_continue(self) -> None:
        """Continue with the usable chatbox (degraded page action)."""
        if self.finalized:
            return
        self._finalize(auto_closed=True)
        if self.renderer is not None:
            self.renderer.close()

    def request_force_stop(self) -> None:
        if self._stop_started or self.finalized:
            return
        self._stop_started = True
        self.terminating = True
        self._retry_after_stop = False
        if self.renderer is not None:
            self.renderer.set_overlay("正在终止…")
        threading.Thread(target=self._run_stop, daemon=True).start()

    def request_retry(self) -> None:
        if self._stop_started or self.finalized:
            return
        self._stop_started = True
        self.terminating = True
        self._retry_after_stop = True
        if self.renderer is not None:
            self.renderer.set_overlay("正在终止并重试…")
        threading.Thread(target=self._run_stop, daemon=True).start()

    def _run_stop(self) -> None:
        rc: int | None = None
        try:
            env = dict(os.environ)
            env["EUREKA_INSTANCE_TAG"] = self.instance_tag
            tag = self.instance_tag
            if tag.startswith("dev-") and tag[4:].isdigit():
                env.setdefault("EUREKA_SPECTRUM_OFFSET", tag[4:])
            flags = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW
            proc = subprocess.run(
                [self._python_exe(), str(repo_root() / "start_dev.py"), "--stop"],
                env=env,
                capture_output=True,
                text=True,
                timeout=40,
                creationflags=flags,
            )
            rc = proc.returncode
        except Exception:
            rc = -1
        self.stop_rc = rc
        self.stop_done.set()

    def _after_stop(self) -> None:
        if getattr(self, "_retry_after_stop", False):
            try:
                os.startfile(str(repo_root() / "启动Eureka座签活测.bat"))  # type: ignore[attr-defined]
            except Exception:
                pass
        self._finalize(auto_closed=True)
        if self.renderer is not None:
            self.renderer.close()

    def _check_auto_close(self, now: float) -> None:
        if self.snapshot.state == READY_CLOSING:
            if self.ready_since is None:
                self.ready_since = now
            self.degraded_since = None
        elif self.snapshot.state == DEGRADED_HOLD:
            if self.degraded_since is None:
                self.degraded_since = now
            self.ready_since = None
        else:
            self.ready_since = None
            self.degraded_since = None

    def _update_timeline(self, now: float) -> None:
        """Record first-entry anchors for the splash → chatbox hand-off."""
        if self.snapshot.state == READY_CLOSING and self.timeline["chatbox_ready_at"] is None:
            self.timeline["chatbox_ready_at"] = now
            if self.renderer is not None:
                try:
                    self.renderer.freeze_seconds()
                except Exception:
                    pass
        if self.active_schema == "runtime" and self.timeline["window_visible_at"] is None:
            if bool(getattr(self.runtime_snapshot, "window_visible", False)):
                self.timeline["window_visible_at"] = now

    def _should_destroy(self, now: float) -> bool:
        if self.snapshot.state == READY_CLOSING:
            if self.ready_since is None:
                self.ready_since = now
            elapsed_ms = (now - self.ready_since) * 1000.0
            if elapsed_ms < self.args.grace_ms:
                return False
            if self.active_schema == "runtime":
                visible = bool(getattr(self.runtime_snapshot, "window_visible", False))
            else:
                visible = True  # legacy bringup: no window_visible contract, preserve old auto-close
            if visible:
                return True
            return elapsed_ms >= self.args.window_visible_timeout_ms
        # f43 A+：失败 / 降级 / 无法确认一律 hold，交由用户按态操作（不自动关）。
        return False

    def _activate_electron_window(self) -> None:
        """Best-effort: bring the visible Electron (Chromium) top-level window forward.

        Only used as a fallback when ``window_visible`` never arrived: the splash
        must never fade to an empty desktop.  Fully silent on any failure.
        """
        if os.name != "nt":
            return
        try:
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.windll.user32
            buf = ctypes.create_unicode_buffer(256)
            found: list[int] = []
            WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

            def _cb(hwnd, _lparam):
                try:
                    if not user32.IsWindowVisible(hwnd):
                        return True
                    user32.GetClassNameW(hwnd, buf, 256)
                    if "Chrome_WidgetWin" in (buf.value or ""):
                        found.append(int(hwnd))
                        return False
                except Exception:
                    return True
                return True

            user32.EnumWindows(WNDENUMPROC(_cb), 0)
            if not found:
                return
            hwnd = found[0]
            SW_RESTORE = 9
            user32.ShowWindow(hwnd, SW_RESTORE)
            user32.SetForegroundWindow(hwnd)
        except Exception:
            pass

    # -- observation -----------------------------------------------------
    def _record(self, auto_closed: bool = False) -> None:
        if self.recorder is None:
            return
        extra = {
            "stalled": self.stalled,
            "mock": self.mock,
            "close_block_reason": self.snapshot.close_block_reason,
            "timeline": dict(self.timeline),
        }
        if self.renderer is not None:
            extra["render_epoch"] = self.renderer.render_epoch
            if self.renderer.first_frame_ts is not None:
                extra["first_frame_age_ms"] = int(
                    (time.monotonic() - self.renderer.first_frame_ts) * 1000
                )
        try:
            self.recorder.record(self.snapshot, extra=extra, auto_closed=auto_closed)
        except Exception:
            pass

    def _finalize(self, auto_closed: bool) -> None:
        if self.finalized:
            return
        self.finalized = True
        self._record(auto_closed=auto_closed)


# ---------------------------------------------------------------------------
# Headless (replay / mock / live) — no GUI import at all
# ---------------------------------------------------------------------------
def _run_headless_synthetic(raw_events: list[dict[str, Any]], args: argparse.Namespace) -> int:
    stream = EventStream()
    for ev in raw_events:
        stream.feed_obj(ev)
    snap = evaluate(stream.events, stream.anomalies, stream.phase_order)
    is_mock = bool(args.mock_events) or mock_events.is_mock_events(stream.events)
    obs_path = _default_obs_path(args, None)
    recorder = ObservationRecorder(obs_path, mock=is_mock, render_epoch=1)
    recorder.record(
        snap,
        extra={"headless": True, "mock": is_mock},
    )
    summary = {
        "mode": "headless_synthetic",
        "mock": is_mock,
        "scenario": args.mock_events or args.replay,
        "state": snap.state,
        "progress": f"{snap.progress_done}/{snap.progress_total}",
        "last_seq": snap.last_seq,
        "close_permitted": snap.close_permitted,
        "anomalies": [a.as_dict() for a in stream.anomalies],
        "observation": str(obs_path) if obs_path else None,
    }
    print(json.dumps(summary, ensure_ascii=False))
    return 0


def _write_runtime_observation(
    path: Path | None, snap: runtime_engine.RuntimeSnapshot, extra: dict[str, Any]
) -> None:
    if path is None:
        return
    display = runtime_engine.to_display_snapshot(snap)
    data: dict[str, Any] = {
        "schema": "eureka-runtime-ui-observation/v0.1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "snapshot": snap.as_dict(),
        "display": {
            "state": display.state,
            "say": display.say,
            "close_permitted": display.close_permitted,
            "progress": {
                "done": display.progress_done,
                "total": display.progress_total,
            },
            "phases": [
                {"phase_id": p.phase_id, "label": p.label, "status": p.status}
                for p in display.phases
            ],
        },
    }
    data.update(extra)
    atomic_write_json(path, data)


def _runtime_summary(mode: str, snap: runtime_engine.RuntimeSnapshot, obs: Path | None) -> dict[str, Any]:
    display = runtime_engine.to_display_snapshot(snap)
    return {
        "mode": mode,
        "schema": RUNTIME_SCHEMA,
        "state": snap.state,
        "ready": snap.ready,
        "prewarm_state": snap.prewarm_state,
        "chatbox_ready": snap.chatbox_ready,
        "last_seq": snap.last_seq,
        "display_state": display.state,
        "display_progress": f"{display.progress_done}/{display.progress_total}",
        "close_permitted": display.close_permitted,
        "anomalies": [a.as_dict() for a in snap.anomalies],
        "observation": str(obs) if obs else None,
    }


def _run_headless_runtime_replay(args: argparse.Namespace) -> int:
    path = Path(args.replay)
    stream = runtime_events.RuntimeEventStream()
    for _line_no, line in read_jsonl_lines(path):
        stream.feed_line(line)
    snap = runtime_engine.evaluate(stream.events, stream.anomalies)
    obs = _default_obs_path(args, path)
    _write_runtime_observation(
        obs, snap, extra={"headless": True, "mode": "runtime_replay", "source": str(path)}
    )
    print(json.dumps(_runtime_summary("headless_runtime_replay", snap, obs), ensure_ascii=False))
    return 0


def _run_headless_runtime_live(args: argparse.Namespace) -> int:
    source = build_source(
        events=args.events,
        bringup_dir=args.bringup_dir,
        runtime_dir=getattr(args, "runtime_dir", None),
        tag=args.tag,
    )
    stream = runtime_events.RuntimeEventStream()
    tail = TailReader()
    current_path: Path | None = None
    started = time.monotonic()
    ui_started_wall = time.time()
    prefer_main = os.environ.get("EUREKA_LAZY_RUNTIME", "1") != "0"
    obs = _default_obs_path(args, None)
    snap = runtime_engine.RuntimeSnapshot()
    while True:
        now = time.monotonic()
        path = None
        if getattr(source, "runtime_dir", None) is not None:
            path = source.resolve_runtime_now(
                ui_started_wall,
                args.stale_grace_s,
                prefer_main=prefer_main,
                since_start_s=now - started,
            )
        else:
            path = source.resolve_now()
        if path is not None and path != current_path:
            current_path = path
            stream = runtime_events.RuntimeEventStream()
            tail.set_path(path)
        for line in tail.read_new():
            stream.feed_line(line)
        if stream.events or stream.anomalies:
            snap = runtime_engine.evaluate(stream.events, stream.anomalies)
            _write_runtime_observation(
                obs, snap, extra={"headless": True, "mode": "runtime_live"}
            )
        terminal = bool(
            snap.ready
            or snap.fatal_error
            or snap.cancelled
            or snap.prewarm_state in ("done", "degraded", "skipped")
            or (
                snap.chatbox_ready
                and snap.run_terminal_status == "ok"
                and snap.prewarm_state == "idle"
            )
        )
        if terminal or snap.anomalies:
            break
        if now - started > args.max_s:
            snap = runtime_engine.with_undecidable(
                snap, f"等待超过 {args.max_s:0.0f}s 仍无终态事件"
            )
            _write_runtime_observation(
                obs, snap, extra={"headless": True, "mode": "runtime_live", "timeout": True}
            )
            break
        time.sleep(max(0.02, args.poll_ms / 1000.0))
    _write_runtime_observation(obs, snap, extra={"headless": True, "mode": "runtime_live"})
    print(json.dumps(_runtime_summary("headless_runtime_live", snap, obs), ensure_ascii=False))
    return 0


def _run_headless_live(args: argparse.Namespace) -> int:
    source = build_source(events=args.events, bringup_dir=args.bringup_dir, tag=args.tag)
    stream = EventStream()
    tail = TailReader()
    current_path: Path | None = None
    started = time.monotonic()
    last_change = started
    obs_path = _default_obs_path(args, None)
    recorder = ObservationRecorder(obs_path, mock=False, render_epoch=1)
    snap = Snapshot()
    while True:
        now = time.monotonic()
        path = source.resolve_now()
        if path is not None and path != current_path:
            current_path = path
            stream = EventStream()
            tail.set_path(path)
        changed = False
        for line in tail.read_new():
            if stream.feed_line(line) is not None:
                changed = True
        if changed:
            last_change = now
            snap = evaluate(stream.events, stream.anomalies, stream.phase_order)
            if mock_events.is_mock_events(stream.events):
                recorder.mock = True
            recorder.record(snap, extra={"headless": True, "stalled": now - last_change > args.stall_s})
            if snap.run_terminal_seq is not None:
                break
        if now - started > args.max_s:
            snap = with_undecidable(snap, f"等待超过 {args.max_s:0.0f}s 仍无终态事件")
            recorder.record(snap, extra={"headless": True, "timeout": True})
            break
        time.sleep(max(0.02, args.poll_ms / 1000.0))
    recorder.record(snap, extra={"headless": True})
    print(json.dumps({"mode": "headless_live", "state": snap.state, "last_seq": snap.last_seq}, ensure_ascii=False))
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    schema = _resolve_schema(args)
    synthetic: list[dict[str, Any]] | None = None

    if schema == "runtime":
        # Runtime events are consumed by the runtime engine.  Replay / headless
        # are the machine-test paths; window mode tails the live event file.
        if args.no_window or args.replay:
            if args.replay:
                return _run_headless_runtime_replay(args)
            return _run_headless_runtime_live(args)
    else:
        synthetic = _load_synthetic(args)
        if args.no_window:
            if synthetic is not None:
                return _run_headless_synthetic(synthetic, args)
            return _run_headless_live(args)

    if not args.no_single_instance:
        tag = args.tag or ("mock" if args.mock_events else (_source_tag(args)))
        if not acquire_instance(tag):
            if sys.stderr is not None:
                print(
                    f"startup_ui: another window already running for tag={tag}",
                    file=sys.stderr,
                )
            return 2

    app = App(args)
    if synthetic is not None:
        app.synthetic = synthetic
        app.synthetic_index = 0
    return app.run_window()


def _source_tag(args: argparse.Namespace) -> str:
    from .paths import default_tag

    return args.tag or default_tag()


if __name__ == "__main__":
    raise SystemExit(main())
