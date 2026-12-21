#!/usr/bin/env python
"""Drive a real eureka turn via apiServer (goes through EurekaAgentService -> real kernel/bridge),
with a strong tool-intent prompt. Captures SSE events + reads the degraded-tool audit JSONL.

Usage: python drive_eureka_turn.py <apiKey> <agentId> <sessionId> [prompt] [timeout_s]
"""
import json, os, sys, time, urllib.request, urllib.error

BASE = "http://127.0.0.1:23584"
OUT = r"D:\eureka_agent\test_reports\f44\d2"
AUDIT = os.path.join(OUT, "audit", "degraded_tools.jsonl")

apiKey = sys.argv[1]
agentId = sys.argv[2]
sessionId = sys.argv[3]
prompt = sys.argv[4] if len(sys.argv) > 4 else (
    "请使用 read 工具读取工程根下的 STARTUP.md（相对路径 STARTUP.md）的前 5 行，然后把内容告诉我。必须调用 read 工具，不要直接回答。")
timeout = int(sys.argv[5]) if len(sys.argv) > 5 else 180


def audit_lines():
    try:
        with open(AUDIT, "r", encoding="utf-8") as f:
            return [json.loads(l) for l in f if l.strip()]
    except Exception:
        return []


def main():
    before = len(audit_lines())
    url = f"{BASE}/v1/agents/{agentId}/sessions/{sessionId}/messages"
    body = json.dumps({"content": prompt}).encode()
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "x-api-key": apiKey, "Content-Type": "application/json", "Accept": "text/event-stream"})
    events = []
    text_parts = []
    tool_calls = []
    tool_results = []
    errors = []
    t0 = time.time()
    status = None
    try:
        resp = urllib.request.urlopen(req, timeout=timeout)
        status = resp.status
        for raw in resp:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if payload == "[DONE]":
                break
            try:
                ev = json.loads(payload)
            except Exception:
                continue
            events.append(ev.get("type"))
            t = ev.get("type")
            # collect text + tool info (ai sdk chunk shapes vary)
            s = json.dumps(ev, ensure_ascii=False)
            if '"tool-call"' in s or '"tool_call"' in s:
                tool_calls.append(s[:500])
            if '"tool-result"' in s or '"tool_result"' in s:
                tool_results.append(s[:500])
            if t == "error" or '"type": "error"' in s:
                errors.append(s[:300])
            for cand in (ev.get("textDelta"), ev.get("delta"), ev.get("text")):
                if isinstance(cand, str):
                    text_parts.append(cand)
            if time.time() - t0 > timeout:
                break
    except urllib.error.HTTPError as e:
        print("HTTPError", e.code, e.read().decode("utf-8", "replace")[:500])
        status = e.code
    except Exception as e:
        print("EXC", type(e).__name__, str(e)[:300])
    elapsed = round(time.time() - t0, 1)
    after = audit_lines()
    new = after[before:]
    summary = {
        "http_status": status,
        "elapsed_s": elapsed,
        "event_types": sorted(set(x for x in events if x)),
        "event_count": len(events),
        "tool_calls_count": len(tool_calls),
        "tool_results_count": len(tool_results),
        "tool_call_samples": tool_calls[:3],
        "tool_result_samples": tool_results[:3],
        "errors": errors[:3],
        "assistant_text": ("".join(text_parts))[:800],
        "audit_total_before": before,
        "audit_total_after": len(after),
        "audit_new": new,
        "audit_has_degraded_true": any(r.get("degraded") is True for r in new),
    }
    with open(os.path.join(OUT, "eureka_turn_result.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: summary[k] for k in (
        "http_status", "elapsed_s", "event_types", "tool_calls_count", "tool_results_count",
        "audit_total_after", "audit_has_degraded_true", "errors")}, ensure_ascii=False))
    print("ASSISTANT:", summary["assistant_text"][:300])
    if new:
        print("AUDIT_NEW:", json.dumps(new[:6], ensure_ascii=False))


if __name__ == "__main__":
    main()
