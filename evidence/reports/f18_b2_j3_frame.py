# -*- coding: utf-8 -*-
"""F18 尾任务 · J3 帧级合成证据（CP-F18-3 补齐）：同帧截图 + DOM 机判一次性采集。
判据区分力 R1 已证 ×3（红先证豁免）；本 run = 证据补齐非新判据。
采集面：S_left 逐条(key+role+文本) / S_bar 计数 / 无重复 / deadBackInList / fold 可见 / 同帧截图。
"""
import asyncio
import base64
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "f16_live"))
sys.path.insert(0, os.path.join(HERE, "f16_live", "pw_probe"))

from e1_cdp_lib import connect_page  # noqa: E402
from f18_b2_lib import AssertLog  # noqa: E402
from f18_b2c_common import TARGET, LockTimeout, acquire_lock, ensure_target  # noqa: E402

J3_JS = r"""(() => {
  const sec = document.querySelector('[data-testid="delegated-section"]');
  if (!sec) return { found: false };
  const items = Array.from(sec.querySelectorAll('[data-delegation-key]'));
  const sLeft = items.map(e => ({ key: e.getAttribute('data-delegation-key'),
                                  role: e.getAttribute('data-delegation-role') || '',
                                  text: (e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 40) }));
  const keys = sLeft.map(x => x.key);
  const sBar = document.querySelectorAll('[data-delegated-running-item]').length;
  const deadBack = document.querySelectorAll('[data-delegation-role] [title="返回主会话"]').length;
  const anyBack = document.querySelectorAll('[title="返回主会话"]').length;
  const fold = sec.querySelector('[data-delegation-fold-key]');
  const fr = fold ? fold.getBoundingClientRect() : null;
  const last = items.length ? items[items.length - 1].getBoundingClientRect() : null;
  return { found: true, vh: innerHeight, sLeft, keys,
           sBar, deadBack, anyBack,
           fold: fold ? { text: (fold.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 30),
                          top: Math.round(fr.top), bottom: Math.round(fr.bottom),
                          visible: fr.top >= 0 && fr.bottom <= innerHeight } : null,
           lastItem: last ? { bottom: Math.round(last.bottom), visible: last.bottom <= innerHeight } : null };
})()"""

GET_ACTIVE = "(window.store.getState().runtime.chat.activeSessionIdMap[window.store.getState().runtime.chat.activeAgentId] || null)"


async def run():
    A = AssertLog()
    ev = {"case": "j3_frame", "target": TARGET, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        lock = await acquire_lock("f18_b2_j3_frame", 60, wait=50)
    except LockTimeout:
        ev["verdict"] = "当前不可判定（锁争用 >50s 第1轮）"
        with open(os.path.join(HERE, "f18_b2_j3_frame.json"), "w", encoding="utf-8") as f:
            json.dump(ev, f, ensure_ascii=False, indent=1)
        print(json.dumps(ev, ensure_ascii=False))
        return
    try:
        async with connect_page() as cdp:
            st0 = await ensure_target(cdp, fold_collapsed=True)
            A.check(bool(st0), "器械自检：目标委派区在场", f"items={st0 and st0.get('itemCount')}")
            if not st0:
                ev["verdict"] = "当前不可判定（目标未就位）"
                return
            A.check(await cdp.eval_js(GET_ACTIVE, timeout=10) == TARGET, "器械自检：active==TARGET")
            # ---- 前置：内列表滚至底（委派区完整可见态：末条 + fold 行在场可见）----
            SCROLL_BOTTOM = r"""(() => {
              const sec = document.querySelector('[data-testid="delegated-section"]');
              if (!sec) return -1;
              let list = null;
              for (const el of sec.querySelectorAll('div')) {
                if (el.scrollHeight > el.clientHeight + 10 && el.clientHeight > 30) { list = el; break; }
              }
              if (!list) return -1;
              list.scrollTop = list.scrollHeight;
              list.dispatchEvent(new Event('scroll', { bubbles: true }));
              return list.scrollTop;
            })()"""
            ev["scroll_bottom_st"] = await cdp.eval_js(SCROLL_BOTTOM, timeout=10)
            await asyncio.sleep(0.4)
            # ---- 同帧采集：DOM 机判 + 截图（同一持锁窗口，间隔 <1s）----
            dom = await cdp.eval_js(J3_JS, timeout=10)
            ev["dom_ts"] = time.strftime("%H:%M:%S") + ".%03d" % int((time.monotonic() % 1) * 1000)
            shot = await cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 70}, timeout=12)
            ev["shot_ts"] = time.strftime("%H:%M:%S") + ".%03d" % int((time.monotonic() % 1) * 1000)
            jpg = os.path.join(HERE, "f18_b2_j3_frame.jpg")
            with open(jpg, "wb") as f:
                f.write(base64.b64decode(shot["data"]))
            ev["shot"] = {"file": "f18_b2_j3_frame.jpg", "bytes": len(base64.b64decode(shot["data"]))}
            ev["dom"] = dom
            d = dom or {}
            s_left = d.get("sLeft") or []
            keys_arr = d.get("keys") or []
            dup = len(keys_arr) - len(set(keys_arr))
            ev["dup_keys_py"] = dup
            A.check(d.get("found") and len(s_left) > 0, "J3-DOM：S_left 非空", f"n={len(s_left)}")
            A.check(dup == 0, "J3-DOM：S_left 无重复 key（Python 端 set 复算）", f"dup={dup} n={len(keys_arr)}")
            A.check(d.get("deadBack", 1) == 0, "J3-DOM：deadBackInList=0", f"deadBack={d.get('deadBack')}")
            A.check(d.get("anyBack", 1) == 0, "J3-DOM：主会话态无返回按钮（anyBack=0）", f"anyBack={d.get('anyBack')}")
            # S_bar 如实登记（0 = 全收敛合法退化，非断言面）
            ev["s_bar"] = {"count": d.get("sBar"), "note": "0=全收敛合法退化（如实登记，非判据）"}
            fd = d.get("fold") or {}
            A.check(fd.get("visible") is True, "J3-帧：fold 行视口内可见", json.dumps(fd, ensure_ascii=False))
            A.check((d.get("lastItem") or {}).get("visible") is True, "J3-帧：末条视口内可见",
                    json.dumps(d.get("lastItem"), ensure_ascii=False))
            # 帧中条目可辨性：DOM 文本清单与条目数一致（截图文件 + 本清单对照面）
            ev["frame_crosscheck"] = {"dom_item_count": len(s_left),
                                      "dom_unique_keys": len(set(k["key"] for k in s_left)),
                                      "dom_texts": [x["text"] for x in s_left],
                                      "note": "截图 f18_b2_j3_frame.jpg 与 dom_texts 逐条对照（人类/审查可辨性复核面）"}
            A.check(len(set(x["key"] for x in s_left)) == len(s_left), "J3-对照：DOM 条目数与唯一 key 数一致")
            A.check(ev["shot"]["bytes"] > 10000, "J3-帧：截图非空（>10KB）", f"bytes={ev['shot']['bytes']}")
            ev["verdict"] = "绿（合成证据 = R1 DOM 机判 ×3 + 本帧证）" if A.all_ok else "红"
    except Exception as e:
        ev["verdict"] = f"当前不可判定（{type(e).__name__}: {str(e)[:150]}）"
    finally:
        await lock.__aexit__(None, None, None)
    ev["asserts"] = A.records
    out = os.path.join(HERE, "f18_b2_j3_frame.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(ev, f, ensure_ascii=False, indent=1)
    print(json.dumps({"verdict": ev.get("verdict"), "s_bar": ev.get("s_bar"),
                      "fold": (ev.get("dom") or {}).get("fold"),
                      "lastItem": (ev.get("dom") or {}).get("lastItem"),
                      "n_items": len((ev.get("dom") or {}).get("sLeft") or []),
                      "shot": ev.get("shot"), "dom_ts": ev.get("dom_ts"), "shot_ts": ev.get("shot_ts"),
                      "fail": [r for r in ev.get("asserts", []) if not r["ok"]]},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.exit(asyncio.run(asyncio.wait_for(run(), timeout=80)))
