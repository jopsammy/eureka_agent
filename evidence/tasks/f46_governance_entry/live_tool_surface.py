"""Live read-only tool-surface probe for the restarted dev-58 prokaryon kernel.

Purpose (task E): prove that a REAL session on the live kernel (23336) sees the new
core tool surface, without submitting any contract that needs human review.

Phases (run separately, each <=120s via the F40 adapter):
  --phase task : create an eureka session, ask it to call `task` with
                 subagent_type="GN-004" (trivial child that only replies OK).
                 Asserts: task tool.result ok + subagent_type=GN-004; the child
                 session row has agent=GN-004 and title ends with "(@GN-004 subagent)".
                 No governance submission, child is read-only (GN-004 has no write).
  --phase gov  : create an eureka session, ask it to call `governance_submit` with an
                 INTENTIONALLY INVALID submission_type so the tool fails validation
                 BEFORE any bridge POST. Asserts the live tool returns
                 error_code=tool_bad_arguments (tool exists on the live surface),
                 NOT tool_not_allowed (old kernel). Zero governance side effects.

Bounded: 90s terminal deadline per session / 30s stall. If the model does not call
the requested tool, the phase is UNDECIDABLE (never written as product red/green).
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import time
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:23336"
MODEL = {"provider": "deepseek", "model_id": "deepseek-flash"}
TERMINAL_DEADLINE_S = 90.0
STALL_S = 30.0
_REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TRUTH_DB = os.path.join(_REPO, "modules", "模块i_EurekaProkaryon", "data", "truth_eureka.db")


def _db_rows(sid: str, types: tuple[str, ...]) -> list[dict]:
    """Read-only query of the kernel truth DB for a session's events (D-T2 fix:
    tool.result lives in the event ledger, not in the message-part projection)."""
    uri = "file:" + TRUTH_DB.replace("\\", "/") + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=5)
    try:
        marks = ",".join("?" for _ in types)
        rows = list(conn.execute(
            f"SELECT type, data FROM event WHERE aggregate_id=? AND type IN ({marks}) ORDER BY seq",
            (sid, *types)))
    finally:
        conn.close()
    out: list[dict] = []
    for typ, data in rows:
        try:
            parsed = json.loads(data)
        except Exception:
            continue
        if isinstance(parsed, dict):
            parsed["_event_type"] = typ
            out.append(parsed)
    return out


def _tool_results(sid: str) -> list[dict]:
    return _db_rows(sid, ("tool.result",))


def _session_birth(sid: str) -> dict | None:
    rows = _db_rows(sid, ("session.created",))
    return rows[0] if rows else None


def _req(method, path, body=None, timeout=10):
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return int(r.status), (json.loads(raw.decode("utf-8")) if raw else {})
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        return int(exc.code), (json.loads(raw.decode("utf-8")) if raw else {})


def _create(title: str):
    status, created = _req("POST", "/session", {"agent": "eureka", "model": MODEL,
                                                "metadata": {"title": title}})
    if status not in (200, 201):
        return None, {"status": status, "body": created}
    sid = created.get("session_id") or created.get("id")
    return sid, created


def _wait_terminal(sid: str, beacon):
    started = time.monotonic()
    last = started
    while time.monotonic() - started < TERMINAL_DEADLINE_S:
        _status, frame = _req("GET", "/session/%s/state" % sid)
        state = frame.get("state") if isinstance(frame, dict) else None
        beacon("poll:%s" % state)
        if state == "terminal":
            return frame
        if time.monotonic() - last > STALL_S:
            return None
        time.sleep(0.5)
    return None


def _texts(page: dict) -> list[str]:
    out: list[str] = []
    for node in page.get("messages", []):
        for part in node.get("parts", []):
            if not isinstance(part, dict):
                continue
            data = part.get("data") if isinstance(part.get("data"), dict) else {}
            if part.get("type") == "text" and isinstance(data.get("text"), str):
                out.append(data["text"])
    return out


def phase_task(beacon) -> int:
    sid, err = _create("F46 live task governance probe")
    if not sid:
        print(json.dumps({"status": "BLOCKED", "reason": "create_failed", "body": err}))
        return 1
    prompt = (
        "现在必须调用 task 工具，不要只用文本回答。"
        "调用参数：description=\"f46-live\"，prompt=\"只回复 OK，不要使用任何工具\"，"
        "subagent_type=\"GN-004\"。这是工具面存在性探测。调用完成后再回复 TASK-DONE。"
        "如果你不调用 task 工具，本次探测就失败。"
    )
    beacon("task:prompt")
    status, accepted = _req("POST", "/session/%s/prompt" % sid, {"text": prompt})
    if status not in (200, 202):
        print(json.dumps({"status": "BLOCKED", "reason": "prompt_%s" % status,
                          "body": accepted, "session_id": sid}))
        return 1

    terminal = _wait_terminal(sid, beacon)
    if terminal is None:
        print(json.dumps({"status": "UNDECIDABLE", "reason": "terminal_timeout_or_stall",
                          "session_id": sid}))
        return 1

    _status, page = _req("GET", "/session/%s/message?after_seq=-1&limit=200" % sid)
    tool_results = _tool_results(sid)
    task_results = [r for r in tool_results if r.get("name") == "task"]
    if not task_results:
        print(json.dumps({"status": "UNDECIDABLE", "reason": "model_did_not_call_task",
                          "session_id": sid, "tool_results_seen": tool_results,
                          "final_text": (_texts(page) or [""])[-1][:300]}))
        return 1
    task_result = task_results[-1]
    if task_result.get("ok") is not True:
        print(json.dumps({"status": "FAIL", "reason": "task_result_not_ok",
                          "task_result": task_result, "session_id": sid}))
        return 1
    content = task_result.get("content") or {}
    child_sid = content.get("child_session_id")
    if content.get("subagent_type") != "GN-004" or not child_sid:
        print(json.dumps({"status": "FAIL", "reason": "task_result_shape",
                          "content": content, "session_id": sid}))
        return 1

    birth = _session_birth(child_sid)
    if not birth:
        print(json.dumps({"status": "UNDECIDABLE", "reason": "child_birth_missing",
                          "child_session_id": child_sid}))
        return 1
    title = birth.get("title") or ""
    ok = (birth.get("agent") == "GN-004"
          and birth.get("parentID") == sid
          and title.endswith("(@GN-004 subagent)"))
    print(json.dumps({
        "status": "PASS" if ok else "FAIL",
        "session_id": sid,
        "child_session_id": child_sid,
        "child_agent": birth.get("agent"),
        "child_title": title,
        "task_subagent_type": content.get("subagent_type"),
        "terminal_reason": terminal.get("terminal_reason"),
    }, ensure_ascii=True))
    return 0 if ok else 1


def phase_gov(beacon) -> int:
    sid, err = _create("F46 live governance tool-surface probe")
    if not sid:
        print(json.dumps({"status": "BLOCKED", "reason": "create_failed", "body": err}))
        return 1
    prompt = (
        "现在必须调用 governance_submit 工具，不要只用文本回答。"
        "务必使用非法 submission_type 值 \"__tool_probe_invalid__\"，其它必填字段用占位值："
        "submission_id=\"probe-0\"，initiator=\"eureka\"，target=\"sandbox/probe.txt\"，"
        "what=\"probe\"，why=\"probe\"，excluded_alternatives=[]。"
        "这是工具存在性探测：绝对不要提交任何真实治理内容，也不要改成合法 submission_type。"
        "调用后回复你看到的 error_code。如果你不调用 governance_submit 工具，本次探测就失败。"
    )
    beacon("gov:prompt")
    status, accepted = _req("POST", "/session/%s/prompt" % sid, {"text": prompt})
    if status not in (200, 202):
        print(json.dumps({"status": "BLOCKED", "reason": "prompt_%s" % status,
                          "body": accepted, "session_id": sid}))
        return 1

    terminal = _wait_terminal(sid, beacon)
    if terminal is None:
        print(json.dumps({"status": "UNDECIDABLE", "reason": "terminal_timeout_or_stall",
                          "session_id": sid}))
        return 1

    _status, page = _req("GET", "/session/%s/message?after_seq=-1&limit=200" % sid)
    tool_results = _tool_results(sid)
    gov = [r for r in tool_results if r.get("name") == "governance_submit"]
    if not gov:
        print(json.dumps({"status": "UNDECIDABLE", "reason": "model_did_not_call_governance_submit",
                          "session_id": sid, "tool_results_seen": tool_results,
                          "final_text": (_texts(page) or [""])[-1][:300]}))
        return 1
    result = gov[-1]
    # New kernel: tool exists and fails validation before any bridge POST.
    ok = result.get("error_code") == "tool_bad_arguments"
    print(json.dumps({
        "status": "PASS" if ok else "FAIL",
        "session_id": sid,
        "governance_result": result,
        "expected_error_code": "tool_bad_arguments",
        "note": "old kernel would return tool_not_allowed; no bridge POST on invalid type",
    }, ensure_ascii=True))
    return 0 if ok else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=("task", "gov"), required=True)
    parser.add_argument("--progress-file",
                        default=os.environ.get("TEST_WALL_PROGRESS_FILE", ""))
    args = parser.parse_args()

    def beacon(tag: str) -> None:
        if args.progress_file:
            try:
                with open(args.progress_file, "a", encoding="utf-8") as fh:
                    fh.write("PROGRESS %s\n" % tag)
            except OSError:
                pass

    beacon("health")
    status, _body = _req("GET", "/healthz")
    if status != 200:
        print(json.dumps({"status": "BLOCKED", "reason": "healthz_%s" % status}))
        return 1

    return phase_task(beacon) if args.phase == "task" else phase_gov(beacon)


if __name__ == "__main__":
    raise SystemExit(main())
