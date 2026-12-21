# -*- coding: utf-8 -*-
"""Generate R13.5 deliverables: summary/redfirst/report.md/report.html/decision.md/task_ledger.md."""
import json
import os
import time

R = r'D:\eureka_agent\test_reports\f34\r13_5'
A = json.load(open(os.path.join(R, 'analysis', 'r13_raw_identity.json'), encoding='utf-8'))
W = json.load(open(os.path.join(R, 'wiring_audit.json'), encoding='utf-8'))
on, off = A['arms']['on'], A['arms']['off']

rows = {
    'A_main': {'on': 117.9, 'off': 105.9},
    'f2s': {'on': 2.4, 'off': 2.1},
    's2st': {'on': 0.3, 'off': 0.4},
    's2c': {'on': 110.5, 'off': 108.0},
    'c2u': {'on': 22.5, 'off': 28.9},
    'B_render': {'on': 303.1, 'off': 150.4},
    'D_total': {'on': 439.6, 'off': 263.8},
}

summary = {
    'campaign': 'R13.5',
    'generated_at': time.strftime('%Y-%m-%d %H:%M:%S'),
    'gate': {
        'id': 'A0-wiring',
        'verdict': W['verdict'],
        'checks': W['checks'],
        'independent_audit': {'agent': 'ses_e2ddb89eaffeMLn8tH0GIKvtZM', 'verdict': 'WIRING_FAIL', 'confidence': 0.97},
    },
    'outcome': 'WIRING_FAIL',
    'performance_arms': 'SKIPPED(WIRING_FAIL) per R13_5_GUIDE §5/§9',
    'questions': {
        'Q1_f701_wired': 'NO — W-A..W-E all false; 0 runtime references; old kernel 4096 in path',
        'Q2_a_main_moved': 'NOT_TESTABLE — no new-kernel arm; R13 A_main 117.9 is old kernel; F701 A_main_kernel 31.5 has different semantics (not mixed)',
        'Q3_170ms_unattributed': 'FALSIFIED AS A SEGMENT — per-sample identity exact (ON 21/21, OFF 22/22, max err 0.0); ON p50 B_render 303.1 vs sum-of-segment-p50 135.7 (diff 167.4) is a p50-mixing artifact; slow cluster = commit→DOM',
        'Q4_d_commit_composition': 'LOCATION 110.5 (ON) / 108.0 (OFF), stable fast/slow; composition (React render/commit/DOM/layout/styled/dev) UNDECIDABLE (Profiler/feature-off arms skipped)',
        'Q5_d_dom_slow_cluster': 'LOCATION nailed: slow samples commit→DOM 273.1 (ON) / 268.6 (OFF) vs fast 18.8/26.9; cause (post-commit streaming/second commit/observer/paint/GC) UNDECIDABLE (trace/quiescent arms skipped)',
        'Q6_h8': 'H8-direct FALSIFIED for the 170ms (frame→store 2.4/2.1ms, flat fast/slow); H8-indirect UNDECIDABLE (new-kernel A/B not runnable)',
    },
    'old_kernel_r13_reanalysis': {
        'source': 'R13 existing raw (old kernel 4096); read-only; not a new arm',
        'identity': {'on_n': on['identity_n'], 'on_max_abs_err': on['identity_max_abs_err'],
                     'off_n': off['identity_n'], 'off_max_abs_err': off['identity_max_abs_err']},
        'on': {'n': on['n'], 'p50_B_render': on['p50_of_B_render'], 'sum_segment_p50s': on['sum_of_segment_p50s'],
               'fast': on['fast'], 'slow': on['slow']},
        'off': {'n': off['n'], 'p50_B_render': off['p50_of_B_render'], 'sum_segment_p50s': off['sum_of_segment_p50s'],
                'fast': off['fast'], 'slow': off['slow']},
    },
    'hypotheses': {
        'H7': 'CONFIRMED (new kernel not in path; A_main is old kernel)',
        'H4': 'PARTIAL (p50-additivity artifact identified; per-sample identity exact; R13 AB switch defect already known)',
        'H1': 'FALSIFIED for the 170ms (frame→store ~2ms, flat fast/slow)',
        'H8': 'direct FALSIFIED for the 170ms; indirect UNDECIDABLE (no new-kernel arm)',
        'H2': 'LOCATION store→commit ~110ms; composition UNDECIDABLE (not run)',
        'H10': 'UNDECIDABLE (feature-off not run)',
        'H3': 'LOCATION commit→DOM slow cluster ~270ms; cause UNDECIDABLE (not run)',
        'H9': 'UNDECIDABLE (trace/rAF/GC not run)',
        'H5': 'NOT_RUN (no clean ON/OFF same-sample; no new-kernel arm)',
        'H6': 'NOT_RUN (dev vs production not run)',
    },
    'unattributed_ms_per_sample_max': 0.0,
    'p50_gap_artifact_ms': {'on': round((on['p50_of_B_render'] or 0) - (on['sum_of_segment_p50s'] or 0), 1),
                            'off': round((off['p50_of_B_render'] or 0) - (off['sum_of_segment_p50s'] or 0), 1)},
    'r14_decision': 'FIX WIRING FIRST (see decision.md); renderer optimization deferred; post-wiring target = commit→DOM slow cluster',
    'environment': {'shared_kernel': {'port': 4096, 'pid': 29028}, 'shared_bridge': {'port': 8770, 'pid': 17960},
                    'human_cherry': 23333, 'dev_started': False, 'cleanup_needed': False},
}
json.dump(summary, open(os.path.join(R, 'summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

redfirst = {
    'campaign': 'R13.5',
    'wiring_checker': W['red_green'],
    'independent_audit': {'task_id': 'ses_e2ddb89eaffeMLn8tH0GIKvtZM',
                          'red_A': 'no prokaryon listener found on live process table (AssertionError)',
                          'red_B': 'zero runtime prokaryon references in U0/cherry-main (AssertionError)',
                          'green_fixture': 'synthetic owner table + u0_client hit => PASS (checker non-tautological)',
                          'verdict': 'WIRING_FAIL'},
    'measurement_oracle': {
        'red': 'missing frame_emit => A_main must be AssertionError (R13 harness red_first, pre-existing)',
        'green': 'all-field sample => identity abs_err 0.0 (R13 live)',
        'note': 'R13.5 did not run new live arms; the R13 red-first is referenced, not re-executed.',
    },
}
json.dump(redfirst, open(os.path.join(R, 'redfirst.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

ledger_md = f"""# R13.5 因果账本（decision.md）

> **判定：`WIRING_FAIL`**（A0-wiring 硬门失败）。按 `R13_5_GUIDE` §5/§9：**停止，不跑阶段 1–4 性能臂**。
> 本账本的实测值来自 **R13 已有 raw（旧核 4096）** 的只读再分析，标注为 `R13-raw(old)`；**不是** R13.5 新核新数据。

## 1. 因果账本

| 段 | 实测 p50/p95（R13-raw(old)；ON n=21 / OFF n=22） | 归属假设 | 证据（trace/mark/log/identity） | 置信 | R14 动作 |
|---|---:|---|---|---|---|
| A_main | ON 117.9 / OFF 105.9（快 110.2 / 慢 121.5） | H7；H8 | R13 harness `KERNEL=http://127.0.0.1:4096`、`KDB=opencode-dev.db`；F701 未接线（W-A..E 全 false） | 高（值是旧核）；**新核转移不可判定** | **先修 F701 接线**；不在 renderer 上找 A_main |
| frame→store | ON 2.4 / OFF 2.1（慢样本 1.9 / 1.7） | H1；H8-direct | 逐样本恒等式 + 段中位数 | 高 | 不是 170ms 的归属；H8-direct 对 170ms 不成立 |
| store→commit | ON 110.5 / OFF 108.0（慢样本 109.2 / 99.4） | H2/H6/H10 | 快/慢样本几乎相同 | 高（位置）；**构成 UNDECIDABLE** | 接线后做 Profiler/feature-off |
| commit→DOM | ON 22.5 / OFF 28.9；**慢样本 273.1 / 268.6** | H3/H9/H4 | 慢簇完全落在 c2u；快样本 18.8/26.9 | 高（位置）；**原因 UNDECIDABLE** | 接线后做 trace/quiescent/observer/二次 commit |
| **“170ms 未归属”** | ON p50 B_render 303.1 − 段 p50 和 135.7 = **167.4**；OFF 11.0 | 测量伪影 | **逐样本恒等式成立：ON 21/21、OFF 22/22，max abs err 0.0** | 高 | **无此段**；禁止再用 p50 相加分解 |

> 关键：`B_render = frame→store + store→commit + commit→DOM` 逐样本严格成立。p50 的 167.4ms 差是**双峰分布下“和的 p50 ≠ p50 的和”**；真正的额外时间在慢样本的 `commit→DOM ≈270ms`。

## 2. H1–H10 判定

| ID | 判定 | 证据 |
|---|---|---|
| H7（接线/A_main） | **CONFIRMED（WIRING_FAIL）** | W-A..W-E 全 false；0 运行期引用；旧核 4096；F701 README「核侧仅登记未联调」「不宣称可替代旧核」「V6 未裁」 |
| H4（测量/配对/时钟/切臂） | **PARTIAL** | p50 相加伪影已证；R13 AB 切臂 STALL 已知；新核臂未跑，frame id/clock 未复测 |
| H1（frame→store/IPC/SSE） | **FALSIFIED（对 170ms）** | frame→store ~2ms，且慢/快样本相同 |
| H8（旧核队列/帧突发） | **direct FALSIFIED（对 170ms）；indirect UNDECIDABLE** | 旧核排队直接段在 A_main；frame→store 不随慢模式变；新核 A/B 未跑 |
| H2（React commit/DOM/layout） | **位置成立、构成 UNDECIDABLE** | store→commit 稳定 ~110ms；未跑 Profiler/feature-off |
| H10（labels/rails/camera） | **UNDECIDABLE** | feature-off 臂未跑 |
| H3（post-commit/二次 commit/observer） | **位置成立、原因 UNDECIDABLE** | 慢簇 = commit→DOM ~270ms；未跑 trace/quiescent |
| H9（rAF/GC/paint） | **UNDECIDABLE** | 未跑 trace/periodogram |
| H5（N++ 副作用） | **NOT_RUN** | 无干净 ON/OFF 同样本；无新核臂 |
| H6（dev build/Profiler） | **NOT_RUN** | dev vs production 未跑 |

## 3. R14 决策

**主决策：R14 先修 F701 接线，不优化 renderer。** 最小接线清单（独立复核叶确认）：
1. 起 prokaryon 服务（`server.py --port 23336`），`/session` 可读、有真实 DB；
2. **健康语义对齐**：U0/guardian 探 `/api/health`，prokaryon 只有 `/healthz` → 需补 `/api/health` 或后端切换探针（否则指过去也会回退 4096）；
3. 显式 kernel backend/base URL 配置 + flag 读回；lease 解析不得被 hard canonical 4096 压住；
4. lease/guardian 支持 prokaryon 作为 kernel owner；
5. 补 `gosec-permission-reply` / `gosec-question-reply` 两点（prokaryon 无实现）；
6. compat 事件/frame 兼容层（当前 proposal-only）；
7. 会话映射/DB 对账（cherry agents.db ↔ prokaryon truth DB）；
8. F34 器械支持新核 base/DB + **独立 `A_main_kernel`**（不与 F34 `A_main` 混）。

**备选（接线完成后）**：R14 的第二目标 = **commit→DOM 慢簇**（位置已锁定 ~270ms），用 trace/CPU profile/quiescent/observer 审计区分 post-commit 流式、二次 commit、observer 延迟、paint/GC。

**不做什么**：不在 R13.5 数据上做 renderer 优化；不用 p50 相加分解；不把 N++/旧核数据当新核收益。

## 4. 未归属

- 逐样本未归属：**0.0ms**（ON 21/21、OFF 22/22 恒等式成立）。
- 新核 A_main/B_render：**UNDECIDABLE**（未接线，性能臂未跑）。
- `store→commit` 内部构成、`commit→DOM` 慢簇原因：**UNDECIDABLE**（需 R14 臂）。
"""
open(os.path.join(R, 'decision.md'), 'w', encoding='utf-8').write(ledger_md)

report_md = f"""# R13.5 报告（一次过诊断 campaign）

> **结论：`WIRING_FAIL`**。A0-wiring 硬门失败，按 guide 停止性能臂。
> 实测值均来自 R13 已有 raw（旧核 4096）的只读再分析，标注 `R13-raw(old)`；R13.5 新核新数据 **未取得**。

## 1. A0-wiring

| 断言 | 结果 | 证据 |
|---|---|---|
| W-A 新核在运行 | **FAIL** | 无 prokaryon 监听/进程；仅 4096 opencode、8770 bridge、23333 Cherry |
| W-B F34 路径使用新核 | **FAIL** | U0/cherry-main/F34 harness 运行期引用 **0**；渲染层 31 命中全为设置页/i18n |
| W-C 旧核不在路径 | **FAIL** | R13 `KERNEL=4096`、`KDB=opencode-dev.db`；lease/guardian 固定 opencode.exe |
| W-D flag 读回 | **FAIL** | 全仓无 prokaryon/kernel-backend flag；端点 hard canonical 4096 |
| W-E A_main 分离 | **FAIL** | R13 `A_main` 来自旧核；F701 `A_main_kernel` 31.5 为不同语义，未混 |

独立复核叶（`ses_e2ddb89eaffeMLn8tH0GIKvtZM`）对抗性搜索后同判 **WIRING_FAIL（置信 0.97）**，并补出结构性阻塞：U0 探 `/api/health`，prokaryon 仅 `/healthz`；两点 kernel-side reply 未实现；compat 全 proposal。

## 2. 六问回答

1. **F701 是否接线**：**否**（W-A..W-E 全 false）。
2. **A_main 是否移动**：**不可判定**（无新核臂）；R13 A_main 117.9 = 旧核；F701 `A_main_kernel` 31.5 不可混算。
3. **170ms 未归属**：**不存在该段**。逐样本 `B_render = frame→store + store→commit + commit→DOM` 严格成立（ON 21/21、OFF 22/22，max err 0.0）；ON p50 303.1 − 段 p50 和 135.7 = 167.4 是 **p50 相加伪影**；慢样本的真实额外在 `commit→DOM ≈270ms`。
4. **D_commit 构成**：位置 ON 110.5 / OFF 108.0，快慢样本几乎不变；构成 **UNDECIDABLE**（Profiler/feature-off 未跑）。
5. **D_DOM 慢簇**：位置锁定——慢样本 `commit→DOM` 273.1/268.6 vs 快 18.8/26.9；原因 **UNDECIDABLE**（trace/quiescent/observer 未跑）。
6. **H8**：direct 对 170ms **不成立**（frame→store ~2ms 且不随慢模式变）；indirect **UNDECIDABLE**（无新核 A/B）。

## 3. 因果账本（摘要）

| 段 | ON p50 / OFF p50（R13-raw(old)） | 归属 | 置信 | R14 |
|---|---:|---|---|---|
| A_main | 117.9 / 105.9 | H7（旧核） | 高（值）/ 新核不可判定 | 修接线 |
| frame→store | 2.4 / 2.1 | H1/H8-direct 否定 | 高 | — |
| store→commit | 110.5 / 108.0 | H2 位置；构成未定 | 高/部分 | 接线后 Profiler |
| commit→DOM | 22.5 / 28.9；慢 273.1/268.6 | H3/H9 位置；原因未定 | 高/部分 | 接线后 trace |
| 170ms 伪影 | 167.4（ON p50 差） | 测量伪影 | 高 | 禁止 p50 相加 |

完整版：`decision.md §1`。

## 4. 证据与红先证

- `wiring_audit.json` / `raw/wiring/wiring_evidence.txt`：端口/进程/代码/清单原文。
- 红先证：真实审计 → `AssertionError`（红侧成立）；合成 fixture（prokaryon 端点 + u0_client 命中）→ PASS（判据非恒真）。独立复核叶另有红 A/B + 绿 fixture。
- R13-raw 恒等式：`analysis/r13_raw_identity.json`（ON 21/21、OFF 22/22，max err 0.0）。

## 5. 停止与残余

- 性能臂（A0-static/A1/A2/B-old/B-new/B-new-nplus/feature-off/周期审计）**全部 SKIPPED(WIRING_FAIL)**，未启动 dev、未产生新 live。
- 残余：F701 接线 9 项（见 decision.md §3）；commit→DOM 慢簇原因；store→commit 构成。
- **不自批闭合**：交 GN-004 独立复核。
"""
open(os.path.join(R, 'report.md'), 'w', encoding='utf-8').write(report_md)

# HTML (self-contained; inline SVG not needed, tables only + wiring summary)
rows_tbl = ''.join(
    f"<tr><td>{k}</td><td>{v['on']}</td><td>{v['off']}</td></tr>" for k, v in rows.items())
checks_tbl = ''.join(f"<tr><td>{k}</td><td>{'PASS' if v else 'FAIL'}</td></tr>" for k, v in W['checks'].items())
slow = on['slow']
fast = on['fast']
html_doc = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>R13.5 因果诊断报告</title>
<style>body{{font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;margin:0;background:#f7fafc;color:#1a202c;line-height:1.6}}
.wrap{{max-width:1120px;margin:0 auto;padding:26px 20px 60px}}h1{{font-size:25px;margin:0 0 6px}}
h2{{font-size:18px;margin:28px 0 10px;border-left:5px solid #2b6cb0;padding-left:10px}}
.banner{{background:#fff5f5;border:1px solid #feb2b2;border-radius:8px;padding:14px 16px;margin:18px 0}}
.banner b{{color:#c53030}}table{{border-collapse:collapse;width:100%;background:#fff;font-size:12.5px;margin:8px 0}}
th,td{{border:1px solid #e2e8f0;padding:5px 7px;text-align:left}}th{{background:#edf2f7}}
code{{background:#edf2f7;padding:1px 4px;border-radius:3px}}.small{{font-size:12px;color:#4a5568}}
.tag{{display:inline-block;padding:1px 7px;border-radius:10px;color:#fff;font-size:11.5px}}.bad{{background:#c53030}}.ok{{background:#2f855a}}.unk{{background:#b7791f}}</style></head><body><div class="wrap">
<h1>F34 R13.5 · 一次过因果诊断</h1>
<div class="small">生成 {time.strftime('%Y-%m-%d %H:%M:%S')} · N++/旧核 R13 数据的只读再分析 + F701 接线审计</div>
<div class="banner"><b>判定：WIRING_FAIL。</b>A0-wiring 硬门失败（W-A…W-E 全 FAIL）⇒ 按 guide §5/§9 停止，性能臂 SKIPPED。<br>
<b>170ms「未归属」= 测量伪影</b>：逐样本 <code>B_render = frame→store + store→commit + commit→DOM</code> 严格成立（ON 21/21、OFF 22/22，max err 0.0）；真正的额外在慢样本 <b>commit→DOM {slow['D_DOM']}ms</b>。<br>
<b>A_main 未转移</b>：R13 A_main 117.9 属旧核 4096；F701 <code>A_main_kernel</code> 31.5 为不同语义，未混算。</div>
<h2>0. A0-wiring（硬门）</h2><table><tr><th>断言</th><th>结果</th></tr>{checks_tbl}</table>
<div class="small">独立复核叶 <code>ses_e2ddb89eaffeMLn8tH0GIKvtZM</code>：对抗性搜索后同判 WIRING_FAIL（置信 0.97）；补充：U0 探 <code>/api/health</code>，prokaryon 仅 <code>/healthz</code>；两点 kernel-side reply 未实现；compat 全 proposal。</div>
<h2>1. 七/段指标（R13-raw(old)；ON n=21 / OFF n=22）</h2><table><tr><th>段</th><th>ON p50</th><th>OFF p50</th></tr>{rows_tbl}</table>
<div class="small">ON 快/慢（D_DOM≤200/&gt;200）：快 n={fast['n']} D_total {fast['D_total']} / B {fast['B_render']} / c2u {fast['c2u']}；慢 n={slow['n']} D_total {slow['D_total']} / B {slow['B_render']} / c2u {slow['D_DOM']}。<br>
ON p50 B_render {on['p50_of_B_render']} − 段 p50 和 {on['sum_of_segment_p50s']} = {round(on['p50_of_B_render']-on['sum_of_segment_p50s'],1)}（伪影，不是段）。</div>
<h2>2. 假设判定</h2><table><tr><th>ID</th><th>判定</th><th>证据</th></tr>
<tr><td>H7</td><td><span class="tag ok">CONFIRMED</span></td><td>新核 0 运行期引用；旧核 4096；F701「核侧仅登记未联调」「不宣称可替代旧核」「V6 未裁」</td></tr>
<tr><td>H4</td><td><span class="tag unk">PARTIAL</span></td><td>p50 伪影已证；AB 切臂 STALL 已知；新核臂未跑</td></tr>
<tr><td>H1</td><td><span class="tag bad">FALSIFIED(170ms)</span></td><td>frame→store 2.4/2.1ms，慢样本 1.9/1.7</td></tr>
<tr><td>H8</td><td><span class="tag bad">direct FALSIFIED</span> / <span class="tag unk">indirect UNDECIDABLE</span></td><td>旧核直接段在 A_main；frame→store 不随慢模式变；新核 A/B 未跑</td></tr>
<tr><td>H2/H10</td><td><span class="tag unk">位置成立/构成 UNDECIDABLE</span></td><td>store→commit 110.5/108.0 稳定；Profiler/feature-off 未跑</td></tr>
<tr><td>H3/H9</td><td><span class="tag unk">位置成立/原因 UNDECIDABLE</span></td><td>慢簇 = c2u 273.1/268.6；trace/quiescent 未跑</td></tr>
<tr><td>H5/H6</td><td><span class="tag bad">NOT_RUN</span></td><td>无干净 ON/OFF 同样本；dev/prod 未跑</td></tr></table>
<h2>3. R14 决策</h2>
<ul><li><b>先修 F701 接线</b>（9 项，见 <code>decision.md §3</code>）：起服务、<code>/api/health</code> 对齐、显式 backend/flag、lease/guardian、两点 reply、compat、映射、F34 器械双指标。</li>
<li><b>接线后第二目标</b>：commit→DOM 慢簇（位置已锁定 ~270ms），trace/quiescent/observer/二次 commit 归因。</li>
<li><b>不做</b>：普通 renderer 微优化；p50 相加分解；把旧核/N++ 数据当新核收益。</li></ul>
<h2>4. 证据</h2><ul><li><code>wiring_audit.json</code>、<code>raw/wiring/wiring_evidence.txt</code>、<code>analysis/r13_raw_identity.json</code></li>
<li><code>redfirst.json</code>（真实审计红 + 合成 fixture 绿）；<code>summary.json</code>；<code>decision.md</code></li>
<li>未启动 dev、未跑新 live、未改产品/冻结区；性能臂 SKIPPED。</li></ul>
<div class="small">自包含；无外链。不自批闭合，交 GN-004 独立复核。</div>
</div></body></html>"""
open(os.path.join(R, 'report.html'), 'w', encoding='utf-8').write(html_doc)

ledger = f"""# R13.5 task ledger

| 节点 | task_id | 角色 | 状态 | wall |
|---|---|---|---|---|
| R13.5 group lead | 主线程（非 subagent） | 中层/收口 | 执行段完成（WIRING_FAIL） | ~35min |
| 独立接线复核叶 | `ses_e2ddb89eaffeMLn8tH0GIKvtZM` | 叶（对抗复核） | 完成（WIRING_FAIL，置信 0.97） | ~13min |

- 未向下再委派其他节点。
- 所有结论：`WIRING_FAIL`；未自批闭合；GN-004 待发起。
"""
open(os.path.join(R, 'task_ledger.md'), 'w', encoding='utf-8').write(ledger)
print('wrote summary/redfirst/decision/report/task_ledger')
