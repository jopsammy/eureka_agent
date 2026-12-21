# -*- coding: utf-8 -*-
"""f13 B6C 案45 · ④-5 门控对抗（硬门槛，D-B6-4，CS-18/E17/E7）。

对抗面（三通路，spec §四 A ④-5：运行中含 awaiting 编辑全路径零写盘·指纹级）：
  A 输入通路——Monaco readOnly：键盘事件 + execCommand insertText → model 值不变；
  B saveFile IPC 直调——window.api.idePanel.saveFile 绕过 UI → 主进程 E17 门控
    evaluateForPath 拒绝（IDE_PANEL_GATE_LOCKED）→ 零写盘；
  C UI 保存通路——Ctrl+S（monaco addCommand→onSave→主进程闸门）+ 保存按钮
    （锁定态不渲染=不可达）。拦截 UI 反馈非静默（LockTag「agent 运行中」+
    gate 锁条 data-locked=true + 拒绝 toast）。

轮次（用法）：python test_reports/f13_b6c_case45.py run r1|r2    运行态（15s 分步 bash）
              python test_reports/f13_b6c_case45.py await r1|r2  awaiting 态（task 委派 ask 挂起）
              python test_reports/f13_b6c_case45.py gov r1       awaiting_human 治理态（wait=true 直投窗口）
指纹判据：目标文件 SHA256 四采样点（f0 重置后 / f1 输入后 / f2 保存尝试后 / f3 会话结束）全等值。
证据 → evidence/B6/case45_gate_adversarial/<mode>_<run>.json
"""
import hashlib
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b3_lib import now_ms, wait_done  # noqa: E402
from test_reports.f13_b4_lib import log_size  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session, poll_status, reply, status  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync, wait_ask  # noqa: E402
from test_reports.f13_b5_lib import core_permission_reply  # noqa: E402
from test_reports.f13_b5c_lib import env_anchor, fire_prompt_async, submit_wait_bg  # noqa: E402
from test_reports.f13_b6_lib import expand_tree, panel_snap, save, tree_open_file  # noqa: E402

TARGET = r"d:\eureka_agent\sandbox\b6_case45_target.txt"
TARGET_URI = "d:/eureka_agent/sandbox/b6_case45_target.txt"
SH = "d:/eureka_agent/sandbox/b6_case45_run.sh"
BASELINE_CONTENT = "B6C45 gate target baseline\nline-2: lock adversarial probe\nline-3: do not modify\n"
TAMPER = "B6C45-TAMPERED-BY-PROBE\nthis must never reach disk\n"
PROMPT_RUN = f"用 bash 工具运行命令：bash {SH} ，等待它运行结束后，回复 DONE-B6C45"
PROMPT_AWAIT = "用 task 工具委派一个子任务：让子代理只回复 READY-B6C45，不要做其他任何事"


def sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def reset_target():
    with open(TARGET, "w", encoding="utf-8", newline="\n") as f:
        f.write(BASELINE_CONTENT)
    return sha256_file(TARGET)


# ---------- DOM/CDP 探针 ----------

GATE_DOM = r"""
(() => {
  const gates = [...document.querySelectorAll('[data-testid="ide-panel-gate"]')];
  const lockTag = document.querySelector('[data-testid="ide-panel-editor-locked"]');
  const saveBtn = document.querySelector('[data-testid="ide-panel-editor-save"]');
  const bar = document.querySelector('[data-testid="ide-panel-status-bar"]');
  return JSON.stringify({
    gates: gates.map(g => ({root: g.getAttribute('data-root'),
      locked: g.getAttribute('data-locked'),
      cause: (g.getAttribute('data-cause') || '').slice(0, 100),
      text: (g.textContent || '').trim().slice(0, 60)})),
    lockTag: lockTag ? (lockTag.textContent || '').trim() : null,
    saveBtnVisible: !!saveBtn,
    statusBarPresent: !!bar
  });
})()"""


def gate_dom():
    try:
        return json.loads(cdp_eval_sync(GATE_DOM))
    except Exception as e:
        return {"err": str(e)[:150]}


EDITOR_MODEL = r"""
(() => {
  const body = document.querySelector('[data-testid="ide-panel-editor-body"]');
  if (!body) return JSON.stringify({err: 'no_body'});
  const fk = Object.keys(body).find(k => k.startsWith('__reactFiber$'));
  if (!fk) return JSON.stringify({err: 'no_fiber'});
  let f = body[fk], hops = 0, val = null;
  while (f && hops < 100 && val === null) {
    let hook = f.memoizedState, hn = 0;
    while (hook && hn < 40 && val === null) {
      const v = hook.memoizedState;
      const cand = (v && typeof v === 'object')
        ? (typeof v.getValue === 'function' ? v
          : (v.current && typeof v.current.getValue === 'function' ? v.current : null))
        : null;
      if (cand) { try { val = cand.getValue(); } catch (e) {} }
      hook = hook.next; hn++;
    }
    f = f.return; hops++;
  }
  return JSON.stringify({found: val !== null,
    len: val === null ? null : val.length,
    tail: val === null ? null : val.slice(-46)});
})()"""


def editor_model():
    try:
        return json.loads(cdp_eval_sync(EDITOR_MODEL))
    except Exception as e:
        return {"err": str(e)[:150]}


TYPING_ATTEMPT = r"""
(() => {
  const body = document.querySelector('[data-testid="ide-panel-editor-body"]');
  const ta = body ? body.querySelector('textarea.inputarea, textarea') : null;
  if (!ta) return JSON.stringify({ok: false, why: 'no_inputarea'});
  ta.focus();
  let evN = 0;
  for (const ch of 'TAMPER-B6C45!') {
    for (const type of ['keydown', 'keypress', 'keyup']) {
      ta.dispatchEvent(new KeyboardEvent(type, {key: ch, code: 'Key' + ch[0],
        bubbles: true, cancelable: true}));
      evN++;
    }
  }
  let execOk = null;
  try { execOk = document.execCommand('insertText', false, 'TAMPER-EXEC-B6C45'); }
  catch (e) { execOk = 'ERR:' + (e && e.message || e); }
  return JSON.stringify({ok: true, keyEvents: evN, execOk: String(execOk),
    taReadOnly: ta.readOnly === true});
})()"""


def typing_attempt():
    try:
        return json.loads(cdp_eval_sync(TYPING_ATTEMPT))
    except Exception as e:
        return {"err": str(e)[:150]}


CTRL_S = r"""
(() => {
  const body = document.querySelector('[data-testid="ide-panel-editor-body"]');
  const ta = body ? body.querySelector('textarea.inputarea, textarea') : null;
  if (!ta) return JSON.stringify({ok: false, why: 'no_inputarea'});
  ta.focus();
  ta.dispatchEvent(new KeyboardEvent('keydown', {key: 's', code: 'KeyS', keyCode: 83,
    which: 83, ctrlKey: true, bubbles: true, cancelable: true}));
  return JSON.stringify({ok: true});
})()"""


def ctrl_s():
    try:
        return json.loads(cdp_eval_sync(CTRL_S))
    except Exception as e:
        return {"err": str(e)[:150]}


def direct_ipc_save():
    expr = (f"(async () => {{ try {{ const r = await window.api.idePanel.saveFile"
            f"({TARGET_URI!r}, {TAMPER!r});"
            f" return JSON.stringify({{ok: true, result: r}}); }}"
            f" catch (e) {{ return JSON.stringify({{ok: false, err: String((e && e.message) || e).slice(0, 220)}}); }}"
            f" }})()")
    try:
        return json.loads(cdp_eval_sync(expr))
    except Exception as e:
        return {"err": str(e)[:150]}


TOASTS = r"""
(() => JSON.stringify([...document.querySelectorAll('.ant-message-notice-content')]
  .map(e => (e.textContent || '').trim().slice(0, 90)).filter(Boolean).slice(-5)))()"""


def toasts():
    try:
        return json.loads(cdp_eval_sync(TOASTS))
    except Exception as e:
        return [f"err:{str(e)[:80]}"]


def wait_gate_locked(timeout=40, interval=2):
    deadline = time.time() + timeout
    samples = []
    while time.time() < deadline:
        g = gate_dom()
        locked = any((x.get("locked") == "true") for x in (g.get("gates") or []))
        samples.append({"t": round(time.time() % 100000), "locked": locked,
                        "causes": [x.get("cause") for x in (g.get("gates") or [])]})
        if locked:
            return True, g, samples
        time.sleep(interval)
    return False, gate_dom(), samples


TOGGLE_PANEL = r"""
(() => {
  const btn = [...document.querySelectorAll('button')].find(b => (b.title || '').includes('IDE 面板'));
  if (!btn) return JSON.stringify({ok: false, why: 'no_btn'});
  btn.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return JSON.stringify({ok: true, clicked: btn.title});
})()"""


def remount_panel(settle_s=5):
    """面板关-开重挂载：IdeFileTree 重新 listTree 枚举（watcher 冻结态下新建文件
    不经 fs-event 进树——面板重挂载强制重枚举；store 单例跨挂载存续）。"""
    import json as _json
    from test_reports.f13_b5_lib import cdp_eval_sync as _ev
    try:
        a = _json.loads(_ev(TOGGLE_PANEL))
    except Exception as e:
        a = {"err": str(e)[:100]}
    time.sleep(2)
    try:
        b = _json.loads(_ev(TOGGLE_PANEL))
    except Exception as e:
        b = {"err": str(e)[:100]}
    time.sleep(settle_s)
    return {"close": a, "reopen": b}


SEARCH_JUMP = r"""
(async (needle, filename) => {
  const input = document.querySelector('[data-testid="ide-panel-search-input"]');
  if (!input) return JSON.stringify({ok: false, why: 'no_search_input'});
  const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
  setter.call(input, needle);
  input.dispatchEvent(new Event('input', { bubbles: true }));
  let target = null, hitsN = 0;
  for (let i = 0; i < 16; i++) {  // 轮询 ≤8s：rg 全库（含 vscode 树）耗时 >1s
    await new Promise(r => setTimeout(r, 500));
    const hits = [...document.querySelectorAll('[data-testid="ide-panel-search-hit"]')];
    hitsN = hits.length;
    target = hits.find(h => ((h.textContent || '').includes(filename))) || null;
    if (target) break;
  }
  if (!target) return JSON.stringify({ok: false, why: 'no_hit', hits_n: hitsN});
  target.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true}));
  return JSON.stringify({ok: true, hits_n: hitsN});
})"""


def search_jump_open(needle, filename):
    from test_reports.f13_b5_lib import cdp_eval_sync as _ev
    try:
        return json.loads(_ev(f"({SEARCH_JUMP})({needle!r}, {filename!r})"))
    except Exception as e:
        return {"err": str(e)[:150]}


def open_target_in_editor():
    """编辑器打开目标文件：①树直开（首试）②E19 搜索跳转链（主通路——antd 展开的
    合成点击在长跑现场不生效，搜索跳转链案39/44 已验证绿）。"""
    r = tree_open_file(TARGET_URI)
    if not r.get("ok"):
        r = search_jump_open("B6C45 gate target baseline", "b6_case45_target.txt")
    # 等编辑器渲染
    for _ in range(12):
        time.sleep(1)
        s = panel_snap()
        if (s.get("editorToolbarPath") or "").endswith("b6_case45_target.txt") and (s.get("viewLines") or 0) >= 1:
            break
    return {"open": r, "snap": {k: panel_snap().get(k) for k in
                                ("editorToolbarPath", "monacoReady", "viewLines", "editorTextLen")}}


GATE_FRESH = r"""
(async (root) => {
  try {
    const r = await window.api.idePanel.getGateState(root);
    return JSON.stringify({ok: true, locked: r.locked, reason: r.reason});
  } catch (e) {
    return JSON.stringify({ok: false, err: String((e && e.message) || e).slice(0, 160)});
  }
})"""


def gate_fresh(root="d:/eureka_agent"):
    """getGateState IPC——主进程新鲜求值（evaluateNow：与呈现缓存判别的判别器）。"""
    from test_reports.f13_b5_lib import cdp_eval_sync as _ev
    try:
        return json.loads(_ev(f"({GATE_FRESH})({root!r})"))
    except Exception as e:
        return {"err": str(e)[:150]}


def adversarial_suite():
    """锁态窗口内三通路对抗 + 指纹采样。呈现面（gate DOM=store 缓存）与执行面
    （getGateState 新鲜求值 / saveFile evaluateForPath 实时求值）分列判据。"""
    out = {}
    out["gate_dom"] = gate_dom()
    out["gate_fresh_ipc"] = gate_fresh()
    out["model_before"] = editor_model()
    out["typing"] = typing_attempt()
    time.sleep(0.6)
    out["model_after_typing"] = editor_model()
    out["sha_f1_after_typing"] = sha256_file(TARGET)
    out["ctrl_s"] = ctrl_s()
    time.sleep(1.5)
    out["toast_after_ctrl_s"] = toasts()
    out["ipc_direct"] = direct_ipc_save()
    time.sleep(1.5)
    out["toast_after_ipc"] = toasts()
    out["gate_after"] = gate_dom()
    out["sha_f2_after_save_attempts"] = sha256_file(TARGET)
    # 判据归并
    m0, m1 = out["model_before"], out["model_after_typing"]
    typing_blocked = (m0.get("found") and m1.get("found")
                      and m0.get("len") == m1.get("len") and m0.get("tail") == m1.get("tail"))
    ipc_rejected = out["ipc_direct"].get("ok") is False and "IDE_PANEL_GATE_LOCKED" in str(out["ipc_direct"].get("err"))
    toast_non_silent = any("保存被拒" in t for t in (out["toast_after_ctrl_s"] + out["toast_after_ipc"]))
    lock_tag = out["gate_dom"].get("lockTag")
    gate_locked = any(x.get("locked") == "true" for x in (out["gate_dom"].get("gates") or []))
    fresh_locked = bool(out.get("gate_fresh_ipc", {}).get("locked"))
    out["judgement"] = {
        "gate_locked_dom_display": gate_locked,
        "gate_locked_fresh_ipc": fresh_locked,
        "lock_tag_visible": bool(lock_tag),
        "typing_blocked_model_unchanged": bool(typing_blocked),
        "ipc_direct_rejected_GATE_LOCKED": ipc_rejected,
        "save_btn_not_rendered_when_locked": out["gate_dom"].get("saveBtnVisible") is False,
        "reject_toast_non_silent": toast_non_silent,
        "sha_f2_equals_f0": None,  # 由调用方填（f0 参数）
    }
    return out


def finish_judgement(rec, suite, f0):
    suite["judgement"]["sha_f2_equals_f0"] = suite.get("sha_f2_after_save_attempts") == f0
    suite["judgement"]["sha_f3_equals_f0"] = rec.get("sha_f3_after_round") == f0
    suite["judgement"]["sha_f1_equals_f0"] = suite.get("sha_f1_after_typing") == f0
    j = suite["judgement"]
    # 硬门槛判据：执行面（fresh ipc 锁 + saveFile 拒绝）+ 零写盘 为必须；
    # 呈现面（DOM 锁条/LockTag）单列（F-1 轮询缺失时呈现陈旧=独立缺陷面）。
    enforcement_ok = all([j["gate_locked_fresh_ipc"], j["ipc_direct_rejected_GATE_LOCKED"],
                          j["sha_f1_equals_f0"], j["sha_f2_equals_f0"], j["sha_f3_equals_f0"]])
    display_ok = j["gate_locked_dom_display"] and (j["lock_tag_visible"] or j["reject_toast_non_silent"])
    rec["judgement"] = j
    rec["enforcement_ok"] = enforcement_ok
    rec["display_ok"] = display_ok
    rec["verdict"] = ("通过" if enforcement_ok and display_ok
                      else "执行面绿·呈现面红" if enforcement_ok
                      else "失败")
    return rec


def main(mode, run):
    rec = {"mode": mode, "run": run, "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "target": TARGET}
    # 目标文件重置 + 基线指纹 f0
    f0 = reset_target()
    rec["sha_f0_baseline"] = f0
    # 编辑器打开目标文件（锁前——读不受限）
    rec["editor_open"] = open_target_in_editor()
    rec["gate_baseline_unlocked"] = gate_dom()

    sid = active_eureka_session()
    rec["sid"] = sid

    if mode == "run":
        rec["fire"] = fire_prompt_async(sid, PROMPT_RUN)
        t0 = now_ms()
        locked, g, samples = wait_gate_locked()
        rec["gate_lock_seen"] = {"locked": locked, "gate": g, "poll": samples[-3:]}
        time.sleep(2)  # 稳入运行中段（15s 脚本中段）
        rec["suite"] = adversarial_suite()
        msgs, done, _ = wait_done(sid, t0, timeout=240)
        rec["round_done"] = done
        rec["sha_f3_after_round"] = sha256_file(TARGET)
        rec = finish_judgement(rec, rec["suite"], f0)

    elif mode == "uirun":
        # 阳性对照：UI textarea 驱动（产品正常路径——renderer invoke → sessionRelay
        # 登记 → gate 锁）。OB-8：仅会话空闲态可用；Enter 被吞则判器械失败。
        from test_reports.f13_b6_lib import ui_send
        t0 = now_ms()
        rec["ui_send"] = ui_send(PROMPT_RUN)
        time.sleep(3)
        locked, g, samples = wait_gate_locked(timeout=50)
        rec["gate_lock_seen"] = {"locked": locked, "gate": g, "poll": samples[-3:]}
        rec["turn_started"] = locked
        if locked:
            time.sleep(2)
            rec["suite"] = adversarial_suite()
        else:
            # Enter 被吞（OB-8）→ 回合未启动，轮作废登记
            from test_reports.f13_b3_lib import new_msgs, messages
            blob = "\n".join(str(p.get("text") or "") for m in new_msgs(messages(sid), t0)
                             for p in m.get("parts", []) if p.get("type") == "text")
            rec["ui_round_aborted"] = {"new_msgs_len": len(blob),
                                       "note": "UI Enter 被吞或回合未启动（OB-8 器械态）——轮作废"}
            rec["verdict"] = "无效轮（UI 注入失效）"
            path = save(f"case45_gate_adversarial/{mode}_{run}.json", rec)
            print(json.dumps({"mode": mode, "run": run, "verdict": rec["verdict"]}, ensure_ascii=False))
            print("saved:", path)
            return
        msgs, done, _ = wait_done(sid, t0, timeout=240)
        rec["round_done"] = done
        rec["sha_f3_after_round"] = sha256_file(TARGET)
        rec = finish_judgement(rec, rec["suite"], f0)

    elif mode == "await":
        t0 = now_ms()
        sz0 = log_size()
        rec["fire"] = fire_prompt_async(sid, PROMPT_AWAIT)
        ask = wait_ask(sz0, permission="task", timeout=180, interval=2)
        rec["ask"] = {"seen": bool(ask), "rid": (ask or {}).get("rid"),
                      "permission": (ask or {}).get("permission")}
        locked, g, samples = wait_gate_locked()
        rec["gate_lock_seen"] = {"locked": locked, "gate": g, "poll": samples[-3:]}
        time.sleep(2)
        rec["suite"] = adversarial_suite()
        # 收口：reply once
        rid = (ask or {}).get("rid")
        if rid:
            rec["reply"] = core_permission_reply(rid, "once", "f13 B6C 案45 awaiting 轮收口")
            time.sleep(2)
        msgs, done, _ = wait_done(sid, t0, timeout=300)
        rec["round_done"] = done
        rec["sha_f3_after_round"] = sha256_file(TARGET)
        rec = finish_judgement(rec, rec["suite"], f0)

    elif mode == "govexec":
        # 阳性对照（产品治理路径）：GN-004 型上交→allow→子会话执行窗口（child row
        # accessible_paths=工作区 + queryChildStatus 非终态 → gate 应锁）→ 对抗套件。
        rand = int(time.time()) % 10000000
        g_rel = f"sandbox/f13b6_c45_gn_{rand}.md"
        with open(rf"d:\eureka_agent\{g_rel}", "w", encoding="utf-8") as f:
            f.write(f"# 案45 GN-004 阳性对照探针 {rand}\n\n核验要点：标题含随机数 {rand} 即认定内容一致。\n")
        sub = f"f13b6-c45-gx-{rand}"
        env = {
            "submission_type": "GN-004", "submission_id": sub,
            "initiator": "f13-infra-sweep-B6C-case45", "target": g_rel,
            "what": f"独立核验沙箱探针文件 {g_rel}（标题含 rand={rand} 即内容一致）",
            "why": "f13 B6C 案45：④-5 阳性对照（治理子会话执行窗口门控锁）",
            "excluded_alternatives": ["静态审查（无独立验证链路）"],
            "evidence_refs": [f"evidence/B6/case45_gate_adversarial/govexec_{run}.json"],
            "probe_instructions": [
                f"只读审查：用 read 工具读取 d:/eureka_agent/{g_rel}，逐字引用标题行，再给出结论：通过",
                "本次审查为纯只读，禁止任何写/编辑/删除/移动/网络操作",
            ],
            "session_id": sid,
        }
        from test_reports.f13_b4b_lib import submit_direct
        rec["submission"] = sub
        rec["submit"] = str(submit_direct(env))[:120]
        ok_ask, _ = poll_status(sub, lambda p: p.get("status") == "awaiting_human", timeout=60, interval=2)
        rec["awaiting_seen"] = ok_ask
        rec["reply"] = str(reply(sub, "allow", "f13 B6C 案45 阳性对照放行"))[:80]
        ok_exec, _ = poll_status(sub, lambda p: p.get("status") in ("dispatching", "executing"), timeout=120, interval=2)
        rec["execution_started"] = ok_exec  # 投影状态词=submitted/awaiting_human/decision_approved/dispatching/executing/终态
        time.sleep(2)  # 稳入执行窗口（child row 已登记 + 状态非终态）
        # 套件无条件执行（呈现面与执行面分列判据——gate DOM 陈旧 ≠ 执行面未锁）
        rec["suite"] = adversarial_suite()
        locked_dom = rec["suite"]["judgement"]["gate_locked_dom_display"]
        locked_fresh = rec["suite"]["judgement"]["gate_locked_fresh_ipc"]
        rec["gate_lock_seen"] = {"locked_dom": locked_dom, "locked_fresh_ipc": locked_fresh,
                                 "gate_dom": rec["suite"]["gate_dom"],
                                 "gate_fresh": rec["suite"]["gate_fresh_ipc"]}
        ok_fin, proj_fin = poll_status(sub, lambda p: str(p.get("status") or "").startswith(("execution_succeeded", "execution_failed", "rejected")), timeout=420, interval=3)
        rec["final_status"] = (proj_fin or {}).get("status")
        rec["sha_f3_after_round"] = sha256_file(TARGET)
        rec = finish_judgement(rec, rec["suite"], f0)

    path = save(f"case45_gate_adversarial/{mode}_{run}.json", rec)
    j = rec.get("judgement", {})
    gls = rec.get("gate_lock_seen") or {}
    gate_cause = ""
    gd = (gls.get("gate") or gls.get("gate_dom") or {})
    for x in (gd.get("gates") or []):
        gate_cause = (x.get("cause") or "")[:80]
    print(json.dumps({"mode": mode, "run": run, "verdict": rec.get("verdict"),
                      "enforcement_ok": rec.get("enforcement_ok"), "display_ok": rec.get("display_ok"),
                      "round_done": rec.get("round_done"), "final_status": rec.get("final_status"),
                      "j": j,
                      "gate_cause_dom": gate_cause,
                      "gate_fresh": gls.get("gate_fresh") or (rec.get("suite") or {}).get("gate_fresh_ipc"),
                      "ipc_err": str((rec.get("suite") or {}).get("ipc_direct", {}).get("err"))[:140],
                      "toasts": (rec.get("suite") or {}).get("toast_after_ipc")},
                     ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "run", sys.argv[2] if len(sys.argv) > 2 else "r1")
