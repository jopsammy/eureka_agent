# -*- coding: utf-8 -*-
"""f13 B7 案60 前置诊断 2：备忘暖化后外部 root gate 语义 + 面板开面后的 gate 行呈现
+ 外部路径 saveFile IPC 可写性（解锁态对照——多 root 判据设计有效性锚）。
"""
import hashlib
import json
import os
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b7_lib import save  # noqa: E402

GATE_FRESH = r"""
(async (root) => {
  try {
    const r = await window.api.idePanel.getGateState(root);
    return JSON.stringify({ok: true, locked: r.locked, reason: r.reason});
  } catch (e) {
    return JSON.stringify({ok: false, err: String((e && e.message) || e).slice(0, 180)});
  }
})"""


def gate_fresh(root):
    try:
        return json.loads(cdp_eval_sync(f"({GATE_FRESH})({root!r})"))
    except Exception as e:
        return {"err": str(e)[:150]}


def savefile_ipc(uri, content):
    expr = (f"(async () => {{ try {{ const r = await window.api.idePanel.saveFile"
            f"({uri!r}, {content!r});"
            f" return JSON.stringify({{ok: true, result: r}}); }}"
            f" catch (e) {{ return JSON.stringify({{ok: false, err: String((e && e.message) || e).slice(0, 220)}}); }}"
            f" }})()")
    try:
        return json.loads(cdp_eval_sync(expr))
    except Exception as e:
        return {"err": str(e)[:150]}


TOGGLE_PANEL = r"""
(() => {
  const btn = [...document.querySelectorAll('button')].find(b => (b.title || '').includes('IDE 面板'));
  if (!btn) return JSON.stringify({ok: false, why: 'no_btn'});
  btn.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return JSON.stringify({ok: true, clicked: btn.title});
})()"""


PANEL_DOM = r"""
(() => {
  const gates = [...document.querySelectorAll('[data-testid="ide-panel-gate"]')];
  return JSON.stringify({gateRows: gates.map(g => ({root: g.getAttribute('data-root'),
    locked: g.getAttribute('data-locked'), cause: (g.getAttribute('data-cause')||'').slice(0,80)})),
    statusBar: !!document.querySelector('[data-testid="ide-panel-status-bar"]')});
})()"""


def panel_dom():
    try:
        return json.loads(cdp_eval_sync(PANEL_DOM))
    except Exception as e:
        return {"err": str(e)[:120]}


def sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}

# 备忘暖化（2-3 次求值至稳定 unlocked——已登记收敛口径）
warm = []
for _ in range(4):
    g = gate_fresh("d:/eureka_agent")
    warm.append({"locked": g.get("locked"), "kind": (g.get("reason") or {}).get("kind")
                 if isinstance(g.get("reason"), dict) else g.get("reason")})
    if g.get("locked") is False:
        break
    time.sleep(1.5)
rec["warmup"] = warm

# 面板开面（watchRoot 接线 + gate DOM 行呈现）
try:
    rec["toggle"] = json.loads(cdp_eval_sync(TOGGLE_PANEL))
except Exception as e:
    rec["toggle"] = {"err": str(e)[:100]}
time.sleep(4)
rec["panel_dom_open"] = panel_dom()

# 外部 root gate 语义（暖化后）
rand = int(time.time()) % 10000000
ext_dir = os.path.join(os.environ.get("TEMP", r"C:\Users\jopsa\AppData\Local\Temp"),
                       f"f13_b7_c60_ext_{rand}")
os.makedirs(ext_dir, exist_ok=True)
ext_uri = ext_dir.replace("\\", "/")
rec["ext_root"] = ext_uri
rec["gate_fresh_ext_warm"] = [gate_fresh(ext_uri) for _ in range(2)]

# 外部路径 saveFile IPC（解锁态对照）
ext_file = os.path.join(ext_dir, "target.txt")
with open(ext_file, "w", encoding="utf-8", newline="\n") as f:
    f.write("ext baseline\n")
rec["ext_sha_f0"] = sha256_file(ext_file)
rec["ext_savefile_unlocked"] = savefile_ipc(ext_file.replace("\\", "/"),
                                            "ext written by probe (unlocked control)\n")
time.sleep(1)
rec["ext_sha_f1"] = sha256_file(ext_file)
with open(ext_file, "r", encoding="utf-8") as f:
    rec["ext_readback"] = f.read()

p = save("case60_x7_multiroot_lock/prediag2.json", rec)
print(json.dumps(rec, ensure_ascii=False, indent=1)[:2000])
print("saved:", p)
