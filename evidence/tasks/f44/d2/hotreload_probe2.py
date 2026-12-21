#!/usr/bin/env python
"""Hot-reload probe v2: warmup then MARKER turns, raw SSE capture."""
import json, os, sys, time, urllib.request

BASE = "http://127.0.0.1:23584"
OUT = r"D:\eureka_agent\test_reports\f44\d2"
REPO = os.path.join(OUT, "hotreload", "repo")
AGENTS = os.path.join(REPO, "AGENTS.md")
RULE = os.path.join(REPO, ".eureka", "rules", "rules-0.md")
MODEL = "eureka-local:qwen2.5-0.5b-instruct-q3_k_m"
apiKey = sys.argv[1]; agentId = sys.argv[2]; timeout = int(sys.argv[3]) if len(sys.argv) > 3 else 90


def api(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
        headers={"x-api-key": apiKey, "Content-Type": "application/json", "Accept": "text/event-stream"})
    return urllib.request.urlopen(req, timeout=timeout)


def write_marker(val):
    txt = f"# HOTRELOAD PROBE\nRULE: 当用户只发送字符串 MARKER? 时，你必须原样回复：MARKER={val}\n"
    for p in (AGENTS, RULE):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w", encoding="utf-8").write(txt)


def turn(sid, prompt):
    text, types, raw = [], [], []
    t0 = time.time()
    try:
        resp = api("POST", f"/v1/agents/{agentId}/sessions/{sid}/messages", {"content": prompt})
        for line in resp:
            s = line.decode("utf-8", "replace").strip()
            if not s.startswith("data:"):
                continue
            p = s[5:].strip()
            if p == "[DONE]":
                break
            try:
                ev = json.loads(p)
            except Exception:
                continue
            types.append(ev.get("type"))
            if len(raw) < 6:
                raw.append(json.dumps(ev, ensure_ascii=False)[:220])
            for k in ("textDelta", "delta", "text", "content"):
                v = ev.get(k)
                if isinstance(v, str):
                    text.append(v)
            # nested chunk.textDelta
            ch = ev.get("chunk")
            if isinstance(ch, dict):
                for k in ("textDelta", "delta", "text"):
                    if isinstance(ch.get(k), str):
                        text.append(ch[k])
            if time.time() - t0 > timeout:
                break
    except Exception as e:
        return {"error": str(e)[:200], "text": "".join(text), "types": types}
    return {"text": "".join(text), "types": sorted(set(x for x in types if x)),
            "n": len(types), "elapsed_s": round(time.time() - t0, 1), "raw": raw}


def main():
    write_marker("AAA")
    resp = api("POST", f"/v1/agents/{agentId}/sessions", {"name": "d2-hr2", "model": MODEL, "accessible_paths": [REPO]})
    sess = json.loads(resp.read().decode()); sid = sess.get("id")
    print("session", sid)
    print("warmup", json.dumps(turn(sid, "请只回复：ok"), ensure_ascii=False)[:400])
    r1 = turn(sid, "MARKER?")
    print("turn1(AAA)", json.dumps(r1, ensure_ascii=False)[:700])
    write_marker("BBB"); time.sleep(1)
    r2 = turn(sid, "MARKER?")
    print("turn2(BBB)", json.dumps(r2, ensure_ascii=False)[:700])
    res = {"session": sid, "turn1": r1, "turn2": r2,
           "turn1_AAA": "AAA" in (r1.get("text") or ""), "turn1_BBB": "BBB" in (r1.get("text") or ""),
           "turn2_AAA": "AAA" in (r2.get("text") or ""), "turn2_BBB": "BBB" in (r2.get("text") or "")}
    res["hotreload_observed"] = bool(res["turn2_BBB"] and not res["turn1_BBB"])
    open(os.path.join(OUT, "hotreload_result2.json"), "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2))
    print("VERDICT", json.dumps({k: res[k] for k in ("turn1_AAA", "turn1_BBB", "turn2_AAA", "turn2_BBB", "hotreload_observed")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
