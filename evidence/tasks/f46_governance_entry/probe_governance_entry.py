"""F46 governance-entry probe (F40 adapter entry target).

Covers the 2026-11-17 new-core governance entry gap:
  - modulei builtin_tools had no `governance_submit` tool (B case: model could not
    submit governance) and `TASK_ALLOWED_SUBAGENTS=("general",)` (A/C case: task
    could not spawn GN-004/Geass/Homura; children degraded to agent=eureka).

Modes (meant to run via test_reports/_harness/test_entry_adapter.py, case <=120s):
  --mode red    : 变因对照/消融 (popper-sword 手法#7). Restores the EXACT pre-fix
                  module registries (ALLOWED_TOOL_NAMES / TOOL_SPECS /
                  TASK_ALLOWED_SUBAGENTS) that the dispatch guards read, and proves
                  the defect: governance_submit -> tool_not_allowed, task GN-004 ->
                  task_subagent_not_allowed. The guards themselves are unchanged, so
                  this ablation reproduces pre-fix behaviour faithfully. The actual
                  pre-fix runtime symptom was already observed as MDLT A/B/C FAIL
                  (0/0 contracts, bridge healthy; root cause = missing entry/allowlist).
  --mode green  : post-fix checks: registry+spec, mock-bridge receives the forced
                  context session_id + args, task governance children born with the
                  family agent (general still eureka), typed errors for missing
                  session_id / unreachable bridge, and unprivileged agents still
                  cannot write public/**.

Self-contained (plain asserts, exit 0/1). Never touches the real bridge, real
public/, or triggers any human decision.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(_HERE))  # test_reports/f46_* -> repo root
_SESSION_DIR = os.path.join(_REPO_ROOT, "modules", "模块i_EurekaProkaryon", "session")
if _SESSION_DIR not in sys.path:
    sys.path.insert(0, _SESSION_DIR)

import builtin_tools  # noqa: E402

_SID = "ses_f46_probe_001"
_PRE_FIX_ALLOWED = ("f701_echo", "task", "bash", "read", "write")
_PRE_FIX_TASK_ALLOWED = ("general",)


def _print(msg: str) -> None:
    print(msg, flush=True)


def _args(**over):
    base = {
        "submission_type": "GN-004",
        "submission_id": "sub-f46-001",
        "initiator": "eureka",
        "target": "sandbox/probe.txt",
        "what": "observe",
        "why": "f46 probe",
        "excluded_alternatives": ["direct-write"],
    }
    base.update(over)
    return base


def _parent(session_id: str = _SID):
    return SimpleNamespace(session_id=session_id, agent="eureka",
                           model={"provider": "p", "model_id": "m"},
                           metadata={}, halt=threading.Event())


class _FakeService:
    def __init__(self) -> None:
        self.created: list[dict] = []
        self.prompts: list[tuple[str, dict]] = []

    def create_session(self, body):
        self.created.append(body)
        return 201, {"session_id": "ses_child_%d" % len(self.created)}

    def prompt(self, sid, body):
        self.prompts.append((sid, body))

    def state(self, sid):
        return {"state": "terminal", "terminal_reason": "completed"}

    def messages(self, session_id, after_seq, limit):
        return {"messages": [{"role": "assistant",
                              "parts": [{"type": "text", "data": {"text": "ok"}}]}]}

    def interrupt(self, sid, body):
        return None


class _MockBridge:
    def __init__(self, response: dict, status: int = 200) -> None:
        self.response = response
        self.status = int(status)
        self.requests: list[dict] = []
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    def __enter__(self):
        outer = self

        class _Handler(BaseHTTPRequestHandler):
            def log_message(self, *_a, **_k):
                return

            def do_POST(self):  # noqa: N802
                length = int(self.headers.get("Content-Length", "0") or "0")
                raw = self.rfile.read(length) if length else b""
                try:
                    parsed = json.loads(raw.decode("utf-8")) if raw else {}
                except Exception:
                    parsed = {"_raw": raw.decode("utf-8", "replace")}
                outer.requests.append({"path": self.path, "body": parsed})
                body = json.dumps(outer.response, ensure_ascii=False).encode("utf-8")
                self.send_response(outer.status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *_exc):
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
        if self._thread is not None:
            self._thread.join(timeout=5)

    @property
    def base_url(self) -> str:
        assert self._server is not None
        host, port = self._server.server_address[:2]
        return f"http://{host}:{int(port)}"

    @property
    def last_body(self) -> dict:
        assert self.requests, "mock bridge received no request"
        return self.requests[-1]["body"]


def run_red() -> int:
    """Ablation: restore pre-fix registries -> reproduce the defect."""
    original_allowed = builtin_tools.ALLOWED_TOOL_NAMES
    original_specs = builtin_tools.TOOL_SPECS
    original_task_allowed = builtin_tools.TASK_ALLOWED_SUBAGENTS
    try:
        builtin_tools.ALLOWED_TOOL_NAMES = _PRE_FIX_ALLOWED
        builtin_tools.TOOL_SPECS = [s for s in original_specs
                                    if s.get("function", {}).get("name") != "governance_submit"]
        builtin_tools.TASK_ALLOWED_SUBAGENTS = _PRE_FIX_TASK_ALLOWED

        _print("RED pre-fix tool names: %r" % ([s["function"]["name"]
                                                for s in builtin_tools.TOOL_SPECS],))
        g = builtin_tools.dispatch_tool("governance_submit", json.dumps(_args()),
                                        context={"session": _parent()})
        _print("RED governance_submit -> %r" % (g,))
        assert g.get("ok") is False and g.get("error_code") == "tool_not_allowed", g

        svc = _FakeService()
        t = builtin_tools.dispatch_tool("task", json.dumps({
            "prompt": "x", "subagent_type": "GN-004"}),
            context={"service": svc, "session": _parent()})
        _print("RED task GN-004 -> %r" % (t,))
        assert t.get("ok") is False and t.get("error_code") == "task_subagent_not_allowed", t
        assert not svc.created, "pre-fix task must not create a governance child"

        _print("RED OK: pre-fix registries reproduce tool_not_allowed + task_subagent_not_allowed")
        return 0
    finally:
        builtin_tools.ALLOWED_TOOL_NAMES = original_allowed
        builtin_tools.TOOL_SPECS = original_specs
        builtin_tools.TASK_ALLOWED_SUBAGENTS = original_task_allowed


def run_green() -> int:
    checks = 0

    # -- registration + spec ------------------------------------------------
    names = [s["function"]["name"] for s in builtin_tools.TOOL_SPECS]
    assert "governance_submit" in names, names
    assert "governance_submit" in builtin_tools.ALLOWED_TOOL_NAMES
    spec = next(s for s in builtin_tools.TOOL_SPECS
                if s["function"]["name"] == "governance_submit")
    props = spec["function"]["parameters"]["properties"]
    for field in ("submission_type", "submission_id", "initiator", "target", "what", "why",
                  "excluded_alternatives", "evidence_refs", "contract", "anchor", "advisory",
                  "skip_human_review", "wait"):
        assert field in props, field
    assert props["submission_type"]["enum"] == ["contract", "anchor", "GN-004", "advisory"]
    task_spec = next(s for s in builtin_tools.TOOL_SPECS
                     if s["function"]["name"] == "task")
    assert task_spec["function"]["parameters"]["properties"]["subagent_type"]["enum"] == [
        "general", "GN-004", "Geass", "Homura"]
    assert tuple(builtin_tools.TASK_ALLOWED_SUBAGENTS) == (
        "general", "GN-004", "Geass", "Homura")
    import tool_intent
    assert tool_intent.has_tool_intent("call governance_submit") is True
    checks += 1

    # -- mock bridge receives forced session_id + args ----------------------
    with _MockBridge({"data": {"ok": True, "status": "awaiting_human",
                               "submission_id": "sub-f46-001"}}) as bridge:
        os.environ["EUREKA_BRIDGE_BASE_URL"] = bridge.base_url
        try:
            res = builtin_tools.dispatch_tool(
                "governance_submit",
                json.dumps(_args(session_id="ses_forged")),
                context={"session": _parent()})
        finally:
            os.environ.pop("EUREKA_BRIDGE_BASE_URL", None)
    assert res.get("ok") is True, res
    assert res["content"]["status"] == "awaiting_human", res
    sent = bridge.last_body
    assert sent["session_id"] == _SID, sent  # context wins over forged arg
    assert sent["what"] == "observe" and sent["excluded_alternatives"] == ["direct-write"]
    assert sent["wait"] is False, sent
    checks += 1

    # -- task child agent matrix -------------------------------------------
    expect = {"general": "eureka", "GN-004": "GN-004", "Geass": "Geass", "Homura": "Homura"}
    for subagent_type, want_agent in expect.items():
        svc = _FakeService()
        out = builtin_tools.dispatch_tool("task", json.dumps({
            "description": f"f46-{subagent_type}",
            "prompt": "governance child",
            "subagent_type": subagent_type,
        }), context={"service": svc, "session": _parent()})
        assert out.get("ok") is True, (subagent_type, out)
        created = svc.created[0]
        assert created["agent"] == want_agent, (subagent_type, created)
        assert created["title"].endswith(f"(@{subagent_type} subagent)"), created["title"]
        assert created["model"] == {"provider": "p", "model_id": "m"}, created["model"]
    checks += 1

    # -- typed errors ------------------------------------------------------
    missing = builtin_tools.dispatch_tool("governance_submit", json.dumps(_args()),
                                          context={"session": object()})
    assert missing.get("error_code") == "tool_context_missing", missing
    os.environ["EUREKA_BRIDGE_BASE_URL"] = "http://127.0.0.1:9"
    try:
        unreachable = builtin_tools.dispatch_tool("governance_submit", json.dumps(_args()),
                                                  context={"session": _parent()})
    finally:
        os.environ.pop("EUREKA_BRIDGE_BASE_URL", None)
    assert unreachable.get("error_code") == "governance_bridge_unreachable", unreachable
    checks += 1

    # -- no regression: unprivileged write still denied --------------------
    root = Path(tempfile.mkdtemp(prefix="eureka_f46_"))
    (root / "public").mkdir()
    (root / "src").mkdir()
    original_root = builtin_tools.REPO_ROOT
    builtin_tools.REPO_ROOT = str(root)
    try:
        for agent in ("GN-004", "eureka", "general"):
            w = builtin_tools.dispatch_tool(
                "write", {"path": "public/x.json", "content": "{}"},
                context={"session": SimpleNamespace(agent=agent)})
            assert w.get("ok") is False and w.get("error_code") == "tool_not_allowed", (agent, w)
    finally:
        builtin_tools.REPO_ROOT = original_root
        import shutil
        shutil.rmtree(root, ignore_errors=True)
    checks += 1

    _print("GREEN OK: %d groups passed" % checks)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("red", "green"), default="green")
    parser.add_argument("--progress-file",
                        default=os.environ.get("TEST_WALL_PROGRESS_FILE", ""))
    args = parser.parse_args()

    def _beacon(tag: str) -> None:
        if args.progress_file:
            try:
                with open(args.progress_file, "a", encoding="utf-8") as fh:
                    fh.write("PROGRESS %s\n" % tag)
            except OSError:
                pass

    _beacon("start:%s" % args.mode)
    code = run_red() if args.mode == "red" else run_green()
    _beacon("done:%s:%d" % (args.mode, code))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
