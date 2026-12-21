# -*- coding: utf-8 -*-
"""L-A soak orchestrator (Eureka long-run stability, Wave 1b).

Runs an ISOLATED soak of the REAL auxiliary/guardian/B7/log-rotation code paths:

  1) Guardian engine (real u0_aux_guardian.AuxGuardian) with a real subprocess ward
     (ward_stub.py) on an isolated port -> exercises spawn / respawn / backoff /
     ordered-death / orphan protection / single-instance / resource guard.
  2) B7 worker (real b7_worker) against a TEMP EUREKA_B7_DIR -> exercises tick,
     status freshness, lock contention between two instances.
  3) Log rotation (real u0_log_rotation) high-frequency single-writer -> threshold,
     bounded size, no-lost-lines; archive quota boundedness.
  4) Parent watchdog (real u0_parent_watchdog) -> parent kill -> baby self-exits.

Isolation: isolated port (26300+), temp work dir, temp B7 dir. NEVER touches the
shared kernel(23336/37500), bridge(8770/27576), HSG(8779/39180), B7 worker(34980),
Cherry, or an external dev stack. Shared-port owners are snapshotted before/after.

Authorized long-run: approval_ref=human-20261205-longrun-soak. Code-level watchdog
(total wall deadline) + per-segment checkpoint + finally cleanup.

Samples: samples.jsonl (every --sample-interval s). Checkpoints: checkpoint.json
(per segment). Live state: run_state.json. Injections: injections.jsonl.
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.request

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(_HERE))
_MODULES = os.path.join(_ROOT, "modules")
_MODULE0 = os.path.join(_MODULES, "模块0_核适配层")
for _p in (_ROOT, _MODULES, _MODULE0):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import psutil  # noqa: E402

import u0_aux_guardian as _aux_mod  # noqa: E402  (real guardian engine under test)
import b7_protocol as _proto_mod     # noqa: E402  (real B7 protocol)

_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


# ---------------------------------------------------------------------------
# low-level helpers
# ---------------------------------------------------------------------------
def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def avail_mb() -> float:
    try:
        return round(psutil.virtual_memory().available / 1048576.0, 1)
    except Exception:
        return -1.0


def pid_alive(pid: int) -> bool:
    if not pid or pid <= 0:
        return False
    try:
        return psutil.Process(int(pid)).is_running()
    except Exception:
        return False


def pmetrics(pid) -> dict:
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return {"alive": False, "err": "bad_pid"}
    try:
        p = psutil.Process(pid)
        with p.oneshot():
            m = {
                "alive": True,
                "rss_mb": round(p.memory_info().rss / 1048576.0, 2),
                "threads": p.num_threads(),
            }
            try:
                m["handles"] = p.num_handles()
            except Exception:
                m["handles"] = None
            try:
                m["cpu"] = round(p.cpu_percent(None), 2)
            except Exception:
                m["cpu"] = None
            m["ctime"] = round(p.create_time(), 3)
            return m
    except Exception as exc:  # noqa: BLE001
        return {"alive": False, "err": type(exc).__name__}


def port_listening(port: int, timeout_s: float = 0.25) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", int(port)), timeout=timeout_s):
            return True
    except OSError:
        return False


def port_owner(port: int):
    try:
        for conn in psutil.net_connections(kind="inet"):
            la = getattr(conn, "laddr", None)
            if la is not None and la.port == int(port) and conn.pid:
                return int(conn.pid)
    except Exception:
        pass
    return None


def http_ok(port: int, path: str = "/api/summary", timeout_s: float = 1.0) -> bool:
    url = "http://127.0.0.1:%d%s" % (int(port), path)
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        resp = opener.open(url, timeout=timeout_s)
        try:
            return 200 <= int(getattr(resp, "status", 0) or 0) < 300
        finally:
            resp.close()
    except Exception:
        return False


def pick_free_port(base: int, span: int = 40) -> int:
    for p in range(base, base + span):
        if p in _SHARED_PORTS:
            continue
        if not port_listening(p, 0.1):
            return p
    raise RuntimeError("no free port in %d..%d" % (base, base + span))


# shared-stack ports that must NEVER be touched
_SHARED_PORTS = {
    23336, 37500, 8770, 27576, 8779, 39180, 34980, 3004, 23732, 4096, 8781,
}


class Soak:
    def __init__(self, args) -> None:
        self.args = args
        self.outdir = os.path.abspath(args.outdir)
        self.work = os.path.join(self.outdir, "work")
        self.port = args.port
        self.segments = int(args.segments)
        self.segment_s = float(args.segment_seconds)
        self.sample_interval = float(args.sample_interval)
        self.ticks_enable = True
        self.gen = 0
        self.stop_evt = threading.Event()
        self.lock = threading.Lock()
        self.current_segment = 1
        self.start_ts = 0.0
        self.tracked_extra = {}     # label -> pid (currently running)
        self.retired = []           # pids expected dead
        self.injections = []        # ordered dicts
        self.guardian = None
        self.guardian_thread = None
        self.ward_port = self.port
        self.b7dir = os.path.join(self.work, "b7")
        self.ledger = os.path.join(self.b7dir, "ledger.jsonl")
        self.anchors = os.path.join(self.b7dir, "anchors")
        self.ward_log = os.path.join(self.work, "ward.log")
        self.ward_child_pid_file = os.path.join(self.work, "ward_child.pid")
        self.ward_unhealthy_file = os.path.join(self.work, "ward_unhealthy.flag")
        self.b7_worker_proc = None
        self.b7_worker2_proc = None
        self.shared_ports = sorted(_SHARED_PORTS)
        self.shared_before = {}
        self.shared_after = {}
        self.real_b7_before = None
        self.real_b7_after = None
        self.errors = []
        self._aux = None
        self._proto = None
        self._avail_low_streak = 0

    # -- setup -------------------------------------------------------------
    def prepare(self) -> None:
        self._aux = _aux_mod
        self._proto = _proto_mod
        for d in (self.outdir, self.work, self.b7dir, self.anchors,
                  os.path.join(self.work, "guardian"), os.path.join(self.work, "logs")):
            os.makedirs(d, exist_ok=True)
        # truncate outputs of this run
        for f in (os.path.join(self.outdir, "samples.jsonl"),
                  os.path.join(self.outdir, "injections.jsonl"),
                  os.path.join(self.work, "ward.log")):
            try:
                os.remove(f)
            except FileNotFoundError:
                pass
        # empty (valid) ledger + anchors
        open(self.ledger, "w", encoding="utf-8").close()
        try:
            os.remove(self.ward_unhealthy_file)
        except FileNotFoundError:
            pass
        # snapshot shared-port owners (zero-touch proof)
        for p in self.shared_ports:
            self.shared_before[str(p)] = port_owner(p)
        # snapshot real data/b7 (must not be written)
        try:
            real_b7 = self._proto.default_b7_dir()
        except Exception:
            real_b7 = os.path.join(_MODULE0, "data", "b7")
        self.real_b7_path = real_b7
        self.real_b7_before = self._dir_stat(real_b7)

    @staticmethod
    def _dir_stat(path: str) -> dict:
        try:
            st = os.stat(path)
            return {"exists": True, "mtime": st.st_mtime_ns, "size": st.st_size}
        except FileNotFoundError:
            return {"exists": False}
        except OSError as exc:
            return {"exists": None, "err": type(exc).__name__}

    # -- guardian ----------------------------------------------------------
    def _ward_env(self) -> dict:
        env = {str(k): str(v) for k, v in os.environ.items()}
        env["PYTHONPATH"] = _MODULES
        env["MODULE0_DIR"] = _MODULE0
        env["EUREKA_PROJECT_ROOT"] = _ROOT
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        env["WARD_LOG"] = self.ward_log
        env["WARD_SPAWN_CHILD"] = "1"
        env["WARD_CHILD_PID_FILE"] = self.ward_child_pid_file
        env["WARD_UNHEALTHY_FILE"] = self.ward_unhealthy_file
        env.pop("DEEPSEEK_API_KEY", None)
        return env

    def _build_guardian(self) -> None:
        aux = self._aux
        gdir = os.path.join(self.work, "guardian")
        paths = aux.AuxGuardPaths(
            guard_record=os.path.join(gdir, "guard.json"),
            lock=os.path.join(gdir, "guard.lock"),
            launch_lock=os.path.join(gdir, "launch.lock"),
            events=os.path.join(gdir, "events.log"),
            ward_stdout=os.path.join(gdir, "ward.out"),
            ward_stderr=os.path.join(gdir, "ward.err"),
            guard_stdout=os.path.join(gdir, "guard.out"),
            guard_stderr=os.path.join(gdir, "guard.err"),
        )
        ward_stub = os.path.join(_HERE, "ward_stub.py")
        env = self._ward_env()
        port = self.ward_port

        def spawn_ward(parent_pid, suspended=False):
            argv = [sys.executable, ward_stub, "--port", str(port),
                    "--bridge-url", "http://127.0.0.1:%d" % port,
                    "--parent-pid", str(int(parent_pid or 0))]
            out = open(paths.ward_stdout, "a", encoding="utf-8")
            err = open(paths.ward_stderr, "a", encoding="utf-8")
            try:
                return subprocess.Popen(
                    argv, cwd=_ROOT, env=env, stdin=subprocess.DEVNULL,
                    stdout=out, stderr=err, creationflags=_NO_WINDOW,
                    close_fds=True)
            finally:
                out.close()
                err.close()

        def health():
            return http_ok(port)

        thr = {
            "miss_threshold": 1,
            "poll_interval_s": 0.3,
            "restart_backoff_s": (0.2, 0.4, 0.8),
            "max_restarts_per_window": 60,
            "restart_window_s": 3600.0,
            "stable_reset_s": 15.0,
            "ward_startup_grace_s": 1.0,
        }
        self.guardian = aux.AuxGuardian(
            name="hsg",
            paths=paths,
            kernel_base=None,
            kernel_probe_fn=lambda: True,
            spawn_ward_fn=spawn_ward,
            ward_health_fn=health,
            ward_conflict_fn=lambda: False,      # isolated port we own; never foreign
            ward_alive_extra_fn=health,          # unhealthy/staleness path (CUI-like)
            adopt_pid_fn=lambda: port_owner(port),
            terminate_ward_fn=lambda pid: aux.stop_pid(int(pid), tree=True),
            thresholds=thr,
            job_factory=lambda: None,            # use parent-pid orphan protection
            ward_marker="ward_stub",
            ward_port=port,
        )

    def start_guardian(self) -> None:
        self._build_guardian()
        self.guardian_thread = threading.Thread(
            target=self.guardian.run, name="aux-guardian", daemon=True)
        self.guardian_thread.start()

    def wait_ward_up(self, timeout_s: float = 30.0):
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            wp = getattr(self.guardian, "ward_pid", None)
            if wp and pid_alive(wp) and http_ok(self.ward_port):
                return wp
            time.sleep(0.2)
        return None

    # -- b7 worker ---------------------------------------------------------
    def start_b7_worker(self) -> None:
        env = self._ward_env()
        env["EUREKA_B7_DIR"] = self.b7dir
        env.pop("EUREKA_B7_WORKER_TEST_HOOKS", None)
        env.pop("EUREKA_B7_PARENT_PID", None)
        budget = int(self.segments * self.segment_s + 120)
        argv = [sys.executable, "-m", "模块0_核适配层.b7_worker",
                "--run", "--b7-dir", self.b7dir, "--ledger", self.ledger,
                "--anchors", self.anchors, "--interval-ms", "300",
                "--heartbeat-ms", "1000", "--max-runtime-s", str(budget)]
        out = os.path.join(self.work, "logs", "b7_worker.out")
        err = os.path.join(self.work, "logs", "b7_worker.err")
        fo = open(out, "a", encoding="utf-8")
        fe = open(err, "a", encoding="utf-8")
        try:
            self.b7_worker_proc = subprocess.Popen(
                argv, cwd=_ROOT, env=env, stdin=subprocess.DEVNULL,
                stdout=fo, stderr=fe, creationflags=_NO_WINDOW, close_fds=True)
        finally:
            fo.close()
            fe.close()

    def b7_status(self) -> dict:
        proto = self._proto
        out = {"tick_gen": None, "trips_lines": 0, "status_age_s": None,
               "status_state": None}
        try:
            tick = proto.read_tick(self.b7dir)
            out["tick_gen"] = tick.generation if tick else None
        except Exception as exc:  # noqa: BLE001
            out["tick_err"] = type(exc).__name__
        try:
            st = os.path.join(self.b7dir, "status.json")
            out["status_age_s"] = round(time.time() - os.path.getmtime(st), 2)
            with open(st, "r", encoding="utf-8") as fh:
                out["status_state"] = json.load(fh).get("state")
        except Exception:
            pass
        try:
            tp = os.path.join(self.b7dir, "trips.jsonl")
            if os.path.isfile(tp):
                with open(tp, "rb") as fh:
                    out["trips_lines"] = sum(1 for _ in fh)
        except Exception:
            pass
        return out

    def _tick_loop(self) -> None:
        proto = self._proto
        proto.ensure_b7_dir(self.b7dir)
        while not self.stop_evt.is_set():
            try:
                self.gen += 1
                proto.write_tick(self.b7dir, proto.Tick(
                    generation=self.gen, reason="soak-tick"))
            except Exception as exc:  # noqa: BLE001
                self._note_error("tick_write", exc)
            self.stop_evt.wait(1.0)

    # -- sampling ----------------------------------------------------------
    def _guard_record(self) -> dict:
        try:
            p = os.path.join(self.work, "guardian", "guard.json")
            with open(p, "r", encoding="utf-8") as fh:
                return json.load(fh)
        except Exception:
            return {}

    def _log_bytes(self, path: str) -> int:
        try:
            if os.path.isdir(path):
                total = 0
                for root_, _, files in os.walk(path):
                    for f in files:
                        try:
                            total += os.path.getsize(os.path.join(root_, f))
                        except OSError:
                            pass
                return total
            return os.path.getsize(path)
        except OSError:
            return 0

    def sample_once(self, seg: int) -> dict:
        gr = self._guard_record()
        ward_pid = gr.get("wardPid") or getattr(self.guardian, "ward_pid", None)
        b7pid = self.b7_worker_proc.pid if self.b7_worker_proc else None
        logs_dir = os.path.join(self.work, "logs")
        sample = {
            "ts": now_iso(),
            "t": round(time.time() - self.start_ts, 1),
            "segment": seg,
            "avail_mb": avail_mb(),
            "guardian": {
                "pid": os.getpid(),
                "state": gr.get("state"),
                "ward_pid": ward_pid,
                "restart_total": (gr.get("restart") or {}).get("total"),
                "orphan": gr.get("orphanProtection"),
                "proc": pmetrics(os.getpid()),
            },
            "ward": pmetrics(ward_pid) if ward_pid else {"alive": False},
            "b7_worker": pmetrics(b7pid) if b7pid else {"alive": False},
            "logs": {
                "guardian_events": self._log_bytes(
                    os.path.join(self.work, "guardian", "events.log")),
                "ward_log": self._log_bytes(self.ward_log),
                "ward_stdout": self._log_bytes(
                    os.path.join(self.work, "guardian", "ward.out")),
                "b7_out": self._log_bytes(os.path.join(logs_dir, "b7_worker.out")),
                "b7_err": self._log_bytes(os.path.join(logs_dir, "b7_worker.err")),
            },
            "b7": self.b7_status(),
        }
        # orphan / unexpected-survivor check
        surviving = [pid for pid in list(self.retired) if pid_alive(pid)]
        sample["retired_alive"] = surviving
        missing = []
        if ward_pid and not pid_alive(ward_pid):
            missing.append("ward")
        if b7pid and not pid_alive(b7pid):
            missing.append("b7_worker")
        sample["expect_alive_missing"] = missing
        return sample

    def _sampler(self) -> None:
        path = os.path.join(self.outdir, "samples.jsonl")
        while not self.stop_evt.is_set():
            try:
                s = self.sample_once(self.current_segment)
                with self.lock:
                    with open(path, "a", encoding="utf-8") as fh:
                        fh.write(json.dumps(s, ensure_ascii=False) + "\n")
                self._write_run_state(s)
            except Exception as exc:  # noqa: BLE001
                self._note_error("sampler", exc)
            self.stop_evt.wait(self.sample_interval)

    def _write_run_state(self, s: dict) -> None:
        try:
            st = {
                "elapsed_s": s["t"], "segment": s["segment"],
                "avail_mb": s["avail_mb"], "ward_pid": s["guardian"]["ward_pid"],
                "restart_total": s["guardian"]["restart_total"],
                "b7_worker_alive": s["b7_worker"].get("alive"),
                "retired_alive": s["retired_alive"], "done": False,
                "updated": now_iso(),
            }
            p = os.path.join(self.work, "run_state.json")
            tmp = p + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(st, fh)
            os.replace(tmp, p)
        except Exception:
            pass

    # -- injections --------------------------------------------------------
    def _note_error(self, where: str, exc: BaseException) -> None:
        self.errors.append("%s: %r" % (where, exc))

    def _read_ward_child(self):
        try:
            with open(self.ward_child_pid_file, "r", encoding="utf-8") as fh:
                return int(fh.read().strip())
        except Exception:
            return None

    def _record_injection(self, rec: dict) -> None:
        rec["ts"] = now_iso()
        rec["segment"] = self.current_segment
        self.injections.append(rec)
        try:
            with self.lock:
                with open(os.path.join(self.outdir, "injections.jsonl"), "a",
                          encoding="utf-8") as fh:
                    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        except Exception:
            pass

    def inject_kill_ward(self, tag: str) -> dict:
        old = getattr(self.guardian, "ward_pid", None)
        gr0 = self._guard_record()
        rt0 = (gr0.get("restart") or {}).get("total")
        child_before = self._read_ward_child()
        t0 = time.time()
        rec = {"kind": "kill_ward", "tag": tag, "old_ward_pid": old,
               "ward_child_before": child_before, "restart_before": rt0}
        if old:
            try:
                self._aux.stop_pid(int(old), tree=True)
            except Exception as exc:  # noqa: BLE001
                rec["kill_err"] = repr(exc)
            self.retired.append(int(old))
            if child_before:
                self.retired.append(int(child_before))
        # wait for respawn
        deadline = time.time() + 25.0
        new_pid = None
        while time.time() < deadline:
            wp = getattr(self.guardian, "ward_pid", None)
            if wp and wp != old and pid_alive(wp) and http_ok(self.ward_port):
                new_pid = wp
                break
            time.sleep(0.2)
        gr1 = self._guard_record()
        rt1 = (gr1.get("restart") or {}).get("total")
        child_after = self._read_ward_child()
        rec.update({
            "respawn_pid": new_pid,
            "respawn_ok": bool(new_pid),
            "respawn_latency_s": round(time.time() - t0, 2),
            "old_gone": not pid_alive(old) if old else None,
            "child_before_gone": not pid_alive(child_before) if child_before else None,
            "restart_after": rt1,
            "restart_delta": (rt1 - rt0) if (rt0 is not None and rt1 is not None) else None,
            "ward_child_after": child_after,
        })
        self._record_injection(rec)
        return rec

    def inject_unhealthy(self) -> dict:
        old = getattr(self.guardian, "ward_pid", None)
        gr0 = self._guard_record()
        rt0 = (gr0.get("restart") or {}).get("total")
        open(self.ward_unhealthy_file, "w").close()
        t0 = time.time()
        rec = {"kind": "unhealthy", "old_ward_pid": old, "restart_before": rt0}
        deadline = time.time() + 25.0
        new_pid = None
        while time.time() < deadline:
            wp = getattr(self.guardian, "ward_pid", None)
            if wp and wp != old and pid_alive(wp):
                new_pid = wp
                break
            time.sleep(0.2)
        # remove trigger so the new ward is healthy
        try:
            os.remove(self.ward_unhealthy_file)
        except FileNotFoundError:
            pass
        # wait new ward healthy
        deadline = time.time() + 15.0
        healthy = False
        while time.time() < deadline:
            if http_ok(self.ward_port):
                healthy = True
                break
            time.sleep(0.2)
        gr1 = self._guard_record()
        rt1 = (gr1.get("restart") or {}).get("total")
        rec.update({
            "respawn_pid": new_pid,
            "respawn_ok": bool(new_pid),
            "respawn_latency_s": round(time.time() - t0, 2),
            "new_healthy": healthy,
            "restart_after": rt1,
            "restart_delta": (rt1 - rt0) if (rt0 is not None and rt1 is not None) else None,
        })
        if old:
            self.retired.append(int(old))
        self._record_injection(rec)
        return rec

    def inject_b7_contention(self) -> dict:
        env = self._ward_env()
        env["EUREKA_B7_DIR"] = self.b7dir
        env.pop("EUREKA_B7_WORKER_TEST_HOOKS", None)
        argv = [sys.executable, "-m", "模块0_核适配层.b7_worker",
                "--run", "--b7-dir", self.b7dir, "--ledger", self.ledger,
                "--anchors", self.anchors, "--interval-ms", "300",
                "--max-runtime-s", "8", "--lock-wait-s", "2"]
        out = os.path.join(self.work, "logs", "b7_worker2.out")
        err = os.path.join(self.work, "logs", "b7_worker2.err")
        t0 = time.time()
        with open(out, "w", encoding="utf-8") as fo, open(err, "w", encoding="utf-8") as fe:
            proc = subprocess.Popen(argv, cwd=_ROOT, env=env,
                                    stdin=subprocess.DEVNULL, stdout=fo, stderr=fe,
                                    creationflags=_NO_WINDOW, close_fds=True)
        self.tracked_extra["b7_worker2"] = proc.pid
        try:
            rc = proc.wait(timeout=20)
        except subprocess.TimeoutExpired:
            proc.kill()
            rc = "timeout_killed"
        dur = round(time.time() - t0, 2)
        self.tracked_extra.pop("b7_worker2", None)
        # count output lines (spam check)
        def _lines(p):
            try:
                with open(p, "rb") as fh:
                    return sum(1 for _ in fh)
            except OSError:
                return 0
        rec = {"kind": "b7_contention", "rc": rc, "duration_s": dur,
               "out_lines": _lines(out), "err_lines": _lines(err),
               "primary_alive": pid_alive(self.b7_worker_proc.pid)
               if self.b7_worker_proc else None}
        self._record_injection(rec)
        return rec

    def run_log_rotation(self) -> dict:
        """Two single-writer runs: (L1) no-loss with high archive quota; (L2) bounded quota."""
        mod = os.path.join(self.work, "rotation")
        os.makedirs(mod, exist_ok=True)
        writer = os.path.join(_HERE, "log_writer.py")
        results = {}
        specs = [
            ("L1_noloss", 4096, 3, 1200, "1000"),   # keep all archives -> no lost lines
            ("L2_quota", 4096, 3, 1200, "5"),       # small quota -> bounded archive
        ]
        for name, mb, bc, cnt, amax in specs:
            path = os.path.join(mod, name + ".log")
            # clean dir for deterministic count
            for root_, dirs, files in os.walk(os.path.dirname(path)):
                pass
            try:
                os.remove(path)
            except FileNotFoundError:
                pass
            report = os.path.join(mod, name + ".report.json")
            env = self._ward_env()
            env["EUREKA_BRIDGE_ARCHIVE_MAX_FILES"] = amax
            argv = [sys.executable, writer, "--path", path, "--max-bytes", str(mb),
                    "--backup-count", str(bc), "--count", str(cnt),
                    "--prefix", name, "--report", report]
            t0 = time.time()
            proc = subprocess.Popen(argv, cwd=_ROOT, env=env,
                                    stdin=subprocess.DEVNULL,
                                    stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL,
                                    creationflags=_NO_WINDOW, close_fds=True)
            rc = proc.wait(timeout=120)
            dur = round(time.time() - t0, 2)
            data = {}
            try:
                with open(report, "r", encoding="utf-8") as fh:
                    data = json.load(fh)
            except Exception as exc:  # noqa: BLE001
                data = {"report_error": repr(exc)}
            # measure files + line accounting
            active = path
            backups = ["%s.%d" % (path, i) for i in range(1, bc + 1)]
            archive_dir = os.path.join(os.path.dirname(path), "archive")
            archives = []
            try:
                archives = [os.path.join(archive_dir, f)
                            for f in os.listdir(archive_dir)]
            except OSError:
                pass
            all_files = [f for f in ([active] + backups + archives) if os.path.isfile(f)]
            total_lines = 0
            uniq = set()
            for f in all_files:
                try:
                    with open(f, "r", encoding="utf-8", errors="ignore") as fh:
                        for ln in fh:
                            ln = ln.strip()
                            if ln:
                                total_lines += 1
                                uniq.add(ln)
                except OSError:
                    pass
            results[name] = {
                "rc": rc, "duration_s": dur, "report": data,
                "active_size": os.path.getsize(active) if os.path.isfile(active) else 0,
                "backups_present": [os.path.basename(b) for b in backups
                                    if os.path.isfile(b)],
                "archive_count": len(archives),
                "total_lines_on_disk": total_lines,
                "unique_lines_on_disk": len(uniq),
                "max_bytes": mb, "backup_count": bc, "count_requested": cnt,
                "archive_max": amax,
            }
        self._record_injection({"kind": "log_rotation", "results": results})
        return results

    def run_parent_watchdog(self) -> dict:
        par_script = os.path.join(_HERE, "pw_parent.py")
        own_marker = os.path.join(self.work, "pw_parent.marker")
        baby_marker = os.path.join(self.work, "pw_baby.marker")
        pw_log = os.path.join(self.work, "pw.log")
        for f in (own_marker, baby_marker):
            try:
                os.remove(f)
            except FileNotFoundError:
                pass
        env = self._ward_env()
        proc = subprocess.Popen(
            [sys.executable, par_script, "--baby-marker", baby_marker,
             "--own-marker", own_marker, "--log", pw_log],
            cwd=_ROOT, env=env, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=_NO_WINDOW, close_fds=True)
        parent_pid = proc.pid
        self.tracked_extra["pw_parent"] = parent_pid
        # wait baby up
        baby_pid = None
        deadline = time.time() + 20.0
        while time.time() < deadline:
            try:
                with open(baby_marker, "r", encoding="utf-8") as fh:
                    baby_pid = int(fh.read().strip())
                    if pid_alive(baby_pid):
                        break
            except Exception:
                pass
            time.sleep(0.2)
        rec = {"kind": "parent_watchdog", "parent_pid": parent_pid,
               "baby_pid": baby_pid, "baby_up": pid_alive(baby_pid) if baby_pid else False}
        if baby_pid:
            # kill ONLY parent (no tree) -> baby must self-exit via watchdog
            try:
                psutil.Process(parent_pid).kill()
            except Exception as exc:  # noqa: BLE001
                rec["kill_parent_err"] = repr(exc)
            self.tracked_extra.pop("pw_parent", None)
            deadline = time.time() + 15.0
            self_gone = False
            while time.time() < deadline:
                if not pid_alive(baby_pid):
                    self_gone = True
                    break
                time.sleep(0.2)
            rec["baby_self_gone"] = self_gone
            rec["baby_orphan"] = pid_alive(baby_pid)
            if pid_alive(baby_pid):
                # cleanup orphan precisely
                try:
                    psutil.Process(baby_pid).kill()
                except Exception:
                    pass
        else:
            rec["baby_self_gone"] = None
        # ensure parent gone
        if pid_alive(parent_pid):
            try:
                psutil.Process(parent_pid).kill()
            except Exception:
                pass
        self._record_injection(rec)
        return rec

    # -- main --------------------------------------------------------------
    def checkpoint(self, seg: int, extra: dict = None) -> None:
        try:
            cp = {
                "ts": now_iso(),
                "elapsed_s": round(time.time() - self.start_ts, 1),
                "segment_done": seg,
                "avail_mb": avail_mb(),
                "ward_pid": getattr(self.guardian, "ward_pid", None),
                "restart_total": (self._guard_record().get("restart") or {}).get("total"),
                "injections": len(self.injections),
                "errors": self.errors[-10:],
            }
            if extra:
                cp.update(extra)
            p = os.path.join(self.work, "checkpoint.json")
            tmp = p + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(cp, fh, ensure_ascii=False)
            os.replace(tmp, p)
        except Exception:
            pass

    def current_avail_gate_ok(self) -> bool:
        return avail_mb() >= 6144.0

    def _rss_gate_exceeded(self) -> bool:
        pids = [os.getpid()]
        try:
            if getattr(self, "guardian", None) is not None and self.guardian.ward_pid:
                pids.append(int(self.guardian.ward_pid))
            if self.b7_worker_proc is not None:
                pids.append(int(self.b7_worker_proc.pid))
        except Exception:
            pass
        for pid in pids:
            try:
                if pid_alive(pid):
                    rss = psutil.Process(pid).memory_info().rss / 1048576.0
                    if rss > 1024.0:
                        return True
            except Exception:
                continue
        return False

    def _owned_live_pids(self) -> set:
        s = {os.getpid()}
        try:
            if getattr(self, "guardian", None) is not None and self.guardian.ward_pid:
                s.add(int(self.guardian.ward_pid))
            if self.b7_worker_proc is not None:
                s.add(int(self.b7_worker_proc.pid))
        except Exception:
            pass
        for pid in list(self.tracked_extra.values()):
            try:
                s.add(int(pid))
            except Exception:
                pass
        return s

    def _real_b7_proof(self) -> dict:
        proof = {"before": self.real_b7_before, "after": self.real_b7_after}
        for fname in ("status.json", "shard.lock"):
            p = os.path.join(self.real_b7_path, fname)
            pid = None
            try:
                with open(p, "r", encoding="utf-8") as fh:
                    d = json.load(fh)
                if isinstance(d, dict):
                    pid = d.get("pid")
            except Exception:
                pass
            proof[fname + "_pid"] = pid
        owned = self._owned_live_pids()
        proof["owned_live_pids"] = sorted(owned)
        written = False
        for fname in ("status.json", "shard.lock"):
            pid = proof.get(fname + "_pid")
            if pid and int(pid) in owned:
                written = True
        proof["written_by_us"] = written
        proof["temp_b7_dir"] = self.b7dir
        proof["temp_b7_is_real_path"] = (
            os.path.normcase(os.path.abspath(self.b7dir))
            == os.path.normcase(os.path.abspath(self.real_b7_path)))
        return proof

    def run(self) -> int:
        self.prepare()
        self.start_ts = time.time()
        self.shared_before = {str(p): port_owner(p) for p in self.shared_ports}
        self.start_guardian()
        ward = self.wait_ward_up()
        if not ward:
            self._note_error("preflight", "ward did not come up")
            self.finalize(aborted="ward_not_up")
            return 4
        self.start_b7_worker()
        # feeder + sampler threads
        tick_t = threading.Thread(target=self._tick_loop, name="tick", daemon=True)
        tick_t.start()
        sampler_t = threading.Thread(target=self._sampler, name="sampler", daemon=True)
        sampler_t.start()

        total_budget = self.segments * self.segment_s
        hard_deadline = self.start_ts + total_budget + 180.0  # code-level watchdog
        try:
            for seg in range(1, self.segments + 1):
                if time.time() > hard_deadline:
                    self._note_error("watchdog", "hard deadline hit before seg %d" % seg)
                    break
                self.current_segment = seg
                seg_end = self.start_ts + seg * self.segment_s
                # segment-specific injection at segment start
                if seg == 2:
                    self.inject_kill_ward("kill_1")
                elif seg == 3:
                    self.inject_unhealthy()
                elif seg == 4:
                    self.inject_b7_contention()
                    self.run_log_rotation()
                elif seg == 5:
                    self.inject_kill_ward("kill_2")
                    self.run_parent_watchdog()
                # wait until segment end (sampler + tick run in background)
                while time.time() < seg_end and time.time() < hard_deadline:
                    av = avail_mb()
                    if av < 5800.0:
                        self._note_error(
                            "resource_gate",
                            "avail %.1f < 5800 hard-floor during seg %d -> stop"
                            % (av, seg))
                        seg = 10 ** 9
                        break
                    if av < 6144.0:
                        self._avail_low_streak += 1
                        if self._avail_low_streak == 1:
                            self._record_injection({
                                "kind": "resource_marginal_breach",
                                "avail_mb": av,
                                "note": "sustained-gate counter started (≤6144)"})
                    else:
                        self._avail_low_streak = 0
                    if self._avail_low_streak >= 3:
                        self._note_error(
                            "resource_gate",
                            "avail<6144 for 3 consecutive samples during seg %d -> stop"
                            % seg)
                        seg = 10 ** 9
                        break
                    if self._rss_gate_exceeded():
                        self._note_error(
                            "resource_gate",
                            "self RSS>1GB during seg %d -> stop" % seg)
                        seg = 10 ** 9
                        break
                    self.stop_evt.wait(5.0)
                if seg > self.segments:
                    self.current_segment = self.segments
                    break
                # checkpoint
                extra = {"segment_metrics": self._segment_rollup(seg)}
                self.checkpoint(seg, extra)
        finally:
            self.stop_evt.set()
            try:
                tick_t.join(timeout=5)
            except Exception:
                pass
            self.shutdown()
        self.finalize()
        return 0

    def _segment_rollup(self, seg: int) -> dict:
        # last sample of this segment from samples.jsonl (best-effort)
        try:
            path = os.path.join(self.outdir, "samples.jsonl")
            last = None
            with open(path, "r", encoding="utf-8") as fh:
                for line in fh:
                    s = json.loads(line)
                    if s.get("segment") == seg:
                        last = s
            if not last:
                return {}
            return {
                "t": last["t"], "avail_mb": last["avail_mb"],
                "ward_rss_mb": last["ward"].get("rss_mb"),
                "ward_threads": last["ward"].get("threads"),
                "ward_handles": last["ward"].get("handles"),
                "b7_rss_mb": last["b7_worker"].get("rss_mb"),
                "b7_threads": last["b7_worker"].get("threads"),
                "b7_handles": last["b7_worker"].get("handles"),
                "restart_total": last["guardian"].get("restart_total"),
                "retired_alive": last.get("retired_alive"),
                "b7": last.get("b7"),
            }
        except Exception:
            return {}

    def shutdown(self) -> None:
        # stop b7 worker via stop.flag, then wait, then precise kill
        try:
            sf = os.path.join(self.b7dir, "stop.flag")
            open(sf, "w").close()
        except Exception:
            pass
        if self.b7_worker_proc is not None:
            try:
                self.b7_worker_proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                try:
                    psutil.Process(self.b7_worker_proc.pid).kill()
                except Exception:
                    pass
            self.b7_worker_proc = None
        # stop transient tracked pids precisely
        for label, pid in list(self.tracked_extra.items()):
            try:
                if pid_alive(pid):
                    psutil.Process(int(pid)).kill()
            except Exception:
                pass
            self.tracked_extra.pop(label, None)
        # stop guardian (shuts down its ward precisely)
        if self.guardian is not None:
            try:
                self.guardian.stopping = True
            except Exception:
                pass
            try:
                if self.guardian_thread is not None:
                    self.guardian_thread.join(timeout=10)
            except Exception:
                pass
        # ensure ward gone
        try:
            wp = getattr(self.guardian, "ward_pid", None)
            if wp and pid_alive(wp):
                self._aux.stop_pid(int(wp), tree=True)
        except Exception:
            pass
        try:
            os.remove(self.ward_unhealthy_file)
        except FileNotFoundError:
            pass

    def finalize(self, aborted: str = None) -> None:
        self.shared_after = {str(p): port_owner(p) for p in self.shared_ports}
        self.real_b7_after = self._dir_stat(self.real_b7_path)
        # global orphan scan over all pids we ever knew
        known = list(self.retired)
        try:
            if self.b7_worker_proc:
                known.append(self.b7_worker_proc.pid)
        except Exception:
            pass
        surviving = sorted({p for p in known if pid_alive(p)})
        proof = self._real_b7_proof()
        cleanup = {
            "ts": now_iso(),
            "aborted": aborted,
            "isolated_ward_port": self.ward_port,
            "ward_port_closed": not port_listening(self.ward_port),
            "tracked_retired_alive": surviving,
            "orphans": len(surviving),
            "b7_temp_dir": self.b7dir,
            "real_b7_path": self.real_b7_path,
            "real_b7_unchanged": self.real_b7_before == self.real_b7_after,
            "real_b7_proof": proof,
            "shared_ports_before": self.shared_before,
            "shared_ports_after": self.shared_after,
            "shared_ports_unchanged": self.shared_before == self.shared_after,
            "errors": self.errors[-20:],
        }
        try:
            with open(os.path.join(self.outdir, "cleanup.json"), "w",
                      encoding="utf-8") as fh:
                json.dump(cleanup, fh, ensure_ascii=False, indent=2)
        except Exception:
            pass
        summary = {
            "ts": now_iso(),
            "elapsed_s": round(time.time() - self.start_ts, 1),
            "segments": self.segments,
            "segment_seconds": self.segment_s,
            "approval_ref": self.args.approval_ref,
            "injections": self.injections,
            "cleanup": cleanup,
        }
        try:
            with open(os.path.join(self.outdir, "summary.json"), "w",
                      encoding="utf-8") as fh:
                json.dump(summary, fh, ensure_ascii=False, indent=2)
        except Exception:
            pass
        try:
            rs = os.path.join(self.work, "run_state.json")
            st = {}
            try:
                with open(rs, "r", encoding="utf-8") as fh:
                    st = json.load(fh)
            except Exception:
                pass
            st["done"] = True
            st["updated"] = now_iso()
            with open(rs, "w", encoding="utf-8") as fh:
                json.dump(st, fh)
        except Exception:
            pass


def main() -> int:
    ap = argparse.ArgumentParser(prog="soak")
    ap.add_argument("--outdir", default=_HERE)
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--segments", type=int, default=6)
    ap.add_argument("--segment-seconds", type=float, default=300.0)
    ap.add_argument("--sample-interval", type=float, default=5.0)
    ap.add_argument("--approval-ref", default="human-20261205-longrun-soak")
    args = ap.parse_args()

    os.makedirs(os.path.join(args.outdir, "work"), exist_ok=True)
    if args.port <= 0:
        args.port = pick_free_port(26300)
    if port_listening(args.port, 0.1):
        print(json.dumps({"ok": False, "error": "port_busy", "port": args.port}))
        return 2
    soak = Soak(args)
    print(json.dumps({"ok": True, "phase": "start", "port": args.port,
                      "segments": args.segments,
                      "segment_seconds": args.segment_seconds,
                      "approval_ref": args.approval_ref}, ensure_ascii=False))
    sys.stdout.flush()
    rc = soak.run()
    print(json.dumps({"ok": rc == 0, "phase": "end", "rc": rc,
                      "elapsed_s": round(time.time() - soak.start_ts, 1)},
                     ensure_ascii=False))
    return rc


if __name__ == "__main__":
    sys.exit(main())
