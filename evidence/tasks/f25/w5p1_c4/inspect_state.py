# -*- coding: utf-8 -*-
"""W5-P1 evidence inspector: eureka write paths + GN-004 terminal/conclusion."""
import json
import pathlib
import re
import sqlite3

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f25\w5p1_c4")
KDB = pathlib.Path.home() / ".local" / "share" / "opencode" / "opencode-dev.db"


def msgs(sid):
    c = sqlite3.connect(str(KDB))
    try:
        rows = c.execute("SELECT id,data,time_created FROM message WHERE session_id=? ORDER BY time_created", (sid,)).fetchall()
        out = []
        for mid, data, ts in rows:
            try:
                info = json.loads(data)
            except Exception:
                info = {"raw": data}
            parts = []
            for (pdata,) in c.execute("SELECT data FROM part WHERE message_id=? ORDER BY time_created", (mid,)).fetchall():
                try:
                    parts.append(json.loads(pdata))
                except Exception:
                    pass
            info["parts"] = parts
            out.append({"id": mid, "info": info, "time_created": ts})
    finally:
        c.close()
    return out


def text(m):
    return "".join(p.get("text", "") for p in (m["info"].get("parts") or []) if isinstance(p, dict) and p.get("type") == "text")


def main():
    b2 = json.loads((OUT / "b2_continue.json").read_text(encoding="utf-8"))
    eureka_sid = b2["kernel_session"]["id"]
    nonce = b2["nonce"]
    t0 = 0
    rec = {"eureka_session": eureka_sid, "nonce": nonce, "write_calls": [], "tool_counts": {}, "skill_calls": [], "reads": []}
    for m in msgs(eureka_sid):
        for p in (m["info"].get("parts") or []):
            if not isinstance(p, dict) or p.get("type") != "tool":
                continue
            tool = (p.get("tool") or "").lower()
            st = p.get("state") or {}
            inp = st.get("input") or {}
            rec["tool_counts"][tool] = rec["tool_counts"].get(tool, 0) + 1
            fp = str(inp.get("filePath") or inp.get("file_path") or inp.get("path") or "")
            if tool in ("write", "edit", "multiedit", "apply_patch", "patch"):
                rec["write_calls"].append({"tool": tool, "path": fp, "status": st.get("status"), "ts": m["time_created"]})
            if tool == "skill":
                rec["skill_calls"].append({"name": inp.get("name"), "status": st.get("status"), "ts": m["time_created"]})
            if tool in ("read", "file_read") and fp:
                rec["reads"].append(fp)

    # GN-004
    gn = (json.loads((OUT / "c_observe.json").read_text(encoding="utf-8")).get("gn004_sessions") or [])
    rec["gn004"] = []
    for g in gn:
        sid = g["id"]
        ms = msgs(sid)
        asst = []
        finish = None
        reads = []
        for m in ms:
            if (m["info"].get("role") or "") == "assistant":
                finish = m["info"].get("finish") or finish
                t = text(m)
                if t:
                    asst.append(t)
            for p in (m["info"].get("parts") or []):
                if isinstance(p, dict) and p.get("type") == "tool":
                    st = p.get("state") or {}
                    inp = st.get("input") or {}
                    fp = str(inp.get("filePath") or inp.get("file_path") or inp.get("path") or "")
                    if fp:
                        reads.append(fp)
        blob = "\n".join(asst)
        low = [r.replace("\\", "/").lower() for r in reads]
        rec["gn004"].append({
            "id": sid,
            "finish": finish,
            "message_count": len(ms),
            "instrument": {
                "g3_skill_md": any("g3-gn004-eurekaspec-review" in r and r.endswith("skill.md") for r in low),
                "judge_card": any("判据执行卡" in r for r in low),
                "probe_card": any("探针协议卡" in r for r in low),
            },
            "conclusion_tokens": {k: (k in blob) for k in ("HARD_BLOCK", "SOFT_BLOCK", "PASS", "通过", "警示放行", "阻断", "四值")},
            "assistant_tail": blob[-2500:],
        })
    (OUT / "inspect_state.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "eureka_session": eureka_sid,
        "tool_counts": rec["tool_counts"],
        "write_calls": rec["write_calls"],
        "skill_calls": rec["skill_calls"],
        "gn004": [{k: v for k, v in g.items() if k != "assistant_tail"} for g in rec["gn004"]],
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
