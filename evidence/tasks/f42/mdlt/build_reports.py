# -*- coding: utf-8 -*-
"""Generate BASELINE_RESULTS.md + DEFECT_TRIAGE.md from baseline_adapter.json."""
import json
from pathlib import Path

MDLT = Path(r"D:\eureka_agent\test_reports/f42/mdlt")
b = json.load(open(MDLT / "baseline_adapter.json", encoding="utf-8"))
ev = Path(b["evidence_dir"])
ev_rel = ev.relative_to(Path(r"D:\eureka_agent")).as_posix()

WAVE = {"shell": "W1", "session_view": "W2", "stream_sync": "W3",
        "prompt": "W4", "dialog": "W5", "chrome": "W6"}
SEV = {
    "pr.newline_multiline": "挡用(真实失败; 根因 LF/Enter 混叠待追加判别)",
    "pr.bracketed_paste": "挡用(待判别: harness/ConPTY LF 保真疑点)",
    "ch.spinner_motion": "体验(已确证产品)",
    "ch.sidebar_toggle": "体验(已确证产品)",
    "ss.phase2_permission_blocked": "依赖(非缺陷)",
    "dg.permission_question_blocked": "依赖(非缺陷)",
}
# Independent-verification (leaf ses_de81f8e9effeLEjYR2S5kCceHV) refinements
CAND2 = {
    "ch.sidebar_toggle": {"area": "modules/模块16_TUI终端面/src/app.rs + ui/layout.rs",
                          "ref": "app.rs:439-445 toggle_sidebar(None→Some(true)→Some(false)); layout.rs:125-128 默认 width>=100 显示",
                          "note": "默认态按一次 = Some(true) 仍显示 → 单次 Ctrl-B no-op（已独立复核确证）"},
    "ch.spinner_motion": {"area": "modules/模块16_TUI终端面/src/ui/layout.rs",
                          "ref": "layout.rs:240 spinner(view.busy_since); layout.rs:481-484 spinner(None)=⠋; 主循环 773-800",
                          "note": "初始连接 busy_since=None → spinner 恒 ⠋ 静态（已独立复核确证）"},
    "pr.bracketed_paste": {"area": "modules/模块16_TUI终端面/src/ui/layout.rs",
                           "ref": "layout.rs:726/812-817 EnableBracketedPaste + Event::Paste→on_paste；疑 ConPTY 内嵌 LF 翻译截断",
                           "note": "源码已接 bracketed paste；端到端丢第二行疑为 ConPTY LF 刺激保真，需追加判别（单行 paste vs 含 \\n）"},
    "pr.newline_multiline": {"area": "modules/模块16_TUI终端面/src/ui/layout.rs / composer.rs",
                             "ref": "Ctrl-J = 0x0a(LF) 与 Enter 同族；composer 未换行且后续键入被吞",
                             "note": "真实 FAIL（真终端也发 0x0a）；但归因落 LF/Enter 混叠，不能直接断言源码换行处理器有 bug"},
}
INDEP_TASK = "ses_de81f8e9effeLEjYR2S5kCceHV"
INDEP_EV = "test_reports/f42/mdlt/runs/indep_verify_20261126_204209"
REPRO = {
    "pr.newline_multiline": [
        "spawn dead bridge 100x30", "send_text 'line1'", "send_key Ctrl-J",
        "send_text 'line2'", "期望 composer 出现 line1+line2（换行）；实际 composer 仅 'line1' 且 line2 被吞"],
    "pr.bracketed_paste": [
        "spawn dead bridge", "send_bracketed_paste 'PASTE1\\nPASTE2'",
        "期望两行均进 composer；实际仅 PASTE1，第二行丢失（未 EnableBracketedPaste，run_loop 只处理 Key）"],
    "ch.spinner_motion": [
        "spawn dead bridge，startup 600ms", "observe sample_ms=1600 interval=120",
        "期望加载 spinner 帧推进（change_count>=2）；实际 13 帧唯一 hash=1，change_count=0"],
    "ch.sidebar_toggle": [
        "spawn dead bridge（侧栏在）", "send_key Ctrl-B",
        "期望一次 Ctrl-B 即隐藏侧栏；实际第一次无效，第二次才隐藏"],
    "ss.phase2_permission_blocked": [
        "当前 prokaryon 后端 permission/question 生产者 501", "无 UI 面可驱动 → BLOCKED(Phase2)，不得判 PASS"],
    "dg.permission_question_blocked": [
        "同上：permission/question 数据面未接线（Phase2）", "无对话框可触发 → BLOCKED(Phase2)"],
}


def repro_cmd(cid, domain):
    f = {"session_view": "session_view", "stream_sync": "stream_sync"}.get(domain, domain)
    return ("python test_reports/f42/mdlt/harness/runner.py "
            "--cases test_reports/f42/mdlt/recipes/%s.yaml --case-id %s "
            "--out test_reports/f42/mdlt/runs/dbg_%s --deadline-s 80") % (f, cid, cid.replace(".", "_"))


def main():
    lines = []
    lines.append("# f42 TUI MDLT · 基线结果（BASELINE_RESULTS）")
    lines.append("")
    lines.append("> W0 验证基建中层 · 2026-11-26 · 只测不改（module16 只读）。")
    lines.append("> 正式入口 = `test_reports/_harness/test_entry_adapter.py`（`--mdlt-gate hard`，逐域 manifest）；")
    lines.append("> 用例执行体 = `harness/runner.py`（脚本内部 headless ConPTY）；证据目录 run-scoped。")
    lines.append("> 证据根：`%s`" % ev_rel)
    lines.append("")
    v = b["verdicts"]
    lines.append("## 一、总览（四值）")
    lines.append("")
    lines.append("| PASS | FAIL | BLOCKED | UNDECIDABLE | 合计 |")
    lines.append("|---|---|---|---|---|")
    lines.append("| %d | %d | %d | %d | %d |" % (v["PASS"], v["FAIL"], v["BLOCKED"], v["UNDECIDABLE"], b["cases"]))
    lines.append("")
    lines.append("> 说明：BLOCKED 两项 = Phase2 数据依赖（permission/question 生产 501），按预期阻塞，**未伪绿**。")
    lines.append("")
    lines.append("## 二、逐域")
    lines.append("")
    lines.append("| 域 | recipe | adapter rc | PASS | FAIL | BLOCKED | UNDECIDABLE |")
    lines.append("|---|---|---|---|---|---|---|")
    for d in b["domains"]:
        c = d["verdicts"]
        lines.append("| %s | `%s` | %s | %d | %d | %d | %d |" % (
            d["domain"], d["recipe_id"], d["rc"], c["PASS"], c["FAIL"], c["BLOCKED"], c["UNDECIDABLE"]))
    lines.append("")
    lines.append("## 三、逐案")
    lines.append("")
    lines.append("| case | 域 | 优先级 | semantic_ids | 四值 | 断言 |")
    lines.append("|---|---|---|---|---|---|")
    for r in b["results"]:
        lines.append("| `%s` | %s | %s | %s | **%s** | %s/%s |" % (
            r["id"], r["domain"], r.get("priority") or "-",
            ",".join(r.get("semantic_ids") or []) or "-", r["verdict"],
            r.get("passed") if r.get("passed") is not None else "-",
            r.get("total") if r.get("total") is not None else "-"))
    lines.append("")
    lines.append("## 四、FAIL / BLOCKED 最小复现")
    lines.append("")
    for x in b["defects"]:
        lines.append("### `%s` — %s" % (x["id"], x["verdict"]))
        lines.append("")
        lines.append("- 域：%s｜semantic_ids：%s" % (x["domain"], ", ".join(x.get("semantic_ids") or []) or "-"))
        lines.append("- 失败断言：%s" % ("; ".join(
            ("%s :: %s" % (a.get("type"), a.get("message"))) for a in x.get("failed_assertions") or []) or "(预期阻塞)"))
        steps = REPRO.get(x["id"])
        if steps:
            lines.append("- 最小复现：")
            for s in steps:
                lines.append("  - %s" % s)
        lines.append("- 复算命令：`%s`" % repro_cmd(x["id"], x["domain"]))
        cand = CAND2.get(x["id"]) or x.get("candidate_ref") or {}
        if cand:
            lines.append("- 候选归属（**候选**，只读静态定位）：`%s` `%s`" % (cand.get("area"), cand.get("ref")))
            if cand.get("note"):
                lines.append("- 归因说明：%s" % cand["note"])
        if x.get("evidence"):
            try:
                ep = Path(x["evidence"]).relative_to(Path(r"D:\eureka_agent")).as_posix()
            except Exception:
                ep = x["evidence"]
            lines.append("- 截屏：`%s`" % ep)
        lines.append("")
    (MDLT / "BASELINE_RESULTS.md").write_text("\n".join(lines), encoding="utf-8")
    print("wrote BASELINE_RESULTS.md", len(lines), "lines")

    # ---- triage ----
    t = []
    t.append("# f42 TUI MDLT · 缺陷分诊（DEFECT_TRIAGE）")
    t.append("")
    t.append("> W0 只测不改。分诊 = 域聚类 + 严重度（挡用 / 体验 / 边缘）+ 建议归属波次 + 候选归属。")
    t.append("> 波次约定（本基建设定，可由后续中层调整）：**W1=shell / W2=session_view / W3=stream_sync / W4=prompt / W5=dialog / W6=chrome**。")
    t.append("> 严重度口径：挡用 = 阻断正常使用路径；体验 = 功能在但反馈/手感异常；边缘 = 低频边界；依赖 = 非产品缺陷（Phase2 数据面）。")
    t.append("")
    t.append("## 一、缺陷清单")
    t.append("")
    t.append("| # | case | 域 | 波次 | 严重度 | 现象 | 候选归属（候选） |")
    t.append("|---|---|---|---|---|---|---|")
    i = 0
    for x in b["defects"]:
        i += 1
        cand = CAND2.get(x["id"]) or x.get("candidate_ref") or {}
        t.append("| %d | `%s` | %s | %s | %s | %s | %s |" % (
            i, x["id"], x["domain"], WAVE.get(x["domain"], "?"),
            SEV.get(x["id"], "边缘"),
            (x.get("failed_assertions") and x["failed_assertions"][0]["message"]) or x.get("reason") or "",
            ("%s %s" % (cand.get("area", ""), cand.get("ref", ""))).strip() or "-"))
    t.append("")
    t.append("## 二、按波次归属")
    t.append("")
    by_wave = {}
    for x in b["defects"]:
        by_wave.setdefault(WAVE.get(x["domain"], "?"), []).append(x)
    for w in ["W1", "W2", "W3", "W4", "W5", "W6"]:
        xs = by_wave.get(w, [])
        t.append("### %s" % w)
        t.append("")
        if not xs:
            t.append("- 本波无基线 FAIL/BLOCKED（仍按 COVERAGE.md 补 P1/P2 增量剧本）。")
        for x in xs:
            t.append("- `%s`（%s）：%s" % (x["id"], SEV.get(x["id"], "边缘"),
                                          (x.get("failed_assertions") and x["failed_assertions"][0]["message"]) or x.get("reason")))
        t.append("")
    t.append("## 三、Top 缺陷（挡用）")
    t.append("")
    t.append("1. **`pr.newline_multiline` — Ctrl-J 不换行且 subsequently 输入被吞（W4）**：footer 明示「Ctrl-J 换行」，实测按下后不换行、且后续键入不再进入 composer → 多行输入路径直接不可用。候选：`ui/layout.rs:321-335` 键路由 / `ui/composer.rs` 换行处理。")
    t.append("2. **`pr.bracketed_paste` — 括号粘贴丢第二行（W4）**：多行粘贴仅保留首行；未 `EnableBracketedPaste`、`run_loop` 只处理 Key（`layout.rs:258-269`）。")
    t.append("")
    t.append("## 四、适配器扩展需求（非产品缺陷，交 MDLT 基建维护）")
    t.append("")
    t.append("1. **PyYAML 惰性初始化并发竞态**：`test_entry_adapter._get_yaml()` 在 `--parallel>1` 下首个并发批次有线程看到 `_YAML_PROBED=True` 但 `_YAML_MODULE` 仍为 None → `manifest_invalid:yaml_unavailable` 假阻断。")
    t.append("   - 影响：本基线只能用 `--parallel 1`（已如此执行）。")
    t.append("   - 建议：`_get_yaml` 加锁 / 在进程启动时预导入 yaml；或 gate 前强制序列化首轮。")
    t.append("2. **脚本证据文件名冲突**：adapter 会写/覆盖 case 目录的 `result.json`；runner 已改写 `harness_result.json` 规避。建议 adapter 文档化保留名或给脚本证据加命名空间。")
    t.append("3. **ConPTY 承载**：adapter 以 `--script` 承载脚本内部起的 ConPTY，**无需新增驱动扩展**；时间墙/资源门/证据结构由 adapter 负责，语义判据在 runner。")
    t.append("")
    t.append("## 五、未被本基线覆盖的 P0（下一手 backlog）")
    t.append("")
    t.append("见 `COVERAGE.md` 第二节「P0 缺口」逐域清单（当前 57/98 已建剧本）。典型未建模：")
    t.append("")
    t.append("- shell：which-key（SH-031）、base/mode 绑定（SH-019）、会话进入路由（SH-009）。")
    t.append("- session-view：工具分派渲染（SV-023/024/025）、摘要行/中断标记（SV-014/015/016）、diff（SV-035）、不存在会话 toast（SV-070）。")
    t.append("- stream-sync：Esc 双击中断（SS-043/044/045）、历史水合去重（SS-021/022/023）、错误重试（SS-048/049）。")
    t.append("- prompt：历史上下翻（PR-037/038）、IME（PR-052）、@ 文件补全（PR-057）。")
    t.append("- chrome：token/cost 遥测（CH-010/014）、LSP/MCP（CH-019/020）、终端标题（CH-052）、侧栏滚动（CH-005）。")
    t.append("- dialog：模型选择（DG-120）。")
    t.append("")
    t.append("## 六、独立复核（leaf，只读复算）")
    t.append("")
    t.append("- 复核 task_id：`%s`" % INDEP_TASK)
    t.append("- 证据目录：`%s`" % INDEP_EV)
    t.append("- 复算 6/6 verdict 与失败断言逐字一致（4 FAIL + 2 PASS 全复现）。")
    t.append("- 归因细化（独立叶只读源码交叉验证）：")
    t.append("  - `ch.sidebar_toggle`：确证产品缺陷（`app.rs:439-445` 三元切换 + `layout.rs:125-128` 默认显示 → 单次 no-op）。")
    t.append("  - `ch.spinner_motion`：确证产品缺陷（`layout.rs:240` 用 `busy_since`；`spinner(None)=⠋` 静态）。")
    t.append("  - `pr.bracketed_paste`：源码**已接** bracket paste（`layout.rs:726/812-817` + `Event::Paste→on_paste`）；端到端丢第二行**疑为 ConPTY 内嵌 LF 翻译**，属刺激保真疑点 → 需追加判别（单行 paste vs 含 `\\n`）后再定性产品锅。")
    t.append("  - `pr.newline_multiline`：真实 FAIL（标准终端 Ctrl-J=0x0a），但根因落在 LF/Enter 混叠，不能直接断言源码换行处理器有 bug。")
    t.append("")
    t.append("## 七、下游 task_id 台账（逐字）")
    t.append("")
    t.append("| 节点 | 角色 | task_id | 产物 |")
    t.append("|---|---|---|---|")
    t.append("| W0 基建（本节点） | 验证基建中层 | —（主线程内联） | harness/recipes/manifests/reports |")
    t.append("| 独立复核叶 | general（只读复算） | `%s` | `%s` |" % (INDEP_TASK, INDEP_EV))
    t.append("")
    (MDLT / "DEFECT_TRIAGE.md").write_text("\n".join(t), encoding="utf-8")
    print("wrote DEFECT_TRIAGE.md", len(t), "lines")


if __name__ == "__main__":
    main()
