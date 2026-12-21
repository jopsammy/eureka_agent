# -*- coding: utf-8 -*-
"""Leaf D independent end-to-end probe.

Goal: prove that a user-self-configured LOCAL loopback provider, appended into the
prokaryon provider contract as `Cherry-localtest`, is parsed by the real prokaryon
kernel and produces a real inference over HTTP (defect B root-fix holds on the real
kernel path).

This probe is run by MDLT adapter (test_entry_adapter.py). It is self-contained:
code-level deadline + try/finally, only cleans its own PID trees, never touches the
shared online stack (23336 / 8770 / real llama pid) except READ-ONLY HTTP inference.

Outputs (into run dir = parent of case dir):
  result.json            consolidated verdict
  contract_main.json     temp contract WITH Cherry-localtest
  contract_red.json      temp contract WITHOUT Cherry-localtest (red control)
  truth_main.db / truth_red.db
  kernel_main.out/.err, kernel_red.out/.err
Also writes case_result.json for the adapter at $TEST_WALL_CASE_RESULT_FILE.
"""

import json
import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request
import urllib.error

CREATE_NO_WINDOW = 0x08000000
REPO = r"D:\eureka_agent"
MODULE_DIR = os.path.join(REPO, "modules", "模块i_EurekaProkaryon")
SERVER_PY = os.path.join(MODULE_DIR, "session", "server.py")
CONTRACT_SRC = os.path.join(MODULE_DIR, "contracts", "provider_contract.json")
SIDECAR = os.path.join(tempfile.gettempdir(), "eureka-local-model-dev-default.json")
PROVIDER_NAME = "Cherry-localtest"
PROMPT_TEXT = "1+1等于几"

START = time.monotonic()
WHOLE_DEADLINE = START + 100.0  # adapter case wall is 120s; leave headroom

PROGRESS = os.environ.get("TEST_WALL_PROGRESS_FILE")
CASE_RESULT = os.environ.get("TEST_WALL_CASE_RESULT_FILE")
CASE_DIR = os.path.dirname(CASE_RESULT) if CASE_RESULT else os.getcwd()
EV_ROOT = os.path.dirname(CASE_DIR) if CASE_RESULT else CASE_DIR


def remaining():
    return WHOLE_DEADLINE - time.monotonic()


def hb(msg):
    if PROGRESS:
        try:
            with open(PROGRESS, "a", encoding="utf-8") as f:
                f.write("%.3f\t%s\n" % (time.time(), msg))
        except Exception:
            pass


def free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def http_json(method, url, body=None, timeout=15.0):
    data = None
    headers = {"Content-Type": "application/json"}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8", "replace")
            try:
                return r.status, json.loads(raw) if raw else {}
            except Exception:
                return r.status, raw
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw) if raw else {}
        except Exception:
            return e.code, raw


def read_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


class Kernel:
    def __init__(self, tag, contract_path, truth_db):
        self.tag = tag
        self.contract_path = contract_path
        self.truth_db = truth_db
        self.port = free_port()
        self.proc = None
        self.out_path = os.path.join(EV_ROOT, "kernel_%s.out" % tag)
        self.err_path = os.path.join(EV_ROOT, "kernel_%s.err" % tag)

    def env(self):
        e = dict(os.environ)
        for k in ("EUREKA_INSTANCE_TAG", "EUREKA_LOCAL_PORT", "EUREKA_LOCAL_BASE_URL"):
            e.pop(k, None)
        e.update({
            "EUREKA_KERNEL_BACKEND": "prokaryon",
            "EUREKA_TRUTH_DB": self.truth_db,
            "EUREKA_PROVIDER_CONTRACT": self.contract_path,
            "EUREKA_MODEL_REF": "Cherry-deepseek/deepseek-v4-flash",
            "EUREKA_LOCAL_API_KEY": "dummy",
            "F701_MODEL_STREAM": "1",
            "EUREKA_KERNEL_DEFAULT_MODEL": "deepseek:deepseek-flash",
            "PYTHONPATH": os.path.join(REPO, "modules"),
            "PYTHONUTF8": "1",
            "NO_PROXY": "*",
            "EUREKA_ISOLATION": "full",
        })
        return e

    def start(self):
        self._out = open(self.out_path, "wb")
        self._err = open(self.err_path, "wb")
        cmd = [sys.executable, SERVER_PY, "--host", "127.0.0.1",
               "--port", str(self.port), "--db", self.truth_db]
        self.proc = subprocess.Popen(
            cmd, cwd=MODULE_DIR, env=self.env(),
            stdout=self._out, stderr=self._err,
            creationflags=CREATE_NO_WINDOW)
        return self.proc.pid

    def base(self):
        return "http://127.0.0.1:%d" % self.port

    def wait_ready(self, timeout_s):
        end = time.monotonic() + timeout_s
        last = None
        while time.monotonic() < end and remaining() > 5:
            hb("wait_ready:%s" % self.tag)
            if self.proc.poll() is not None:
                return False, "kernel_exited:%s" % self.proc.returncode
            try:
                st, body = http_json("GET", self.base() + "/healthz", timeout=3.0)
                last = "healthz_status=%s" % st
                if st == 200:
                    return True, last
            except Exception as exc:
                last = "connect:%s" % type(exc).__name__
            time.sleep(0.4)
        return False, last or "ready_timeout"

    def stop(self):
        try:
            if self._out:
                self._out.close()
        except Exception:
            pass
        try:
            if self._err:
                self._err.close()
        except Exception:
            pass


def run_turn(kernel, provider_name, model_id, label):
    """Create session + prompt + wait terminal. Returns dict of observations."""
    obs = {"label": label, "steps": []}
    st, body = http_json("POST", kernel.base() + "/session",
                         {"agent": "local-chat",
                          "model": {"provider": provider_name, "model_id": model_id}})
    obs["create_status"] = st
    obs["create_body"] = body
    sid = None
    if isinstance(body, dict):
        sid = body.get("session_id") or body.get("id")
    obs["session_id"] = sid
    obs["steps"].append("create:%s" % st)
    if st >= 400 or not sid:
        obs["prompt_status"] = None
        return obs

    st2, body2 = http_json("POST", kernel.base() + "/session/%s/prompt" % sid,
                           {"text": PROMPT_TEXT, "agent": "local-chat"})
    obs["prompt_status"] = st2
    obs["prompt_body"] = body2
    obs["steps"].append("prompt:%s" % st2)

    # wait terminal
    end = time.monotonic() + 45.0
    state = None
    while time.monotonic() < end and remaining() > 5:
        hb("poll_state:%s:%s" % (label, sid))
        try:
            sst, sbody = http_json("GET", kernel.base() + "/session/%s/state" % sid,
                                   timeout=5.0)
            if isinstance(sbody, dict):
                state = sbody.get("state")
                obs["state_last"] = sbody
                if state == "terminal":
                    break
        except Exception as exc:
            obs.setdefault("state_errors", []).append(type(exc).__name__)
        time.sleep(0.3)
    obs["final_state"] = state
    obs["steps"].append("terminal:%s" % state)
    return obs


def read_events(truth_db, sid):
    """Return parsed events for aggregate sid (tolerate missing file)."""
    if not os.path.exists(truth_db):
        return []
    rows = []
    try:
        con = sqlite3.connect(truth_db)
        try:
            for typ, data, seq in con.execute(
                    "SELECT type, data, seq FROM event WHERE aggregate_id=? ORDER BY seq",
                    (sid,)):
                try:
                    d = json.loads(data)
                except Exception:
                    d = {"_raw": data}
                rows.append({"type": typ, "seq": seq, "data": d})
        finally:
            con.close()
    except Exception as exc:
        return [{"_error": type(exc).__name__}]
    return rows


def analyze_events(events):
    assistants = []
    terminal = None
    contract_errs = []
    for e in events:
        typ = e.get("type")
        d = e.get("data") or {}
        if typ == "message.assistant":
            assistants.append({
                "text": d.get("text"),
                "http_status": d.get("http_status"),
                "model": d.get("model"),
                "stream": d.get("stream"),
            })
        elif typ == "session.terminal":
            terminal = {
                "reason": d.get("reason"),
                "error_code": d.get("error_code"),
                "error_details": d.get("error_details"),
            }
        # scan for provider_contract_* anywhere
        blob = json.dumps(d, ensure_ascii=False)
        for code in ("provider_contract_provider_missing",
                     "provider_contract_base_missing"):
            if code in blob:
                contract_errs.append(code)
    return assistants, terminal, sorted(set(contract_errs))


def main():
    result = {
        "leaf": "Leaf D independent verification",
        "goal": "user self-configured local loopback provider parsed by real prokaryon kernel + real inference",
        "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "run_dir": EV_ROOT,
        "case_dir": CASE_DIR,
        "arms": {},
        "verdict": "UNDECIDABLE",
        "notes": [],
    }
    kernels = []
    try:
        hb("start")

        # ---- P0 preflight: sidecar resource ----
        if not os.path.exists(SIDECAR):
            result["verdict"] = "BLOCKED"
            result["reason"] = "resource: local sidecar absent (file missing)"
            result["notes"].append("sidecar_path=%s" % SIDECAR)
            finalize(result, blocked=True)
            return
        try:
            sc = read_json(SIDECAR)
        except Exception as exc:
            result["verdict"] = "BLOCKED"
            result["reason"] = "resource: sidecar unreadable:%s" % type(exc).__name__
            finalize(result, blocked=True)
            return
        result["sidecar"] = sc
        if sc.get("running") is not True:
            result["verdict"] = "BLOCKED"
            result["reason"] = "resource: local sidecar running != true"
            finalize(result, blocked=True)
            return
        sc_port = sc.get("port")
        if not isinstance(sc_port, int) or sc_port <= 0:
            result["verdict"] = "BLOCKED"
            result["reason"] = "resource: sidecar port invalid"
            finalize(result, blocked=True)
            return
        # sidecar JSON has no `model` field -> derive the served model id from /v1/models.
        # NOTE: llama.cpp advertises the served model `id` as a full Windows path
        # (e.g. D:\...\qwen2.5-0.5b-instruct-q3_k_m.gguf). A model_ref containing ':'
        # is parsed by the kernel as a full-form `provider:model` prefix and rejected
        # (observed provider_contract_ref_invalid) -- that is a SEPARATE latent
        # limitation, not defect B. The user-facing bound modelId is the clean id, so
        # we derive the clean logical ref (basename, strip .gguf) and map it id->id.
        served_raw = None
        try:
            mst, mbody = http_json("GET", "http://127.0.0.1:%d/v1/models" % sc_port, timeout=5.0)
            if mst == 200 and isinstance(mbody, dict):
                arr = mbody.get("data") or mbody.get("models") or []
                if arr and isinstance(arr[0], dict):
                    served_raw = arr[0].get("id") or arr[0].get("model")
        except Exception as exc:
            result["notes"].append("models_query_failed:%s" % type(exc).__name__)
        result["sidecar_served_model_raw"] = served_raw
        model_id = None
        if isinstance(served_raw, str) and served_raw.strip():
            base = os.path.basename(served_raw.replace("\\", "/"))
            if base.lower().endswith(".gguf"):
                base = base[:-5]
            model_id = base or served_raw
        if not model_id:
            model_id = sc.get("model")
        result["sidecar_model_id"] = model_id
        if not model_id:
            result["verdict"] = "BLOCKED"
            result["reason"] = "resource: cannot determine sidecar model id"
            finalize(result, blocked=True)
            return

        # ---- build temp contracts ----
        base_contract = read_json(CONTRACT_SRC)
        providers = dict(base_contract.get("providers") or {})

        main_contract = {"providers": dict(providers)}
        main_contract["providers"][PROVIDER_NAME] = {
            "base_url": "http://127.0.0.1:%d/v1" % sc_port,
            "api_key_env": "EUREKA_LOCAL_API_KEY",
            "models": {model_id: model_id},
        }
        contract_main = os.path.join(EV_ROOT, "contract_main.json")
        write_json(contract_main, main_contract)
        result["contract_main"] = contract_main

        contract_red = os.path.join(EV_ROOT, "contract_red.json")
        write_json(contract_red, {"providers": dict(providers)})  # no Cherry-localtest
        result["contract_red"] = contract_red

        # ---- MAIN ARM ----
        hb("main:start")
        k_main = Kernel("main", contract_main, os.path.join(EV_ROOT, "truth_main.db"))
        ok, why = False, "not_started"
        try:
            pid = k_main.start()
            kernels.append(k_main)
            result["arms"]["main"] = {"kernel_pid": pid, "port": k_main.port,
                                      "truth_db": k_main.truth_db}
            ok, why = k_main.wait_ready(40.0)
            result["arms"]["main"]["ready"] = ok
            result["arms"]["main"]["ready_reason"] = why
            if ok:
                o = run_turn(k_main, PROVIDER_NAME, model_id, "main")
                events = read_events(k_main.truth_db, o.get("session_id"))
                assistants, terminal, cerrs = analyze_events(events)
                o["assistant_events"] = assistants
                o["terminal"] = terminal
                o["contract_errors"] = cerrs
                o["event_count"] = len(events)
                o["event_types"] = sorted({e.get("type") for e in events if e.get("type")})
                # verdict for main
                term_reason = (terminal or {}).get("reason")
                nonempty = [a for a in assistants if isinstance(a.get("text"), str) and a.get("text").strip()]
                http_ok = any(a.get("http_status") == 200 for a in nonempty)
                main_pass = (
                    term_reason in ("completed", "run_completed")
                    and bool(nonempty)
                    and http_ok
                    and not cerrs)
                o["main_pass"] = main_pass
                result["arms"]["main"].update(o)
                result["arms"]["main"]["verdict"] = "PASS" if main_pass else "FAIL"
                result["main_evidence"] = {
                    "assistant_text": nonempty[-1]["text"] if nonempty else None,
                    "assistant_http_status": nonempty[-1]["http_status"] if nonempty else None,
                    "terminal_reason": term_reason,
                    "terminal_error_code": (terminal or {}).get("error_code"),
                    "contract_errors": cerrs,
                }
            else:
                result["arms"]["main"]["verdict"] = "BLOCKED" if remaining() <= 5 else "UNDECIDABLE"
                result["arms"]["main"]["error"] = why
        except Exception as exc:
            result["arms"]["main"] = {"verdict": "UNDECIDABLE", "exception": repr(exc)}

        # ---- RED CONTROL ARM (optional enhancement) ----
        red_expected = "provider_contract_provider_missing"
        hb("red:start")
        k_red = Kernel("red", contract_red, os.path.join(EV_ROOT, "truth_red.db"))
        try:
            pid = k_red.start()
            kernels.append(k_red)
            result["arms"]["red"] = {"kernel_pid": pid, "port": k_red.port,
                                     "truth_db": k_red.truth_db,
                                     "expect": red_expected}
            rok, rwhy = k_red.wait_ready(40.0)
            result["arms"]["red"]["ready"] = rok
            result["arms"]["red"]["ready_reason"] = rwhy
            if rok:
                o = run_turn(k_red, PROVIDER_NAME, model_id, "red")
                events = read_events(k_red.truth_db, o.get("session_id"))
                assistants, terminal, cerrs = analyze_events(events)
                o["assistant_events"] = assistants
                o["terminal"] = terminal
                o["contract_errors"] = cerrs
                o["event_count"] = len(events)
                o["event_types"] = sorted({e.get("type") for e in events if e.get("type")})
                term = terminal or {}
                red_pass = (
                    term.get("reason") == "failed"
                    and term.get("error_code") == red_expected
                    and not [a for a in assistants if isinstance(a.get("text"), str) and a.get("text").strip()])
                o["red_pass"] = red_pass
                result["arms"]["red"].update(o)
                result["arms"]["red"]["verdict"] = "PASS" if red_pass else "FAIL"
                result["red_evidence"] = {
                    "terminal_reason": term.get("reason"),
                    "terminal_error_code": term.get("error_code"),
                    "contract_errors": cerrs,
                }
            else:
                result["arms"]["red"]["verdict"] = "UNDECIDABLE"
                result["arms"]["red"]["error"] = rwhy
        except Exception as exc:
            result["arms"]["red"] = {"verdict": "UNDECIDABLE", "exception": repr(exc)}

        # ---- overall ----
        mv = result["arms"].get("main", {}).get("verdict")
        rv = result["arms"].get("red", {}).get("verdict")
        if mv == "PASS" and rv == "PASS":
            result["verdict"] = "PASS"
        elif mv == "FAIL":
            result["verdict"] = "FAIL"
        elif mv == "BLOCKED":
            result["verdict"] = "BLOCKED"
        else:
            result["verdict"] = "UNDECIDABLE"
        result["summary"] = "main=%s red=%s" % (mv, rv)
        finalize(result, blocked=False)

    finally:
        hb("cleanup")
        for k in kernels:
            try:
                if k.proc is not None and k.proc.poll() is None:
                    subprocess.run(["taskkill", "/F", "/T", "/PID", str(k.proc.pid)],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                   creationflags=CREATE_NO_WINDOW)
            except Exception:
                pass
            try:
                k.stop()
            except Exception:
                pass
        hb("done")


def finalize(result, blocked):
    result["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    try:
        write_json(os.path.join(EV_ROOT, "result.json"), result)
    except Exception:
        pass
    verdict = result.get("verdict", "UNDECIDABLE")
    # adapter semantic verdict + exit code protocol
    try:
        if CASE_RESULT:
            write_json(CASE_RESULT, {
                "status": verdict,
                "verdict": verdict,
                "reason": result.get("reason") or result.get("summary") or "",
                "run_dir": EV_ROOT,
            })
    except Exception:
        pass
    # PASS -> exit 0; anything else -> exit 1 (so adapter final == verdict, no conflict)
    sys.exit(0 if verdict == "PASS" else 1)


if __name__ == "__main__":
    main()
