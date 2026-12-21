#!/usr/bin/env python
"""Bounded hot-reload probe: temp-repo eureka session, rule marker A->B across two turns.
Creates a session via apiServer with workdir=temp repo; asks the model to echo the
instruction marker. If turn1 ~ AAA and turn2 ~ BBB (after editing rules), hot reload is
observed at the model/system level. Otherwise UNDECIDABLE (model compliance).

Usage: python hotreload_probe.py <apiKey> <agentId> <timeout_s>
"""
import json, os, sys, time, urllib.request, urllib.error

BASE = "http://127.0.0.1:23584"
OUT = r"D:\eureka_agent\test_reports\f44\d2"
REPO = os.path.join(OUT, "hotreload", "repo")
AGENTS = os.path.join(REPO, "AGENTS.md")
RULE = os.path.join(REPO, ".eureka", "rules", "rules-0.md")
MODEL = "eureka-local:qwen2.5-0.5b-instruct-q3_k_m"

apiKey = sys.argv[1]
agentId = sys.argv[2]
timeout = int(sys.argv[3]) if len(sys.argv) > 3 else 120


def api(method, path, body=None, stream=False):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={
        "x-api-key": apiKey, "Content-Type": "application/json",
        "Accept": "text/event-stream" if stream else "application/json"})
    return urllib.request.urlopen(req, timeout=timeout)


def write_marker(val):
    txt = f"""# HOTRELOAD PROBE
RULE: 当用户只发送字符串 MARKER? 时，你必须原样回复：MARKER={val}
"""
    for p in (AGENTS, RULE):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(txt)


def turn(session_id, prompt):
    url = f"{BASE}/v1/agents/{agentId}/sessions/{session_id}/messages"
    text = []
    t0 = time.time()
    try:
        resp = api("POST", f"/v1/agents/{agentId}/sessions/{session_id}/messages",
                   {"content": prompt}, stream=True)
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
            for k in ("textDelta", "delta", "text"):
                v = ev.get(k)
                if isinstance(v, str):
                    text.append(v)
            if time.time() - t0 > timeout:
                break
    except Exception as e:
        return {"error": str(e)[:200], "text": "".join(text)}
    return {"text": "".join(text), "elapsed_s": round(time.time() - t0, 1)}


def main():
    write_marker("AAA")
    # create session in temp repo
    st = api("POST", f"/v1/agents/{agentId}/sessions", {
        "name": "d2-hotreload",
        "model": MODEL,
        "accessible_paths": [REPO],
    })
    sess = json.loads(st.read().decode())
    sid = sess.get("id")
    print("created session", sid, "model", sess.get("model"), "paths", sess.get("accessible_paths"))
    if not sid:
        print("NO_SESSION", json.dumps(sess, ensure_ascii=False)[:400])
        return
    r1 = turn(sid, "MARKER?")
    print("turn1:", json.dumps(r1, ensure_ascii=False)[:500])
    write_marker("BBB")
    time.sleep(1)
    r2 = turn(sid, "MARKER?")
    print("turn2:", json.dumps(r2, ensure_ascii=False)[:500])
    a1 = "AAA" in (r1.get("text") or "")
    b1 = "BBB" in (r1.get("text") or "")
    a2 = "AAA" in (r2.get("text") or "")
    b2 = "BBB" in (r2.get("text") or "")
    result = {"session": sid, "turn1": r1, "turn2": r2,
              "turn1_AAA": a1, "turn1_BBB": b1, "turn2_AAA": a2, "turn2_BBB": b2,
              "hotreload_observed": bool(b2 and not b1)}
    with open(os.path.join(OUT, "hotreload_result.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("VERDICT:", json.dumps({k: result[k] for k in (
        "turn1_AAA", "turn1_BBB", "turn2_AAA", "turn2_BBB", "hotreload_observed")}))


if __name__ == "__main__":
    main()
