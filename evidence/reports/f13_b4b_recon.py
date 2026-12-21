# -*- coding: utf-8 -*-
"""f13 B4 案组B（D-B4-4~8）勘察：dev 存活 / 基线行数 / 目录指纹 / 新建会话按钮探测。
只读，落盘 evidence/B4/_recon/b4b_recon.json。"""
import json
import sys
import urllib.request

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b4_lib import (  # noqa: E402
    dir_fingerprint, ledger_rows, save, u1_rows,
)

ANCH = r"d:\eureka_agent\.anchors"
SBX = r"d:\eureka_agent\sandbox"
CORE = "http://127.0.0.1:4096"


def probe(url, timeout=10):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status
    except Exception as e:
        return f"ERR {type(e).__name__}: {str(e)[:80]}"


def core_sessions():
    try:
        return json.loads(urllib.request.urlopen(CORE + "/session", timeout=15).read())
    except Exception as e:
        return {"err": str(e)[:100]}


def main():
    out = {"ts": __import__("time").strftime("%Y-%m-%d %H:%M:%S")}
    # 1) dev 存活
    out["alive"] = {
        "core_4096": probe(CORE + "/session"),
        "bridge_8770_root": probe("http://127.0.0.1:8770/"),
        "cdp_9333": probe("http://127.0.0.1:9333/json"),
    }
    # 2) 基线行数（案组B 差分基线）
    u1 = u1_rows()
    led = ledger_rows()
    out["baseline"] = {"u1_lines": len(u1), "ledger_lines": len(led)}
    # 3) 核会话画像（agent 维度计数 + 最近 5 个）
    sess = core_sessions()
    if isinstance(sess, list):
        agents = {}
        for s in sess:
            a = s.get("agent") or "?"
            agents[a] = agents.get(a, 0) + 1
        out["core_sessions"] = {
            "n": len(sess), "by_agent": agents,
            "recent": [{"id": s.get("id", "")[:28], "agent": s.get("agent"),
                        "title": (s.get("title") or "")[:40],
                        "upd": s.get("time", {}).get("updated")} for s in sess[-8:]],
        }
    else:
        out["core_sessions"] = sess
    # 4) 目录指纹（.anchors + sandbox）
    out["anchors_fingerprint_n"] = len(dir_fingerprint(ANCH, max_files=200))
    out["sandbox_fingerprint_n"] = len(dir_fingerprint(SBX, max_files=800))
    save("_recon/b4b_recon_fingerprints.json", {
        "anchors": dir_fingerprint(ANCH, max_files=200),
        "sandbox": dir_fingerprint(SBX, max_files=800),
    })
    # 5) CDP：新建会话按钮探测（注入轮每轮新会话用）
    try:
        from test_reports.f13_b4_lib import cdp_eval_sync
        out["dom_probe"] = cdp_eval_sync(r"""(() => {
          const btns = [...document.querySelectorAll('button,[data-testid]')].map(b => ({
            tag: b.tagName, testid: b.getAttribute('data-testid') || '',
            aria: b.getAttribute('aria-label') || '',
            txt: (b.textContent || '').trim().slice(0, 24)}));
          const cand = btns.filter(b => /新建|新会话|new chat|New/i.test(b.txt + ' ' + b.aria + ' ' + b.testid));
          return {href: location.href, candidates: cand.slice(0, 10), total_btns: btns.length,
                  has_textarea: !!document.querySelector('textarea')};
        })()""")
    except Exception as e:
        out["dom_probe"] = {"err": str(e)[:200]}
    p = save("_recon/b4b_recon.json", out)
    print(json.dumps({k: v for k, v in out.items() if k != "core_sessions"}, ensure_ascii=False, default=str)[:900])
    print("core recent:", json.dumps(out.get("core_sessions", {}).get("recent", [])[-4:], ensure_ascii=False)[:500])
    print("->", p)


if __name__ == "__main__":
    main()
