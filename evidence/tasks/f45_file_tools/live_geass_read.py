"""Live proof: Geass sub-session on the real dev-58 prokaryon kernel can use `read`.

- Creates an agent=Geass session on http://127.0.0.1:23336 (restarted with new code).
- Prompts it (model deepseek-flash) to call the `read` tool on a real public file and
  answer the schema `title` value (a distinctive project string).
- Read-only: no write to public/** is attempted.

Bounded: 90s terminal deadline / 30s stall. Exits 0 only when the assistant text
contains the expected title (evidence that the read tool actually executed).
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:23336"
MODEL = {"provider": "deepseek", "model_id": "deepseek-flash"}
TARGET = "public/schema/sandbox_cosmology_test.schema.json"
EXPECT = "离谱文档条目"
PROMPT = (
    "请使用 read 工具读取文件 " + TARGET + "，然后只回复该 JSON 的 title 字段值"
    "（一个中文短语），不要解释、不要加引号。必须实际调用 read 工具，禁止凭记忆回答。"
)
TERMINAL_DEADLINE_S = 90.0
STALL_S = 30.0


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


def main() -> int:
    progress = os.environ.get("TEST_WALL_PROGRESS_FILE", "")

    def beacon(tag):
        if progress:
            try:
                with open(progress, "a", encoding="utf-8") as fh:
                    fh.write("PROGRESS %s\n" % tag)
            except OSError:
                pass

    beacon("health")
    status, body = _req("GET", "/healthz")
    if status != 200:
        print(json.dumps({"status": "BLOCKED", "reason": "healthz_%s" % status}))
        return 1

    beacon("create")
    status, created = _req("POST", "/session", {
        "agent": "Geass",
        "model": MODEL,
        "metadata": {"title": "F45 geass read live probe"},
    })
    if status not in (200, 201):
        print(json.dumps({"status": "BLOCKED", "reason": "create_%s" % status, "body": created}))
        return 1
    sid = created.get("session_id") or created.get("id")
    if not sid:
        print(json.dumps({"status": "BLOCKED", "reason": "no_session_id", "body": created}))
        return 1

    beacon("prompt")
    status, accepted = _req("POST", "/session/%s/prompt" % sid, {"text": PROMPT})
    if status not in (200, 202):
        print(json.dumps({"status": "BLOCKED", "reason": "prompt_%s" % status, "body": accepted}))
        return 1

    started = time.monotonic()
    last = started
    terminal = None
    while time.monotonic() - started < TERMINAL_DEADLINE_S:
        status, frame = _req("GET", "/session/%s/state" % sid)
        state = frame.get("state") if isinstance(frame, dict) else None
        beacon("poll:%s" % state)
        if state == "terminal":
            terminal = frame
            break
        if time.monotonic() - last > STALL_S:
            print(json.dumps({"status": "UNDECIDABLE", "reason": "stall", "session_id": sid}))
            return 1
        time.sleep(0.5)

    if terminal is None:
        print(json.dumps({"status": "UNDECIDABLE", "reason": "terminal_timeout", "session_id": sid}))
        return 1

    status, page = _req("GET", "/session/%s/message?after_seq=-1&limit=200" % sid)
    texts, tool_names = [], []
    for node in page.get("messages", []):
        for part in node.get("parts", []):
            if not isinstance(part, dict):
                continue
            data = part.get("data") if isinstance(part.get("data"), dict) else {}
            if part.get("type") == "text" and isinstance(data.get("text"), str):
                texts.append(data["text"])
            name = data.get("name")
            if isinstance(name, str):
                tool_names.append({"name": name, "ok": data.get("ok"),
                                   "error_code": data.get("error_code")})
    final_text = texts[-1] if texts else ""
    hit = EXPECT in final_text
    result = {
        "status": "PASS" if hit else "FAIL",
        "session_id": sid,
        "terminal_reason": terminal.get("terminal_reason"),
        "expected": EXPECT,
        "final_text": final_text[:400],
        "tool_results_seen": tool_names,
        "target": TARGET,
        "pid_hint": "new kernel pid recorded separately",
    }
    print(json.dumps(result, ensure_ascii=True))
    try:
        out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "live_geass_read_result.json")
        with open(out_path, "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=True, indent=2)
    except OSError:
        pass
    return 0 if hit else 1


if __name__ == "__main__":
    raise SystemExit(main())
