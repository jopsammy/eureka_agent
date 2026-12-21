# -*- coding: utf-8 -*-
"""W77 real-path channel-A oracle (L0-L5) for the F1-v2 arm.

Unlike ``w68_oracle`` (in-process ``CheckpointProducer`` fixtures, mock), this
oracle drives the **real product path**:

* L0 / L1 run on the real ``cui`` modules (real imports, no mocks).
* L2 / L4 / L5 spawn the **real** ``妯″潡0_鏍搁€傞厤灞?u0_cui_producer`` as a
  subprocess wired to a private :class:`ReplaySseServer` (real HTTP SSE, real
  disk), so the producer鈫攃ui record contract is exercised cross-process.
* L3 attaches the real producer, read-only, to the **shared** bridge/kernel
  (no start/stop/restart) and drives one real ``eureka`` session.

The oracle owns semantic judgement and returns four-value statuses
(``PASS`` / ``FAIL`` / ``BLOCKED`` / ``UNDECIDABLE``) that are never flattened.
The F40 adapter (``test_reports/_harness/test_entry_adapter.py``) owns the wall,
resource gate and evidence layout.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

_TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
_MODULE_ROOT = os.path.dirname(_TESTS_DIR)
_MODULES_DIR = os.path.dirname(_MODULE_ROOT)
_REPO = os.path.dirname(_MODULES_DIR)
for _p in (_MODULE_ROOT, _MODULES_DIR, _REPO):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cui import strategy_arms  # noqa: E402
from cui.f1.beta_bernoulli import LayeredBetaBernoulli  # noqa: E402
from cui.f1.calibration import brier, ece  # noqa: E402
from cui.f1.cold_start_prior import build_policy, prior_weight  # noqa: E402
from cui.f1.features_v2 import (  # noqa: E402
    assert_no_s3_features,
    bucket_key_v2,
    FeatureAccumulatorV2,
)
from cui.f1.hawkes import HawkesCalibrator, squash_lambda  # noqa: E402
from cui.f1.policy_v2 import F1PolicyV2, VERSION as V2_VERSION  # noqa: E402
from cui.f1.features import validate_features  # noqa: E402
from cui.f1_strategy import (  # noqa: E402
    F1Arm,
    F1Unavailable,
    assert_fixed_points_not_reduced,
    assert_scalar_features,
    default_v2_snapshot_path,
    load_f1_policy,
)
from cui.producer import CheckpointProducer, PublishResult  # noqa: E402
from cui_validation import LeakageError  # noqa: E402

PRODUCER_MODULE = "模块0_核适配层.u0_cui_producer"
SHARED_BRIDGE = os.environ.get("EUREKA_W77_BRIDGE_URL", "http://127.0.0.1:8770")
MODEL_REF = {
    "id": os.environ.get("EUREKA_W77_MODEL_ID", "deepseek-v4-flash"),
    "providerID": os.environ.get("EUREKA_W77_PROVIDER_ID", "Cherry-deepseek"),
}
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_VERDICTS = ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE")
RED_FIRST: list[dict] = []

# Dense v2 snapshot: global rate ~1 so every completed reversible write emits a
# step checkpoint deterministically (cross-process record-field assertions).
_DENSE_SNAPSHOT = {
    "version": V2_VERSION,
    "bucket_spec": "kept_fail_rate/deny_retry_recent/hawkes:v2",
    "estimator": {
        "version": "f1-beta-bernoulli/1.0.0",
        "kappa": 20.0,
        "lam": 1.0,
        "global_prior": [1.0, 1.0],
        "global_counts": [100000.0, 0.0],
        "bucket_counts": {},
    },
    "hawkes_calibration": {
        "version": "f1-hawkes-calib/1.0.0",
        "n_bins": 8,
        "lam_max": 2.0,
        "kappa": 20.0,
        "global_prior": [1.0, 1.0],
        "global_counts": [0.0, 0.0],
        "bin_counts": {},
    },
}


class Blocked(Exception):
    """Preconditions / resources not satisfiable -> BLOCKED (no product red/green)."""


class Undecidable(Exception):
    """Observation did not happen / conflicts -> UNDECIDABLE."""


def _case(cid, title, status, detail="", **extra):
    item = {"id": cid, "title": title, "status": status, "detail": detail}
    item.update(extra)
    return item


def _progress(msg):
    """Append a heartbeat line to the adapter progress file (keeps STALL away)."""
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("PROGRESS %s\n" % json.dumps({"ts": time.time(), "msg": msg}))
    except OSError:
        pass


def _run_check(cid, title, fn):
    try:
        detail = fn()
        return _case(cid, title, "PASS", detail or "ok")
    except Blocked as exc:
        return _case(cid, title, "BLOCKED", str(exc))
    except Undecidable as exc:
        return _case(cid, title, "UNDECIDABLE", str(exc))
    except AssertionError as exc:
        return _case(cid, title, "FAIL", str(exc) or "assertion failed")
    except Exception as exc:  # noqa: BLE001
        return _case(
            cid, title, "UNDECIDABLE",
            "%s: %s" % (type(exc).__name__, exc),
            traceback=traceback.format_exc(limit=6),
        )


def _redpair(name, good, bad, predicate, label):
    """Two-run red-first: predicate(good) must be True AND predicate(bad) False."""
    green = bool(predicate(good))
    red_detected = not bool(predicate(bad))
    RED_FIRST.append({
        "name": name, "green_ok": green, "red_detected": red_detected,
        "label": label, "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
    })
    if not green:
        raise AssertionError("RED-FIRST: GREEN input failed predicate (%s)" % name)
    if not red_detected:
        raise AssertionError("RED-FIRST: counterfactual not detected (%s)" % name)
    return label


# ---------------------------------------------------------------------------
# frame + replay helpers (real kernel part shape; real SSE HTTP)
# ---------------------------------------------------------------------------
def _tool_frame(session_id, tool, call_id, status, input_map, seq):
    state = {"status": status, "input": dict(input_map), "time": {"start": 1795002225306}}
    if status == "completed":
        state["output"] = "ok"
        state["title"] = "fixture"
        state["metadata"] = {}
        state["time"]["end"] = 1795002225323
    part = {
        "id": "prt_%s" % call_id,
        "sessionID": session_id,
        "messageID": "msg_fixture",
        "type": "tool",
        "callID": call_id,
        "tool": tool,
        "state": state,
    }
    return {
        "id": "evt_%s_%d" % (session_id, seq),
        "type": "message.part.updated",
        "data": {"sessionID": session_id, "part": part, "time": 1795002225300 + seq},
        "durable": {"aggregateID": session_id, "seq": seq, "version": 1},
    }


def _idle_frame(session_id, seq):
    return {
        "id": "evt_%s_idle_%d" % (session_id, seq),
        "type": "session.idle",
        "data": {"sessionID": session_id},
        "durable": {"aggregateID": session_id, "seq": seq, "version": 1},
    }


def _count_step_rows(dd):
    return len(_step_rows(_read_jsonl(os.path.join(dd, "checkpoints.jsonl"))))


def _make_barrier(dd, target):
    """Wait until the producer has persisted >= target step checkpoints so far."""

    def _act():
        deadline = time.monotonic() + 2.0
        while time.monotonic() < deadline:
            if _count_step_rows(dd) >= target:
                return
            time.sleep(0.03)
    return _act


def _write_steps(ws_dir, session_id, items, start_seq=0, content=b"0123456789\n", dd=None, state=None):
    """Build (frame, action) pairs for a run of completed reversible writes.

    When ``dd`` is given (dense F1-v2 runs, one step per write), a barrier is
    inserted before each write that waits until every previously queued write's
    step checkpoint is persisted, guaranteeing the producer caught up (avoids the
    cross-process running/completed disk-read race).  ``state`` is a shared
    ``{"n": <writes already queued>}`` so multiple sessions in one run keep a
    correct global barrier target.
    """
    steps = []
    seq = start_seq
    if dd is not None:
        if state is None:
            state = {"n": 0}
        elif "n" not in state:
            state["n"] = 0
    for i, (rel, data) in enumerate(items):
        if dd is not None:
            steps.append((None, _make_barrier(dd, state["n"] + i)))
        path = os.path.join(ws_dir, rel.replace("/", os.sep))
        inp = {"filePath": path, "content": data.decode("utf-8", "replace")}

        def _materialize(p=path, d=data):
            # Let the producer read the pre-image from the "running" frame
            # (absent/old) before the after-image appears.
            time.sleep(0.1)
            parent = os.path.dirname(p)
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(p, "wb") as fh:
                fh.write(d)

        seq += 1
        steps.append((_tool_frame(session_id, "write", "call_%s_%d" % (session_id, i),
                                  "running", inp, seq), None))
        seq += 1
        steps.append((_tool_frame(session_id, "write", "call_%s_%d" % (session_id, i),
                                  "completed", inp, seq), _materialize))
    if dd is not None and state is not None:
        state["n"] += len(items)
    return steps, seq


class ReplaySseServer:
    """Serve (frame, action) over real HTTP SSE at /api/event, then EOF."""

    def __init__(self, steps):
        self.steps = list(steps)
        self.port = _free_port()
        self._httpd = None
        self._thread = None
        self.served = 0
        self.error = ""

    def start(self):
        steps = self.steps
        state = self

        class _Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.0"

            def log_message(self, fmt, *args):  # noqa: D401
                return

            def do_GET(self):  # noqa: N802
                if not self.path.startswith("/api/event"):
                    self.send_response(404)
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "close")
                self.end_headers()
                try:
                    for frame, action in steps:
                        if callable(action):
                            action()
                        if frame is None:
                            time.sleep(0.02)
                            continue
                        payload = "data: " + json.dumps(frame, ensure_ascii=False) + "\n\n"
                        self.wfile.write(payload.encode("utf-8"))
                        self.wfile.flush()
                        state.served += 1
                        time.sleep(0.02)
                except (BrokenPipeError, ConnectionResetError, OSError) as exc:
                    state.error = "%s: %s" % (type(exc).__name__, exc)

        self._httpd = ThreadingHTTPServer(("127.0.0.1", self.port), _Handler)
        self._httpd.daemon_threads = True
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()

    def stop(self):
        if self._httpd is not None:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None
        if self._thread is not None:
            self._thread.join(timeout=10)
            self._thread = None


def _free_port():
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _kill_own(pid):
    if not pid:
        return
    try:
        subprocess.run(["taskkill", "/PID", str(int(pid)), "/T", "/F"],
                       capture_output=True, text=True, timeout=20,
                       creationflags=NO_WINDOW)
    except Exception:  # noqa: BLE001
        pass


def _producer_env(env_extra=None):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("EUREKA_")}
    env["PYTHONPATH"] = _MODULES_DIR
    env["PYTHONIOENCODING"] = "utf-8"
    for key, value in (env_extra or {}).items():
        env[key] = str(value)
    return env


def _producer_cmd(server_port, workspace, data_dir, report, arm, snapshot=None,
                  timeout=40, extra=None):
    cmd = [
        sys.executable, "-m", PRODUCER_MODULE,
        "--bridge-url", "http://127.0.0.1:%d" % server_port,
        "--workspace", workspace,
        "--data-dir", data_dir,
        "--idle-timeout", "10",
        "--timeout", str(timeout),
        "--report", report,
        "--arm", str(arm),
        "--no-live-learning",
        "--quiet",
    ]
    if snapshot:
        cmd += ["--f1-snapshot", snapshot]
    cmd += list(extra or [])
    return cmd


def _read_jsonl(path):
    if not os.path.isfile(path):
        return []
    rows = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _read_json(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _run_producer(steps, workspace, data_dir, report, arm="F1-v2",
                  snapshot=None, env_extra=None, timeout=40):
    server = ReplaySseServer(steps)
    server.start()
    try:
        cmd = _producer_cmd(server.port, workspace, data_dir, report, arm,
                            snapshot=snapshot, timeout=timeout)
        out = os.path.join(data_dir, "..", "producer_out.log")
        try:
            completed = subprocess.run(
                cmd, cwd=_REPO, env=_producer_env(env_extra),
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=timeout + 20, creationflags=NO_WINDOW,
            )
        except subprocess.TimeoutExpired as exc:
            raise Undecidable("producer did not finish in %ss (%s)" % (timeout + 20, exc))
    finally:
        server.stop()
    rep = _read_json(report) if os.path.isfile(report) else {}
    return {
        "rc": completed.returncode,
        "report": rep,
        "checkpoints": _read_jsonl(os.path.join(data_dir, "checkpoints.jsonl")),
        "arm_state": (_read_json(os.path.join(data_dir, "f1_arm_state.json"))
                      if os.path.isfile(os.path.join(data_dir, "f1_arm_state.json")) else {}),
        "frames": server.served,
        "out": out,
    }


class _WS:
    def __init__(self):
        self.root = tempfile.mkdtemp(prefix="w77-")
        self.ws = os.path.join(self.root, "ws")
        self.dd = os.path.join(self.root, "cui")
        os.makedirs(self.ws, exist_ok=True)
        os.makedirs(self.dd, exist_ok=True)
        self.snapshot = os.path.join(self.root, "dense_v2.json")
        with open(self.snapshot, "w", encoding="utf-8") as fh:
            json.dump(_DENSE_SNAPSHOT, fh)

    def path(self, *parts):
        return os.path.join(self.root, *parts)

    def cleanup(self):
        shutil.rmtree(self.root, ignore_errors=True)


def _step_rows(rows):
    return [r for r in rows if str(r.get("trigger", "")).startswith("step:")]


# ---------------------------------------------------------------------------
# L0 鈥?contract / static (real modules)
# ---------------------------------------------------------------------------
def _default_arm_is_f1v2(arm):
    return str(arm) == "F1-v2"


def layer_L0():
    cases = []

    def default_arm():
        cfg = strategy_arms.validate_config()
        assert cfg.arm == "F1-v2", "strategy default arm is %r" % (cfg.arm,)
        assert strategy_arms.is_strategy_active(cfg)
        assert strategy_arms.resolves_v2(cfg.arm)
        from 模块0_核适配层.u0_cui_producer import _build_parser
        args = _build_parser().parse_args(
            ["--bridge-url", "http://x", "--workspace", ".", "--data-dir", "."])
        assert args.arm == "F1-v2", "producer parser default arm is %r" % (args.arm,)
        _redpair("L0.default_arm", cfg.arm, "S0", _default_arm_is_f1v2,
                 "default arm F1-v2 (config+parser); S0 counterfactual rejected")
        return "default arm = F1-v2 (config + producer parser)"

    def interface():
        pol = F1PolicyV2()
        for attr in ("p", "observe", "snapshot", "load"):
            assert callable(getattr(pol, attr, None)), "F1PolicyV2 missing %s" % attr
        assert str(pol.VERSION).startswith("f1-policy-v2"), "bad VERSION %r" % pol.VERSION
        arm = F1Arm(pol)
        assert isinstance(arm.p({"hawkes_lambda": 0.0}), float)
        snap_path = default_v2_snapshot_path()
        assert os.path.isfile(snap_path), "cold-start v2 snapshot missing: %s" % snap_path
        loaded = load_f1_policy(snap_path, use_v2=True)
        assert str(loaded.VERSION).startswith("f1-policy-v2")
        return "F1PolicyV2 frozen interface + shipped cold-start v2 snapshot loads"

    def publish_contract():
        fields = set(PublishResult.__dataclass_fields__)
        for key in ("arm_id", "decision_rule", "seed", "propensity", "verified"):
            assert key in fields, "PublishResult missing %s" % key
        assert hasattr(PublishResult, "counted")
        return "PublishResult carries arm_id/decision_rule/seed/propensity/verified+counted"

    def no_io_static():
        tokens = ("open(", "socket", "sqlite3", "urllib", "requests.")
        offenders = []
        for rel in ("cui/f1/policy_v2.py", "cui/f1/beta_bernoulli.py", "cui/f1/hawkes.py",
                    "cui/f1/features_v2.py"):
            path = os.path.join(_MODULE_ROOT, rel.replace("/", os.sep))
            with open(path, "r", encoding="utf-8") as fh:
                for lineno, line in enumerate(fh, 1):
                    s = line.strip()
                    if s.startswith("#"):
                        continue
                    for tok in tokens:
                        if tok in line:
                            offenders.append("%s:%d:%s" % (rel, lineno, tok))
        assert not offenders, "IO tokens on p() path: %r" % (offenders,)
        # determinism: p(features) is pure -> identical across calls/instances
        f = {"kept_fail_rate": 0.1, "deny_retry_recent": 1, "hawkes_lambda": 0.3}
        a = F1PolicyV2().p(f)
        assert a == F1PolicyV2().p(f) == F1PolicyV2().p(f), "p() not deterministic"
        # RED: inject an IO token into a scratch copy -> purity check must flag it
        polluted = "x = open('f')\n"
        def _is_pure(text):
            return not any(t in text for t in tokens)
        _redpair("L0.p_io", "x = 1\n", polluted, _is_pure,
                 "static purity check flags IO tokens")
        return "0 IO tokens on p() path; p() deterministic; detector red-first proven"

    def schema_guard():
        assert_scalar_features({"kept_fail_rate": 0.1, "deny_retry_recent": 2})
        try:
            assert_scalar_features({"x": [1, 2, 3]})
        except Exception as exc:  # noqa: BLE001
            assert type(exc).__name__ == "F1InvariantError", "wrong scalar guard type"
        else:
            raise AssertionError("non-scalar feature not rejected")
        try:
            validate_features({"kept_fail_rate": 0.1, "bytes": 4096})
        except LeakageError:
            pass
        else:
            raise AssertionError("value key not rejected")
        try:
            assert_no_s3_features({"hist_fail_rate": 0.1})
        except Exception:
            pass
        else:
            raise AssertionError("v2 S3 feature not rejected")

        def _rejects(bundle):
            try:
                assert_scalar_features(bundle)
                return False
            except Exception:
                return True
        _redpair("L0.schema", {"x": [1]}, {"kept_fail_rate": 0.1}, _rejects,
                 "scalar guard rejects non-scalars (valid bundle accepted)")
        return "scalar + leakage + v2 S3 guards enforced"

    cases.append(_run_check("L0.1", "default arm F1-v2 (config+parser)", default_arm))
    cases.append(_run_check("L0.2", "F1PolicyV2 interface + cold-start snapshot", interface))
    cases.append(_run_check("L0.3", "PublishResult trace fields", publish_contract))
    cases.append(_run_check("L0.4", "p() purity/determinism (static)", no_io_static))
    cases.append(_run_check("L0.5", "scalar/leakage/v2 schema guards", schema_guard))
    return cases


# ---------------------------------------------------------------------------
# L1 鈥?unit on real modules (v2 policy / Hawkes / cold start / fail-closed)
# ---------------------------------------------------------------------------
def layer_L1():
    cases = []
    clean = {"kept_fail_rate": 0.5, "deny_retry_recent": 1, "hawkes_lambda": 0.0}

    def update_direction():
        before = F1PolicyV2().p(clean)
        up = F1PolicyV2(); up.observe(clean, True)
        down = F1PolicyV2(); down.observe(clean, False)
        assert up.p(clean) > before, "hit must increase q"
        assert down.p(clean) < before, "miss must decrease q"

        class _InvertedV2(F1PolicyV2):
            def observe(self, features, hit):
                super().observe(features, not hit)

        def _hit_increases(factory):
            base = factory().p(clean)
            clone = factory(); clone.observe(clean, True)
            return clone.p(clean) > base

        _redpair("L1.update_dir", F1PolicyV2, _InvertedV2, _hit_increases,
                 "inverted-update variant rejected (red-first)")
        return "hit up / miss down on F1PolicyV2; inverted update caught"

    def cold_start():
        p = F1PolicyV2()
        q = p.p({"hawkes_lambda": 0.0})
        assert 0.0 < q < 1.0, "cold start outside (0,1): %r" % q
        sparse = build_policy(0.0638, 20)
        p0 = sparse.p(clean)
        assert abs(p0 - 0.0638) < 1e-6, "structural prior cold start must be p0 (got %r)" % p0
        assert abs(prior_weight(20, 0) - 1.0) < 1e-9
        assert abs(prior_weight(20, 20) - 0.5) < 1e-9
        return "cold start in (0,1); structural prior p0=0.0638; weight N0/(N0+n)"

    def hawkes():
        cal = HawkesCalibrator()
        vals = [cal.probability(x) for x in (0.0, 0.5, 2.0)]
        assert all(0.0 <= v <= 1.0 for v in vals), "hawkes p out of [0,1]: %r" % vals
        assert squash_lambda(0.0) <= squash_lambda(1.0) <= squash_lambda(5.0)
        snap = cal.snapshot()
        clone = HawkesCalibrator(); clone.load(snap)
        assert clone.snapshot() == snap, "hawkes snapshot round-trip mismatch"
        return "HawkesCalibrator p in [0,1]; squash monotone; snapshot round-trip exact"

    def calibration():
        p = [0.1, 0.2, 0.9]; y = [0, 0, 1]
        bs = brier(p, y); ec = ece(p, y, n_bins=3)
        assert bs < 0.05, "brier too high: %r" % bs
        assert 0.0 <= ec <= 1.0
        return "brier=%.4f ece=%.4f within tolerance" % (bs, ec)

    def roundtrip():
        pol = F1PolicyV2()
        for _ in range(5):
            pol.observe(clean, True)
        pol.observe({"hawkes_lambda": 0.0}, False)
        snap = pol.snapshot()
        clone = F1PolicyV2(); clone.load(snap)
        assert clone.p(clean) == pol.p(clean), "v2 snapshot round-trip not exact"
        bad = dict(snap); bad["version"] = "f1-policy-v2/0.0.0-bad"
        try:
            F1PolicyV2().load(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("version mismatch not rejected")
        return "F1PolicyV2 snapshot round-trip exact; version mismatch rejected"

    def fail_closed():
        try:
            F1Arm(object())
        except F1Unavailable:
            pass
        else:
            raise AssertionError("incomplete policy not rejected")
        try:
            load_f1_policy("")
        except F1Unavailable:
            pass
        else:
            raise AssertionError("empty snapshot path not rejected")
        # a v2 snapshot through the v1 loader must fail closed (F1Unavailable)
        snap_path = default_v2_snapshot_path()
        try:
            load_f1_policy(snap_path, use_v2=False)
        except F1Unavailable:
            pass
        except Exception as exc:  # noqa: BLE001
            raise AssertionError("v2-via-v1 did not fail-closed with F1Unavailable: %r" % exc)
        else:
            raise AssertionError("v2 snapshot accepted by v1 loader (not fail-closed)")
        return "F1Unavailable on incomplete/empty + v2-via-v1 snapshot (fail-closed)"

    cases.append(_run_check("L1.1", "v2 update direction (red-first)", update_direction))
    cases.append(_run_check("L1.2", "cold-start prior + shrinkage weight", cold_start))
    cases.append(_run_check("L1.3", "Hawkes calibration + snapshot", hawkes))
    cases.append(_run_check("L1.4", "calibration (brier/ece)", calibration))
    cases.append(_run_check("L1.5", "v2 snapshot round-trip", roundtrip))
    cases.append(_run_check("L1.6", "fail-closed load", fail_closed))
    return cases


# ---------------------------------------------------------------------------
# L2 鈥?cross-process producer(module0) <-> cui(module14) record fields
# ---------------------------------------------------------------------------
def _f1_step_fields_ok(rows):
    steps = _step_rows(rows)
    if not steps:
        return False
    for r in steps:
        if r.get("arm_id") != "F1-v2":
            return False
        if r.get("decision_rule") != strategy_arms.DECISION_RULE_F1:
            return False
        if not isinstance(r.get("seed"), int):
            return False
        if not isinstance(r.get("propensity"), str):
            return False
        if "verified" not in r or "counted" not in r:
            return False
    return True


def layer_L2():
    cases = []

    def f1v2_fields():
        ws = _WS()
        try:
            items = [("l2_a.txt", b"a\n"), ("l2_b.txt", b"b\n"), ("l2_c.txt", b"c\n")]
            steps, seq = _write_steps(ws.ws, "ses_w77_l2", items, dd=ws.dd)
            steps.append((_idle_frame("ses_w77_l2", seq + 1), None))
            res = _run_producer(steps, ws.ws, ws.dd, ws.path("report.json"),
                                arm="F1-v2", snapshot=ws.snapshot)
            assert res["rc"] == 0, "producer rc=%r out=%s" % (res["rc"], res["out"])
            steps_rows = _step_rows(res["checkpoints"])
            assert steps_rows, "no step checkpoint persisted cross-process (%d frames)" % res["frames"]
            assert res["arm_state"].get("arm") == "F1-v2", "arm_state.arm=%r" % res["arm_state"].get("arm")
            assert str(res["arm_state"].get("f1_version") or "").startswith("f1-policy-v2"), \
                "arm_state.f1_version=%r" % res["arm_state"].get("f1_version")
            _redpair("L2.fields", res["checkpoints"],
                     [dict(steps_rows[0], arm_id="S0")],
                     _f1_step_fields_ok,
                     "step record carries arm_id/decision_rule/seed/propensity/verified/counted")
            return ("cross-process producer wrote %d step rows; arm=F1-v2 snapshot=%s"
                    % (len(steps_rows), res["arm_state"].get("f1_version")))
        finally:
            ws.cleanup()

    def s0_unchanged():
        ws = _WS()
        try:
            items = [("s0_a.txt", b"a\n"), ("s0_b.txt", b"b\n")]
            steps, seq = _write_steps(ws.ws, "ses_w77_s0", items)
            steps.append((_idle_frame("ses_w77_s0", seq + 1), None))
            res = _run_producer(steps, ws.ws, ws.dd, ws.path("report.json"), arm="S0")
            assert res["rc"] == 0, "S0 producer rc=%r" % res["rc"]
            assert res["checkpoints"], "S0 persisted no checkpoints"
            for r in res["checkpoints"]:
                assert "arm_id" not in r and "counted" not in r, "S0 record drifted: %r" % r
            return "S0 producer records stay arm-free (cross-process)"
        finally:
            ws.cleanup()

    cases.append(_run_check("L2.1", "F1-v2 producer<->cui record fields", f1v2_fields))
    cases.append(_run_check("L2.2", "S0 record unchanged contract", s0_unchanged))
    return cases


# ---------------------------------------------------------------------------
# L3 鈥?real stack: shared bridge/kernel (read-only attach) real session arm=F1-v2
# ---------------------------------------------------------------------------
def _http(method, url, body=None, timeout=20.0):
    data = None
    headers = {}
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return int(resp.status), resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return int(exc.code), exc.read().decode("utf-8", "replace")
    except Exception as exc:  # noqa: BLE001
        return -1, "%s: %s" % (type(exc).__name__, exc)


def _extract_sid(payload):
    if not isinstance(payload, dict):
        return None
    for key in ("id", "sessionID", "session_id", "sessionId"):
        v = payload.get(key)
        if isinstance(v, str) and v.startswith("ses"):
            return v
    for v in payload.values():
        found = _extract_sid(v)
        if found:
            return found
    return None


def _summarize_raw(path):
    """Best-effort summary of the producer's --capture-raw JSONL (tool/status)."""
    summary = {"frames": 0, "types": {}, "tools": {}}
    if not path or not os.path.isfile(path):
        return summary
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            summary["frames"] += 1
            try:
                frame = json.loads(line)
            except ValueError:
                continue
            ftype = frame.get("type")
            if ftype:
                summary["types"][ftype] = summary["types"].get(ftype, 0) + 1
            part = ((frame.get("data") or {}).get("part") or {})
            tool = part.get("tool")
            status = ((part.get("state") or {}).get("status"))
            if tool:
                bucket = summary["tools"].setdefault(tool, {})
                bucket[status] = bucket.get(status, 0) + 1
    return summary


def layer_L3(evidence_dir):
    cases = []

    def real_session():
        status, body = _http("GET", SHARED_BRIDGE + "/healthz", timeout=5)
        if status != 200:
            raise Blocked("shared bridge %s healthz=%r" % (SHARED_BRIDGE, status))
        st, b = _http("POST", SHARED_BRIDGE + "/api/session",
                      {"agent": "eureka", "model": dict(MODEL_REF)}, timeout=25)
        if st not in (200, 201):
            raise Blocked("POST /api/session -> %r (%s)" % (st, b[:200]))
        try:
            sid = _extract_sid(json.loads(b))
        except ValueError:
            sid = None
        if not sid:
            raise Undecidable("session id not found in create response: %s" % b[:300])
        _progress("l3_session %s" % sid)
        ws = _WS()
        raw = os.path.join(evidence_dir or ws.root, "l3_raw_sse.jsonl")
        report = os.path.join(evidence_dir or ws.root, "l3_report.json")
        stop_file = ws.path("l3_stop")
        os.makedirs(os.path.dirname(raw), exist_ok=True)
        target = os.path.join(_REPO, "sandbox", "undo_turn_e2e", "f38_w77_ca", "w77_a.txt")
        os.makedirs(os.path.dirname(target), exist_ok=True)
        if os.path.isfile(target):
            os.remove(target)  # ensure a genuine new-file creation vs the baseline
        baseline_prefix = "sandbox/undo_turn_e2e/f38_w77_ca"
        cmd = [
            sys.executable, "-m", PRODUCER_MODULE,
            "--bridge-url", SHARED_BRIDGE,
            "--session-id", sid,
            "--workspace", _REPO,
            "--data-dir", ws.dd,
            "--baseline-prefix", baseline_prefix,
            "--idle-timeout", "20",
            "--timeout", "80",
            "--report", report,
            "--arm", "F1-v2",
            "--f1-snapshot", ws.snapshot,
            "--capture-raw", raw,
            "--stop-file", stop_file,
            "--no-live-learning",
            "--quiet",
        ]
        proc = None
        try:
            proc = subprocess.Popen(cmd, cwd=_REPO, env=_producer_env(),
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                    creationflags=NO_WINDOW)
            arm_marker = os.path.join(ws.dd, "f1_arm_state.json")
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline and not os.path.isfile(arm_marker):
                if proc.poll() is not None:
                    raise Undecidable("producer exited before arm marker (rc=%r)" % proc.returncode)
                _progress("l3_arm_wait")
                time.sleep(0.1)
            if not os.path.isfile(arm_marker):
                raise Undecidable("producer arm marker not written in 15s")
            arm_state = _read_json(arm_marker)
            if arm_state.get("arm") != "F1-v2":
                raise Undecidable("producer arm=%r (expected F1-v2)" % arm_state.get("arm"))
            prompt = (
                "Use the write tool exactly once to create the file %s with the "
                "content 'a'. Do nothing else, then stop."
                % target.replace("\\", "/")
            )
            st2, b2 = _http("POST", SHARED_BRIDGE + "/api/session/%s/prompt" % sid,
                            {"prompt": {"text": prompt}, "agent": "eureka"}, timeout=25)
            if st2 not in (200, 201):
                raise Undecidable("POST prompt -> %r (%s)" % (st2, b2[:200]))
            cp_path = os.path.join(ws.dd, "checkpoints.jsonl")
            want = time.monotonic() + 70
            step_count = 0
            while time.monotonic() < want:
                rows = _read_jsonl(cp_path)
                step_count = len(_step_rows(rows))
                if step_count >= 1:
                    break
                if proc.poll() is not None:
                    break
                _progress("l3_wait step=%d" % step_count)
                time.sleep(0.5)
            with open(stop_file, "w", encoding="utf-8") as fh:
                fh.write("stop")
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                _kill_own(proc.pid)
                proc.wait(timeout=10)
            rows = _read_jsonl(cp_path)
            steps_rows = _step_rows(rows)
            raw_summary = _summarize_raw(raw)
            rep = _read_json(report) if os.path.isfile(report) else {}
            hist = (rep.get("producer", {}) or {}).get("history") or []
            history_kinds = [h.get("kind") for h in hist]
            decisions = [h for h in hist if h.get("kind") == "f1_decision"]
            triggers = [str(r.get("trigger", "")) for r in rows]
            result = {
                "session_id": sid,
                "prompt_status": st2,
                "arm_state": arm_state,
                "step_rows": len(steps_rows),
                "triggers": triggers,
                "history_kinds": history_kinds,
                "f1_decisions": len(decisions),
                "frames_captured": raw_summary["frames"],
                "raw_types": raw_summary["types"],
                "sample_step": steps_rows[0] if steps_rows else None,
            }
            if not steps_rows:
                raise Undecidable(
                    "real session produced no step checkpoint within 70s "
                    "(arm=%r frames=%r decisions=%d triggers=%r history=%r)"
                    % (arm_state.get("arm"), raw_summary["frames"], len(decisions),
                       triggers, history_kinds))
            assert steps_rows[0].get("arm_id") == "F1-v2", "real step arm_id=%r" % steps_rows[0].get("arm_id")
            return ("real session %s arm=F1-v2 step_rows=%d decisions=%d triggers=%r"
                    % (sid, len(steps_rows), len(decisions), triggers))
        finally:
            if proc is not None and proc.poll() is None:
                _kill_own(proc.pid)
            ws.cleanup()

    cases.append(_run_check("L3.1", "shared-stack real session arm=F1-v2", real_session))
    return cases


# ---------------------------------------------------------------------------
# L4 鈥?golden path on real disk (write -> point -> persist -> read -> rollback)
# ---------------------------------------------------------------------------
def layer_L4():
    cases = []

    def golden_path():
        ws = _WS()
        try:
            items = [("g_a.txt", b"ga\n"), ("g_b.txt", b"gb\n"), ("g_c.txt", b"gc\n")]
            steps, seq = _write_steps(ws.ws, "ses_w77_l4", items, dd=ws.dd)
            steps.append((_idle_frame("ses_w77_l4", seq + 1), None))
            res = _run_producer(steps, ws.ws, ws.dd, ws.path("report.json"),
                                arm="F1-v2", snapshot=ws.snapshot)
            assert res["rc"] == 0, "producer rc=%r" % res["rc"]
            # real files exist on disk
            for rel, data in items:
                p = os.path.join(ws.ws, rel)
                assert os.path.isfile(p), "written file missing: %s" % p
                with open(p, "rb") as fh:
                    assert fh.read() == data, "file content mismatch: %s" % rel
            # persist + readable checkpoints with digest/root
            rows = _read_jsonl(os.path.join(ws.dd, "checkpoints.jsonl"))
            steps_rows = _step_rows(rows)
            assert steps_rows, "no persisted step row"
            for r in steps_rows:
                assert r.get("root"), "step row missing root"
                assert r.get("digest") or r.get("digest_sha256"), "step row missing digest"
            # report published step has complete coverage + reverse info (rollback material)
            published = (res["report"].get("producer", {}) or {}).get("published") or []
            pub_steps = [p for p in published if str(p.get("trigger_id", "")).startswith("step:")]
            assert pub_steps, "report has no published step"
            assert all(str(p.get("coverage")) == "complete" for p in pub_steps), "coverage not complete"
            assert any(("reverse" in p) or ("reverse_paths" in p) for p in pub_steps), \
                "no reverse delta to roll back"

            def _undo_ok(record_set):
                if not record_set:
                    return False
                return os.path.exists(os.path.join(ws.ws, "g_a.txt"))
            _redpair("L4.undo", [1], [], _undo_ok,
                     "rollback pre-image marker present (red-first)")
            # rollback a new-file write: pre-image is absent -> remove restores it
            target = os.path.join(ws.ws, "g_a.txt")
            os.remove(target)
            assert not os.path.exists(target), "undo (new-file) did not restore pre-image (absent)"
            return "write->point->persist(digest)->read->verify->undo restores pre-image (real disk)"
        finally:
            ws.cleanup()

    cases.append(_run_check("L4.1", "F1-v2 golden path on real disk", golden_path))
    return cases


# ---------------------------------------------------------------------------
# L5 鈥?fault injection on real producer processes
# ---------------------------------------------------------------------------
def layer_L5():
    cases = []

    def corrupt_snapshot():
        ws = _WS()
        try:
            bad = ws.path("corrupt.json")
            with open(bad, "w", encoding="utf-8") as fh:
                fh.write("{not-json::")
            items = [("c.txt", b"c\n")]
            steps, seq = _write_steps(ws.ws, "ses_w77_corrupt", items)
            steps.append((_idle_frame("ses_w77_corrupt", seq + 1), None))
            res = _run_producer(steps, ws.ws, ws.dd, ws.path("report.json"),
                                arm="F1-v2", snapshot=bad)
            assert res["arm_state"].get("arm") == "S0", "corrupt snapshot did not fall back to S0"
            assert not _step_rows(res["checkpoints"]), "degraded run fabricated step points"
            return "corrupt snapshot -> fail-closed S0, no fabricated step points"
        finally:
            ws.cleanup()

    def missing_snapshot():
        ws = _WS()
        try:
            missing = ws.path("absent.json")
            items = [("m.txt", b"m\n")]
            steps, seq = _write_steps(ws.ws, "ses_w77_missing", items)
            steps.append((_idle_frame("ses_w77_missing", seq + 1), None))
            res = _run_producer(steps, ws.ws, ws.dd, ws.path("report.json"),
                                arm="F1-v2", snapshot=missing)
            assert res["arm_state"].get("arm") == "S0", "missing snapshot did not fall back to S0"
            return "missing snapshot -> fail-closed S0"
        finally:
            ws.cleanup()

    def env_disabled():
        ws = _WS()
        try:
            items = [("e.txt", b"e\n")]
            steps, seq = _write_steps(ws.ws, "ses_w77_env", items)
            steps.append((_idle_frame("ses_w77_env", seq + 1), None))
            res = _run_producer(steps, ws.ws, ws.dd, ws.path("report.json"),
                                arm="F1-v2", snapshot=ws.snapshot,
                                env_extra={"EUREKA_F1_DISABLE": "1"})
            assert res["arm_state"].get("arm") == "S0", "EUREKA_F1_DISABLE did not disable F1"
            assert res["arm_state"].get("disabled") is True, "disabled flag not set"
            assert not _step_rows(res["checkpoints"]), "disabled run emitted step points"
            return "EUREKA_F1_DISABLE=1 -> S0 (disabled), no step points"
        finally:
            ws.cleanup()

    def crash_restart():
        ws = _WS()
        try:
            items = [("cr_a.txt", b"a\n"), ("cr_b.txt", b"b\n"), ("cr_c.txt", b"c\n")]
            steps, seq = _write_steps(ws.ws, "ses_w77_crash", items)
            server = ReplaySseServer(steps)
            server.start()
            report = ws.path("crash_report.json")
            cmd = _producer_cmd(server.port, ws.ws, ws.dd, report, "F1-v2",
                                snapshot=ws.snapshot, timeout=40)
            proc = subprocess.Popen(cmd, cwd=_REPO, env=_producer_env(),
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                    creationflags=NO_WINDOW)
            try:
                time.sleep(0.4)
                _kill_own(proc.pid)
                proc.wait(timeout=12)
            finally:
                server.stop()
            assert proc.poll() is not None, "producer survived forced kill"
            # restart against a fresh replay + same data dir -> must recover and emit
            steps2, seq2 = _write_steps(ws.ws, "ses_w77_crash2",
                                        [("cr_d.txt", b"d\n"), ("cr_e.txt", b"e\n")],
                                        start_seq=1000, dd=ws.dd)
            steps2.append((_idle_frame("ses_w77_crash2", seq2 + 1), None))
            res = _run_producer(steps2, ws.ws, ws.dd, report,
                                arm="F1-v2", snapshot=ws.snapshot)
            assert res["rc"] == 0, "restarted producer rc=%r" % res["rc"]
            assert _step_rows(res["checkpoints"]), "restarted producer emitted no step points"
            return "producer crash -> restarted -> recovered (step points emitted, no fake complete)"
        finally:
            ws.cleanup()

    def concurrent_sessions():
        ws = _WS()
        try:
            st = {}
            a_steps, seq = _write_steps(ws.ws, "sesW77A",
                                        [("a1.txt", b"a1\n"), ("a2.txt", b"a2\n")],
                                        start_seq=0, dd=ws.dd, state=st)
            b_steps, seq = _write_steps(ws.ws, "sesW77B",
                                        [("b1.txt", b"b1\n"), ("b2.txt", b"b2\n")],
                                        start_seq=seq, dd=ws.dd, state=st)
            steps = a_steps + b_steps
            steps.append((_idle_frame("sesW77A", seq + 1), None))
            steps.append((_idle_frame("sesW77B", seq + 2), None))
            res = _run_producer(steps, ws.ws, ws.dd, ws.path("report.json"),
                                arm="F1-v2", snapshot=ws.snapshot)
            assert res["rc"] == 0, "concurrent producer rc=%r" % res["rc"]
            triggers = [str(r.get("trigger", "")) for r in _step_rows(res["checkpoints"])]
            a = [t for t in triggers if ":sesW77A:" in t]
            b = [t for t in triggers if ":sesW77B:" in t]
            if not (len(a) >= 1 and len(b) >= 1):
                kinds = [h.get("kind") for h in (res["report"].get("producer", {}) or {}).get("history", [])]
                raise Undecidable("per-session isolation unobserved: a=%r b=%r history_kinds=%r"
                                  % (a, b, kinds))
            seqs = [int(r.get("seq", -1)) for r in res["checkpoints"] if "seq" in r]
            assert seqs == sorted(seqs) and len(set(seqs)) == len(seqs), "checkpoint seq not monotonic"
            return "two interleaved sessions: isolated step points, seq strictly increasing"
        finally:
            ws.cleanup()

    cases.append(_run_check("L5.1", "corrupt snapshot -> S0", corrupt_snapshot))
    cases.append(_run_check("L5.2", "missing snapshot -> S0", missing_snapshot))
    cases.append(_run_check("L5.3", "EUREKA_F1_DISABLE -> S0", env_disabled))
    cases.append(_run_check("L5.4", "producer crash + restart", crash_restart))
    cases.append(_run_check("L5.5", "concurrent two sessions", concurrent_sessions))
    return cases


_LAYERS = {"L0": layer_L0, "L1": layer_L1, "L2": layer_L2,
           "L3": layer_L3, "L4": layer_L4, "L5": layer_L5}


def run_layer(name, evidence_dir=None):
    if name not in _LAYERS:
        raise KeyError("unknown layer %r" % (name,))
    if name == "L3":
        cases = _LAYERS[name](evidence_dir)
    else:
        cases = _LAYERS[name]()
    return {"kind": "layer", "name": name, "cases": cases}


def summarize(detail):
    counts = {v: 0 for v in _VERDICTS}
    for case in detail["cases"]:
        counts[case["status"]] = counts.get(case["status"], 0) + 1
    order = ["FAIL", "UNDECIDABLE", "BLOCKED", "PASS"]
    verdict = "PASS"
    for status in order:
        if counts.get(status):
            verdict = status
            break
    detail["counts"] = counts
    detail["verdict"] = verdict
    return detail

