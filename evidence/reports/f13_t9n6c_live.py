# -*- coding: utf-8 -*-
"""T9-N6c：真活测——修复后真实回合是否使 blackbox turnTrace 非空（V1 等价信号派生）。

- 前置：module10 dist 已 rebuild；cherry main 需重载新码（否则 turnTrace 仍空 → 报需重启）。
- 产出：evidence/T9N/e29/beta/t9n6c_turn_trace_live.json
"""
import json
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"d:\eureka_agent\test_reports")
from f13_t9n_e29b_cdp import ev  # noqa: E402

EVID = r"d:\eureka_agent\evidence\T9N\e29\beta"

SEND_JS = r"""((msg) => {
  const shell = document.querySelector('[data-testid=agent-session-inputbar-shell]');
  if (!shell) return { ok: false, why: 'no shell' };
  const ta = shell.querySelector('textarea');
  if (!ta) return { ok: false, why: 'no textarea' };
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, msg);
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  return { ok: true, step: 'typed' };
})"""

SEND_CLICK_JS = r"""(() => {
  const shell = document.querySelector('[data-testid=agent-session-inputbar-shell]');
  const ta = shell && shell.querySelector('textarea');
  if (!ta) return { ok: false, why: 'no ta' };
  const kd = new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true, cancelable: true });
  ta.dispatchEvent(kd);
  return { ok: true, at: Date.now(), via: 'enter' };
})()"""

SNAP_JS = r"""(async () => {
  const bb = (window.api || {}).blackbox;
  if (!bb || !bb.getSnapshot) return { err: 'no blackbox api' };
  const r = await bb.getSnapshot();
  const s = r.snapshot;
  return { seqCursor: s.eventTail.seqCursor, n: s.eventTail.events.length,
           turnTrace_count: s.turnTrace ? s.turnTrace.turns.length : null,
           turnTrace: s.turnTrace ? s.turnTrace.turns.slice(-4) : null,
           last: (s.eventTail.events || []).slice(-6).map(e => e.type + '|' + (e.summary || '').slice(0, 44)) };
})()"""

MSG = "请只回复四个字：派生自检。不要调用任何工具，不要做其他事。"


def main():
    out = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    out["before"] = ev(SNAP_JS, timeout=60)
    typed = ev(SEND_JS + "(" + json.dumps(MSG) + ")", timeout=60)
    time.sleep(1.2)
    sent = ev(SEND_CLICK_JS, timeout=60)
    out["typed"], out["sent"] = typed, sent
    print("typed=", typed, "sent=", sent)
    deadline = time.time() + 60
    last = None
    while time.time() < deadline:
        time.sleep(4)
        try:
            last = ev(SNAP_JS, timeout=60)
        except Exception as exc:  # noqa: BLE001
            out.setdefault("errs", []).append(str(exc)[:120])
            continue
        if last and last.get("turnTrace_count", 0) and last["turnTrace_count"] > 0:
            break
    out["after"] = last
    with open(EVID + r"\t9n6c_turn_trace_live.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps({"before_tt": (out["before"] or {}).get("turnTrace_count"),
                      "after_tt": (last or {}).get("turnTrace_count"),
                      "turnTrace": (last or {}).get("turnTrace")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
