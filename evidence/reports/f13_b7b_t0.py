# -*- coding: utf-8 -*-
"""f13 B7 案组B t0 预检（X-2/X-7 前置）：四端口 + 核 health + CDP 暖 relay
（D-B6-G 纪律）+ UI active 主会话/badge/store 基线 + 案60 前置勘察——
外部 root（%TEMP% 受控目录）gate fresh 语义与 saveFile IPC 可写性预检
（多 root 锁独立性判据的设计有效性锚）。
"""
import json
import os
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b6a_lib import ports_green  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b5c_lib import awaiting_dom, badge_n, u6store  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session  # noqa: E402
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


rec = {}
rec["ts"] = time.strftime("%Y-%m-%d %H:%M:%S")
rec["ports"] = ports_green()

# CDP 暖 relay：导航 #/agents（触发 UI invoke → SessionRelay 登记，D-B6-G）
try:
    rec["cdp_nav"] = cdp_eval_sync("location.hash = '#/agents'; 'navB_ok'")
except Exception as e:
    rec["cdp_nav"] = f"ERR {str(e)[:120]}"
time.sleep(2)

rec["active_eureka_session"] = active_eureka_session()
st = u6store()
rec["u6store"] = st
d = awaiting_dom()
rec["badge"] = badge_n(d)
rec["dom0"] = {k: bool(d.get(k)) for k in ("awaitingBar", "adjudCenter", "elsewhereBanner")}

# 案60 前置勘察：外部 root gate fresh 语义（%TEMP% 受控新目录）
rand = int(time.time()) % 10000000
ext_dir = os.path.join(os.environ.get("TEMP", r"C:\Users\jopsa\AppData\Local\Temp"),
                       f"f13_b7_c60_ext_{rand}")
os.makedirs(ext_dir, exist_ok=True)
ext_uri = ext_dir.replace("\\", "/")
rec["ext_root"] = ext_uri
rec["gate_fresh_workspace"] = gate_fresh("d:/eureka_agent")
rec["gate_fresh_ext"] = gate_fresh(ext_uri)

p = save("t0_env_casegroupB/t0.json", rec)
print(json.dumps({k: rec.get(k) for k in
                  ("ports", "cdp_nav", "active_eureka_session", "badge", "ext_root")},
                 ensure_ascii=False, indent=1))
print("u6store:", json.dumps(rec["u6store"], ensure_ascii=False)[:300])
print("gate_fresh_workspace:", json.dumps(rec["gate_fresh_workspace"], ensure_ascii=False)[:300])
print("gate_fresh_ext:", json.dumps(rec["gate_fresh_ext"], ensure_ascii=False)[:300])
print("saved:", p)
