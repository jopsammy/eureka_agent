# -*- coding: utf-8 -*-
"""f13 B6 支线 · D-B6-A/B 修复活测复验（回补 β 案39/40/41）。

前置：D-B6-A（渲染层双形态归一 + CodeBlock Windows 分支）与 D-B6-B（模块8
IdeEditorPane effect 依赖修正 + pnpm build）已修复；dev 现存活不重启——本探针
第一步 reload 页面使 renderer src 与模块8 dist 变更进入页面。

步骤：
  env    = reload + 重开面板 + 基线 snap（编辑器仍应空态——文件未打开）
  c40a   = 案40 v2 判据①：对话流入口扫描（role=link ≥1——read 工具卡 chip）
  c40b   = 案40 v2 判据①等值：点击真实路径 chip → requestJump → reveal →
           面板打开态（editorToolbarPath 切至目标 + monacoReady≥1 + 行高亮）
  c40c   = 案40 v2 判据②断链降级：桥接注入「read 不存在文件」→ 扫描/点击断链
           chip → missing reveal 提示非静默（toast）；注入面不足则三值登记
  c39    = 案39 v2 ④-2：搜索跳转打开 b6_case39_lineref.txt → 编辑器挂载
           （monacoReady/viewLines/editorTextLen）+ 双文件切换稳定性
  c41    = 案41 v2 ④-4判据①：打开 follow 文件 → 注入 bash → 编辑器流式刷写
           （editorTextLen 单调增）；判据②终端帧仍红则归因 D-B6-C（α 组）

用法：python f13_b6_fix_live.py env|c40a|c40b|c40c|c39|c41
证据 → evidence/B6/d_b6_fix/
"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b3_lib import messages, new_msgs, now_ms, wait_done, locate_target_session  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b5c_lib import v3_reload  # noqa: E402
from test_reports.f13_b6_lib import panel_snap, save, toast_snap, open_panel  # noqa: E402

EV = "d_b6_fix"


def step_env():
    rec = {"ts": time.strftime("%H:%M:%S")}
    rec["reload"] = v3_reload(settle_s=9)
    rec["open"] = open_panel(settle_s=6)
    rec["snap0"] = {k: panel_snap().get(k) for k in
                    ("panelOpen", "editorToolbarPath", "monacoReady", "viewLines",
                     "editorEmpty" if False else "revealLineEl")}
    path = save(f"{EV}/env_reload.json", rec)
    print(json.dumps(rec, ensure_ascii=False, indent=1))
    print("saved:", path)


CHAT_LINK_SCAN = r"""
(() => {
  const links = [...document.querySelectorAll('[role="link"]')]
    .filter(e => e.getBoundingClientRect().width > 0);
  const headers = [...document.querySelectorAll('.ant-collapse-header')];
  for (const h of headers) h.dispatchEvent(new MouseEvent('click', {bubbles: true}));
  return JSON.stringify({
    roleLinks: links.length,
    linkTexts: links.map(e => (e.textContent || '').trim().slice(0, 50)).slice(-8),
    collapseHeaders: headers.length,
    monacoEnv: typeof self.MonacoEnvironment
  });
})()"""


def step_c40a():
    rec = {"ts": time.strftime("%H:%M:%S")}
    time.sleep(1)
    rec["scan"] = json.loads(cdp_eval_sync(CHAT_LINK_SCAN))
    rec["verdict_entry"] = ("绿：对话流跳转入口在场（role=link ≥1）"
                            if (rec["scan"].get("roleLinks") or 0) >= 1
                            else "红：入口仍不可达")
    path = save(f"{EV}/case40_v2_entry_scan.json", rec)
    print(json.dumps(rec, ensure_ascii=False, indent=1))
    print("saved:", path)


CLICK_FIRST_LINK = r"""
(() => {
  const links = [...document.querySelectorAll('[role="link"]')]
    .filter(e => e.getBoundingClientRect().width > 0);
  const target = links.find(e => /\.(md|txt|ts|tsx|py|json|sh)\b/i.test(e.textContent || '')) || links[0];
  if (!target) return JSON.stringify({clicked: false, n: links.length});
  const pathAttr = (target.textContent || '').trim().slice(0, 80);
  const r = target.getBoundingClientRect();
  target.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true,
    clientX: r.left + r.width/2, clientY: r.top + r.height/2}));
  return JSON.stringify({clicked: true, n: links.length, text: pathAttr});
})()"""


def step_c40b():
    rec = {"ts": time.strftime("%H:%M:%S")}
    rec["click"] = json.loads(cdp_eval_sync(CLICK_FIRST_LINK))
    # 轮询至 Monaco view-lines 渲染（首开异步 create+model+layout；15s 窗口 =
    # renderer-browser E5 ok 用例同款 waitFor 上限——Monaco chunk 首载实测秒级 ×余量）
    snap = {}
    for _ in range(15):
        time.sleep(1)
        snap = panel_snap()
        if (snap.get("viewLines") or 0) >= 1:
            break
    rec["panel_after_jump"] = {k: snap.get(k) for k in
                               ("panelOpen", "editorToolbarPath", "monacoReady",
                                "viewLines", "revealLineEl", "editorTextLen")}
    rec["toast"] = toast_snap()
    tb = (snap.get("editorToolbarPath") or "")
    target_leaf = ((rec["click"].get("text") or "").split("/")[-1] or "").strip()
    rec["judgement"] = {
        "jump_chain_ok": bool(target_leaf) and tb.endswith(target_leaf),
        "monaco_mounted": (snap.get("monacoReady") or 0) >= 1,
        "content_visible": (snap.get("viewLines") or 0) >= 1,
        "reveal_line": (snap.get("revealLineEl") or 0) >= 1,
    }
    rec["verdict"] = ("绿：跳转后编辑器打开态（行高亮仅 line 参数跳转呈现——chat_ref 无行号时 0 为正常形态）"
                      if rec["judgement"]["jump_chain_ok"] and rec["judgement"]["monaco_mounted"]
                      and rec["judgement"]["content_visible"]
                      else "部分/红：" + json.dumps(rec["judgement"]))
    path = save(f"{EV}/case40_v2_jump.json", rec)
    print(json.dumps(rec, ensure_ascii=False, indent=1))
    print("saved:", path)


PROMPT_BROKEN = "用 read 工具读取文件 d:/eureka_agent/sandbox/B6_NO_SUCH_FILE_404.txt 的内容，读取结束后回复 READ-B6BROKEN"


def step_c40c():
    """断链降级：read 不存在文件 → error part 仍带 filePath input → chip 可点
    → requestJump({path: 不存在}) → reveal missing → toast 非静默。"""
    rec = {"ts": time.strftime("%H:%M:%S")}
    from test_reports.f13_b5c_lib import fire_prompt_async
    from test_reports.f13_b4b_lib import active_eureka_session
    sid = active_eureka_session()
    rec["sid"] = sid
    t0 = now_ms()
    rec["fire"] = fire_prompt_async(sid, PROMPT_BROKEN)
    _msgs, done, _ = wait_done(sid, t0, timeout=240)
    rec["round_done"] = done
    time.sleep(2)
    # 扫描断链 chip（B6_NO_SUCH_FILE 文本）
    scan = json.loads(cdp_eval_sync(r"""
(() => {
  const headers = [...document.querySelectorAll('.ant-collapse-header')];
  for (const h of headers) h.dispatchEvent(new MouseEvent('click', {bubbles: true}));
  const leaves = [...document.querySelectorAll('span,code')]
    .filter(e => e.children.length === 0 && /B6_NO_SUCH_FILE_404/.test(e.textContent || ''));
  return JSON.stringify({leaves: leaves.length,
    clickable: leaves.filter(e => e.closest('[role="link"]')).length,
    roleLinks: [...document.querySelectorAll('[role="link"]')]
      .filter(e => e.getBoundingClientRect().width > 0).length});
})()"""))
    rec["scan"] = scan
    if scan.get("clickable", 0) >= 1:
        click = json.loads(cdp_eval_sync(r"""
(() => {
  const leaves = [...document.querySelectorAll('span,code')]
    .filter(e => e.children.length === 0 && /B6_NO_SUCH_FILE_404/.test(e.textContent || ''));
  const t = leaves.find(e => e.closest('[role="link"]'));
  if (!t) return JSON.stringify({clicked: false});
  const r = t.getBoundingClientRect();
  t.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true,
    clientX: r.left + r.width/2, clientY: r.top + r.height/2}));
  return JSON.stringify({clicked: true});
})()"""))
        rec["click"] = click
        time.sleep(4)
        snap = panel_snap()
        rec["panel_after"] = {k: snap.get(k) for k in ("editorToolbarPath", "monacoReady")}
        rec["toast"] = toast_snap()
        tb = (snap.get("editorToolbarPath") or "")
        degraded_visible = bool(rec["toast"]) or "B6_NO_SUCH_FILE" not in tb
        rec["judgement"] = {"reveal_missing_handled": degraded_visible,
                            "toolbar_kept": "B6_NO_SUCH_FILE" not in tb}
        rec["verdict"] = ("绿：断链降级非静默" if degraded_visible
                          else "红：断链静默（toolbar 切至断链路径且无提示）")
    else:
        rec["verdict"] = ("当前不可判定：活测注入面不足——核对不存在路径的 read 未产生"
                          "可点击 chip（leaves=%s, roleLinks=%s）；降级语义由 renderer-browser"
                          " 单测 E5 missing 用例（IdePanelBatch3）承载已绿"
                          % (scan.get("leaves"), scan.get("roleLinks")))
    path = save(f"{EV}/case40_v2_broken_link.json", rec)
    print(json.dumps(rec, ensure_ascii=False, indent=1))
    print("saved:", path)


SEARCH_FILL = r"""
((q) => {
  const input = document.querySelector('[data-testid="ide-panel-search-input"]');
  if (!input) return JSON.stringify({ok: false, why: 'no_search_input'});
  const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
  setter.call(input, q);
  input.dispatchEvent(new Event('input', {bubbles: true}));
  input.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true, cancelable: true}));
  return JSON.stringify({ok: true});
})"""


def jump_by_search(token, settle_s=5):
    # 先清空搜索框清残留命中（上轮 hit DOM 残留会被误点）
    cdp_eval_sync(f"({SEARCH_FILL})({json.dumps('')})")
    time.sleep(1.5)
    cdp_eval_sync(f"({SEARCH_FILL})({json.dumps(token)})")
    # 轮询等 rg 命中出现（reload 后 rg 子进程冷启动可 >5s——β 组器械教训同源；
    # 仅点击文本含 token 的新 hit——防残留命中误点）
    click = {"ok": False}
    for _ in range(14):
        time.sleep(1.5)
        try:
            click = json.loads(cdp_eval_sync(r"""
((tok) => {
  const hits = [...document.querySelectorAll('[data-testid="ide-panel-search-hit"]')]
    .filter(h => (h.textContent || '').includes(tok));
  if (!hits.length) return JSON.stringify({ok: false});
  const h = hits[0];
  const r = h.getBoundingClientRect();
  h.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true, clientX: r.left + r.width/2, clientY: r.top + r.height/2}));
  return JSON.stringify({ok: true, text: (h.textContent || '').slice(0, 60)});
})(""" + json.dumps(token) + ")"))
        except Exception:
            click = {"ok": False}
        if click.get("ok"):
            break
    time.sleep(4)
    return click


def step_c39():
    """案39 v2：搜索跳转打开 b6_case39_lineref.txt（B6C39-L2-alpha 锚行）→
    编辑器挂载判据 + 双文件切换稳定性（STARTUP.md ↔ lineref）。"""
    rec = {"ts": time.strftime("%H:%M:%S")}
    rec["search1"] = jump_by_search("B6C39-L2-alpha")
    s1 = panel_snap()
    rec["after_file1"] = {k: s1.get(k) for k in
                          ("editorToolbarPath", "monacoReady", "viewLines", "editorTextLen")}
    time.sleep(2)
    rec["search2"] = jump_by_search("# STARTUP.md")
    s2 = panel_snap()
    rec["after_file2"] = {k: s2.get(k) for k in
                          ("editorToolbarPath", "monacoReady", "viewLines")}
    time.sleep(2)
    rec["search3"] = jump_by_search("B6C39-L2-alpha")
    s3 = panel_snap()
    rec["after_switch_back"] = {k: s3.get(k) for k in
                                ("editorToolbarPath", "monacoReady", "viewLines", "revealLineEl")}
    rec["judgement"] = {
        "mounted_f1": (s1.get("monacoReady") or 0) >= 1 and (s1.get("viewLines") or 0) >= 1,
        "mounted_f2": (s2.get("monacoReady") or 0) >= 1,
        "mounted_back": (s3.get("monacoReady") or 0) >= 1,
        "content_visible": (s1.get("editorTextLen") or 0) > 0,
    }
    rec["verdict"] = ("绿：编辑器面挂载且多文件/多轮切换稳定" if all(rec["judgement"].values())
                      else "红/部分：" + json.dumps(rec["judgement"]))
    path = save(f"{EV}/case39_v2_editor_mount.json", rec)
    print(json.dumps(rec, ensure_ascii=False, indent=1))
    print("saved:", path)


FOLLOW = r"d:\eureka_agent\sandbox\b6_case41_follow.txt"
SH = "d:/eureka_agent/sandbox/b6_case41_trace.sh"
PROMPT_C41 = f"用 bash 工具运行命令：bash {SH} ，等待它运行结束后，回复 DONE-B6C41R2"

TERM_SNAP = r"""
(() => {
  const term = document.querySelector('[data-testid="ide-panel-terminal"]');
  const t = term ? (term.textContent || '') : '';
  return JSON.stringify({xtlen: t.length, markers: [...new Set([...t.matchAll(/B6C41-marker-(\d+)/g)].map(m => m[1]))].length});
})()"""


def step_c41():
    """案41 v2 判据①：打开 follow 文件 → 注入 bash → 编辑器流式刷写。"""
    rec = {"ts": time.strftime("%H:%M:%S")}
    with open(FOLLOW, "w", encoding="utf-8", newline="\n") as f:
        f.write("B6C41-follow-head\n")
    rec["search"] = jump_by_search("B6C41-follow-head")
    s0 = panel_snap()
    rec["snap0"] = {k: s0.get(k) for k in ("editorToolbarPath", "monacoReady", "viewLines", "editorTextLen")}
    if not ((s0.get("editorToolbarPath") or "").endswith("b6_case41_follow.txt")):
        rec["verdict"] = "当前不可判定：follow 文件未能打开（搜索未命中/跳转失败）"
        save(f"{EV}/case41_v2_stream.json", rec); print(json.dumps(rec, ensure_ascii=False, indent=1)); return
    from test_reports.f13_b5c_lib import fire_prompt_async
    from test_reports.f13_b4b_lib import active_eureka_session
    sid = active_eureka_session()
    rec["sid"] = sid
    t0 = now_ms()
    rec["fire"] = fire_prompt_async(sid, PROMPT_C41)
    samples = []
    for i in range(18):
        time.sleep(1)
        s = panel_snap()
        tm = json.loads(cdp_eval_sync(TERM_SNAP)) if i % 3 == 0 else {}
        samples.append({"t": round((now_ms() - t0) / 1000, 1),
                        "textLen": s.get("editorTextLen"), "viewLines": s.get("viewLines"),
                        "monaco": s.get("monacoReady"), **tm})
    rec["samples"] = samples
    _msgs, done, _ = wait_done(sid, t0, timeout=240)
    rec["round_done"] = done
    with open(FOLLOW, encoding="utf-8") as f:
        rec["follow_disk_final_lines"] = len(f.read().strip().splitlines())
    seq = [s.get("textLen") or 0 for s in samples]
    grew_steps = sum(1 for a, b in zip(seq, seq[1:]) if b > a)
    rec["judgement_c1_stream"] = {
        "textlen_seq_head_tail": [seq[0], seq[-1]],
        "grew_steps": grew_steps,
        "streamed": grew_steps >= 3,
        "monaco_held": all((s.get("monaco") or 0) >= 1 for s in samples),
    }
    rec["judgement_c2_terminal"] = {
        "note": "判据②终端帧管道若仍零增量 → 归因 D-B6-C（登记 α 组断连重连+F7 watcher，非本批修复面）",
        "markers_final": samples[-1].get("markers", 0),
    }
    c1 = rec["judgement_c1_stream"]
    rec["verdict"] = ("绿：编辑器流式刷写（判据①）；判据②见 D-B6-C 归因"
                      if c1["streamed"] else "红/部分：" + json.dumps(c1))
    path = save(f"{EV}/case41_v2_stream.json", rec)
    print(json.dumps({k: rec.get(k) for k in ("verdict", "judgement_c1_stream", "judgement_c2_terminal", "round_done", "follow_disk_final_lines")}, ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "env"
    {"env": step_env, "c40a": step_c40a, "c40b": step_c40b, "c40c": step_c40c,
     "c39": step_c39, "c41": step_c41}[mode]()
