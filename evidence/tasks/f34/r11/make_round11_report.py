# -*- coding: utf-8 -*-
"""Generate self-contained F02_TERMINATION_REPORT_ROUND11.html (live results, no external links)."""
import json
import os
import time

R11 = r'D:\eureka_agent\test_reports\f34\r11'
OUT = r'D:\eureka_agent\test_reports\f34\f02_report\F02_TERMINATION_REPORT_ROUND11.html'
S = json.load(open(os.path.join(R11, 'stats_round11.json'), encoding='utf-8'))
SC = json.load(open(os.path.join(R11, 'selfcheck_round11.json'), encoding='utf-8'))
TIERS = ['single', 'tool-in-flight', 'chain', 'parent', 'deep', 'multi-session', 'long-tail']
TIER_CN = {'single': 'single', 'tool-in-flight': 'tool-in-flight', 'chain': 'chain', 'parent': 'parent',
           'deep': 'deep', 'multi-session': 'multi-session', 'long-tail': 'long-tail'}


def bar(v, maxv, color='#2b6cb0'):
    w = 0 if not maxv else max(0, min(100, v / maxv * 100))
    return ('<div style="background:#edf2f7;border-radius:3px;height:13px;width:280px;display:inline-block;vertical-align:middle">'
            f'<div style="background:{color};height:13px;border-radius:3px;width:{w:.1f}%"></div></div>')


def fmt(v, nd=1):
    return '—' if v is None else ('%%.%df' % nd) % v


rows = ''
for t in TIERS:
    v = S['tiers'][t]
    dt = v['D_total_click']
    p50 = dt['p50']
    cls = 'ok' if (p50 or 999) < 300 else 'unk'
    rows += (f"<tr><td>{t}</td><td>{dt['n']}</td><td>{fmt(p50)}</td><td>{fmt(dt['p95'])}</td>"
             f"<td>{fmt(v['A_main']['p50'])}</td><td>{fmt(v['B_render']['p50'])}</td>"
             f"<td>{fmt(v['frame_to_stream']['p50'])}</td><td>{fmt(v['stream_to_store']['p50'])}</td>"
             f"<td>{fmt(v['store_to_commit']['p50'])}</td><td>{fmt(v['commit_to_ui']['p50'])}</td>"
             f"<td><span class='tag {cls}'>{'&lt;300' if cls == 'ok' else '未达'}</span></td></tr>")

single = S['tiers']['single']
segs = [('帧→renderer', single['frame_to_stream']['p50'], '#2b6cb0'),
        ('stream→store', single['stream_to_store']['p50'], '#2b6cb0'),
        ('store→commit', single['store_to_commit']['p50'], '#c05621'),
        ('commit→DOM', single['commit_to_ui']['p50'], '#2b6cb0')]
maxseg = max(x[1] or 0 for x in segs)
seg_rows = ''.join(f"<tr><td>{n}</td><td>{fmt(v)}</td><td>{bar(v or 0, maxseg, c)}</td>"
                   f"<td>{(v or 0) / (single['B_render']['p50'] or 1) * 100:.1f}%</td></tr>" for n, v, c in segs)
sub_rows = ''.join(
    f"<tr><td>{n}</td><td>{fmt(single[k]['p50'])}</td><td>{fmt(single[k]['p95'])}</td></tr>"
    for n, k in [('调度等待（store_post→render_start）', 'render_wait'),
                 ('render 体（render_start→render_end）', 'render_body'),
                 ('子组件 render+commit（render_end→layout effect）', 'render_commit')])

ab = S['ab']
p = ab['paired']
pair_rows = ''.join(
    f"<tr><td>#{x['pair']}</td><td>{fmt(x['on'])}</td><td>{fmt(x['off'])}</td>"
    f"<td>{x['delta_on_minus_off']:+.1f}</td></tr>" for x in p['pairs'])

selfcheck_rows = ''.join(
    f"<tr><td>{t}</td><td>{SC[t]['samples']}</td><td>{SC[t]['ok']}</td><td>{SC[t]['frame_emit']}</td>"
    f"<td>{SC[t]['render_start']}</td><td>{SC[t]['commit']}</td><td>{SC[t]['dom_hits']}</td>"
    f"<td>{SC[t]['identity_ok']}</td></tr>" for t in TIERS)

html_doc = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>F02 终止链 · 第十一轮（R11）B_render 收口 · live 报告</title>
<style>
 body{{font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;margin:0;background:#f7fafc;color:#1a202c;line-height:1.6}}
 .wrap{{max-width:1160px;margin:0 auto;padding:26px 20px 60px}}
 h1{{font-size:26px;margin:0 0 6px}} h2{{font-size:19px;margin:32px 0 10px;border-left:5px solid #2b6cb0;padding-left:10px}}
 .sub{{color:#4a5568;font-size:13px}}
 .banner{{background:#fffaf0;border:1px solid #f6ad55;border-radius:8px;padding:14px 16px;margin:18px 0}}
 .banner b{{color:#c05621}}
 table{{border-collapse:collapse;width:100%;background:#fff;font-size:12.5px;margin:8px 0 4px}}
 th,td{{border:1px solid #e2e8f0;padding:5px 7px;text-align:left}} th{{background:#edf2f7}}
 .tag{{display:inline-block;padding:1px 7px;border-radius:10px;font-size:11.5px;color:#fff}}
 .ok{{background:#2f855a}} .bad{{background:#c53030}} .unk{{background:#b7791f}}
 code{{background:#edf2f7;padding:1px 4px;border-radius:3px;font-size:12px}}
 ul{{margin:6px 0 6px 22px;padding:0}} li{{margin:3px 0}}
 .small{{font-size:12px;color:#4a5568}}
</style></head><body><div class="wrap">
<h1>F02 终止链 · 第十一轮（R11）<span class="small">B_render 收口 + 7 tier 整体重跑</span></h1>
<div class="sub">生成时间 {time.strftime('%Y-%m-%d %H:%M:%S')} · 支线 f34 · 人类口径：<b>&lt;300ms 为通过</b> · 未达不得宣称闭合</div>

<div class="banner">
<b>结论：&lt;300ms 未达。</b>single p50 <b>{fmt(single['D_total_click']['p50'])}ms</b>（缺 {fmt(single['D_total_click']['p50'] - 300)}ms）；7 tier 全部 n≥20（共 {sum(S['counts'].values())} 有效样本）。<br>
<b>A/B（入口窄化 P5）：无净收益</b>（ON p50 {fmt(ab['on']['D_total_click']['p50'])} / OFF {fmt(ab['off']['D_total_click']['p50'])}；7 对均值差 {p['mean_delta']:+.1f}ms，t={p['t']:.2f}，wins {p['wins_on']}:{p['wins_off']}）⇒ <b>ROLLBACK</b>，生产默认保持 OFF（未启用）。<br>
<b>B_render 主导项已重定位：</b>{fmt(single['store_to_commit']['p50'])}ms 的 <code>store→commit</code> 中，<b>面板宿主 render 体仅 {fmt(single['render_body']['p50'])}ms</b>，<b>子组件 render+commit 占 {fmt(single['render_commit']['p50'])}ms</b>。<br>
<b>f34 完全闭合：未宣称</b>（GN-004 独立审查仍待发起/不可用）。
</div>

<h2>0. 三值速览</h2>
<table>
<tr><th>项</th><th>四值</th><th>依据</th></tr>
<tr><td>&lt;300ms（single p50 点击→UI）</td><td><span class="tag unk">未达</span></td><td>p50 {fmt(single['D_total_click']['p50'])}ms；p95 {fmt(single['D_total_click']['p95'])}ms；n=21</td></tr>
<tr><td>7 tier 每类 ≥20</td><td><span class="tag ok">达成</span></td><td>{', '.join('%s %d' % (t, S['counts'][t]) for t in TIERS)}（合计 {sum(S['counts'].values())}）</td></tr>
<tr><td>B_render 四段全量</td><td><span class="tag ok">已取得</span></td><td>identity 误差 max_abs_err=0.0（可求值样本）</td></tr>
<tr><td>P5 入口窄化净收益</td><td><span class="tag bad">无（ROLLBACK）</span></td><td>7 对交错 A/B；t={p['t']:.2f}</td></tr>
<tr><td>R1 配置修复（ISO-Z / 模型）</td><td><span class="tag ok">已闭合</span></td><td>`_fix_model.py` 改 ISO-Z；`_verify_agents.py` VERDICT=PASS</td></tr>
<tr><td>f34 完全闭合</td><td><span class="tag bad">未宣称</span></td><td>需 GN-004 独立审查</td></tr>
</table>

<h2>1. 环境与前置恢复（R1）</h2>
<ul>
<li>共享核 4096（pid 29028）/ 桥 8770（pid 17960）只读 attach，<b>未重启</b>；人类 Cherry 23333（pid 32184）未触。</li>
<li>dev-51：vite 5224 / cdp 9384 / api 23384；本实例自管；每片前 trim 空闲 working set（可逆、不杀进程）。</li>
<li><b>R1 修复</b>：`_fix_model.py` 的 `updated_at` 由 `datetime('now')` 改为 ISO-Z（`YYYY-MM-DDTHH:MM:SS.mmmZ`）；`agents` 表 1/1 行 ISO-Z 校验通过；eureka agent 模型 = <code>Cherry-deepseek:deepseek-v4-flash</code>（核可解析；<b>未使用 deepseek-v4-pro</b>）。</li>
<li>前端复核：#/agents、textarea×3、body 含 eureka；核默认模型 = <code>Cherry-deepseek/deepseek-v4-flash</code>。</li>
<li>资源：每片前 trim；F40 preflight 均 ≥6144MB；期间 3 次 `BLOCKED(resource_avail_low)` 已按“trim 后重跑”处理（重跑片计入结果，未降阈值）。</li>
</ul>

<h2>2. 七 tier 矩阵（默认生产路径，n≥20）</h2>
<table>
<tr><th>tier</th><th>n</th><th>D_total p50</th><th>p95</th><th>A_main p50</th><th>B_render p50</th>
<th>帧→renderer</th><th>stream→store</th><th>store→commit</th><th>commit→DOM</th><th>&lt;300</th></tr>
{rows}
</table>
<div class="small">全部为 live 样本（F40 唯一入口；单案 ≤120s，每次调用为一片 ≤300s）。&lt;300ms 判据 = 该类 p50；single 缺口 {fmt(single['D_total_click']['p50'] - 300)}ms。</div>

<h2>3. B_render 分解（single，p50）</h2>
<table><tr><th>四段</th><th>p50 (ms)</th><th>占比</th><th>占 B_render</th></tr>{seg_rows}</table>
<div class="small">B_render p50 = {fmt(single['B_render']['p50'])}ms；逐样本加性恒等式误差 0.0ms（identity_check）。</div>
<h3>3.1 <code>store→commit</code> 内部三段（R11 新增插桩）</h3>
<table><tr><th>子段</th><th>p50</th><th>p95</th></tr>{sub_rows}</table>
<div class="small"><b>关键发现</b>：面板宿主 render 体仅 {fmt(single['render_body']['p50'])}ms；{fmt(single['render_commit']['p50'])}ms 消耗在 <b>子组件 render + React commit/DOM/layout</b>。这解释了 R10-P1（共享 store）/P3（结构分段）与本轮 P5（入口窄化）为何都动不了这 170ms——它们改的是宿主/入口，不是子组件树与 commit 阶段。</div>

<h2>4. 配对 A/B（同实例、同剧本、交错；7 对 = 21 样本/臂）</h2>
<table><tr><th>臂</th><th>n</th><th>D_total p50</th><th>p95</th><th>mean</th></tr>
<tr><td>ON（入口窄化）</td><td>{ab['on']['D_total_click']['n']}</td><td>{fmt(ab['on']['D_total_click']['p50'])}</td><td>{fmt(ab['on']['D_total_click']['p95'])}</td><td>{fmt(ab['on']['D_total_click']['mean'])}</td></tr>
<tr><td>OFF（生产默认）</td><td>{ab['off']['D_total_click']['n']}</td><td>{fmt(ab['off']['D_total_click']['p50'])}</td><td>{fmt(ab['off']['D_total_click']['p95'])}</td><td>{fmt(ab['off']['D_total_click']['mean'])}</td></tr></table>
<table><tr><th>pair</th><th>ON mean</th><th>OFF mean</th><th>Δ(ON−OFF)</th></tr>{pair_rows}</table>
<div class="small">均值差 {p['mean_delta']:+.1f}ms，sd {p['sd']}，t={p['t']:.2f}，wins ON:OFF = {p['wins_on']}:{p['wins_off']} ⇒ <b>无统计学净收益</b>；默认保持 OFF（A/B 臂注入 readback 已核）。</div>

<h2>5. 红先证与器械自检</h2>
<ul>
<li><b>红先证（装置）</b>：RED 缺 mark ⇒ <code>AssertionError: R11 identity failed: missing_segments</code>；RED 40ms drift ⇒ <code>identity_exceeds_tolerance</code>；GREEN ⇒ abs_err=0.0（经 F40，见 <code>harness/red_first/**</code>）。</li>
<li><b>本批实际可求值样本</b>：identity_ok = {SC['TOTAL']['identity_ok']}/{SC['TOTAL']['ok']}；不可求值 {SC['TOTAL']['ok'] - SC['TOTAL']['identity_ok']} 例（parent 5 / deep 1）均显式记 <code>n_unevaluable</code>，<b>未填 0 冒充</b>。</li>
<li><b>插桩发生性</b>：frame_emit {SC['TOTAL']['frame_emit']}/{SC['TOTAL']['ok']}；render_start {SC['TOTAL']['render_start']}/{SC['TOTAL']['ok']}；commit {SC['TOTAL']['commit']}/{SC['TOTAL']['ok']}；DOM 锚点命中 {SC['TOTAL']['dom_hits']}/{SC['TOTAL']['ok']}。</li>
<li><b>臂注入</b>：每次 A/B 均有 <code>arm_injection.readback</code> 对应 true/false。</li>
</ul>
<table><tr><th>tier</th><th>samples</th><th>OK</th><th>frame_emit</th><th>render_start</th><th>commit</th><th>dom_hits</th><th>identity_ok</th></tr>{selfcheck_rows}</table>

<h2>6. 残余与判定</h2>
<ul>
<li><b>&lt;300ms = 未达</b>（single p50 {fmt(single['D_total_click']['p50'])}；p95 {fmt(single['D_total_click']['p95'])}）。R10 single p50 363.4 → 本轮 317.8（−45.6ms），但该差异来自环境/配置恢复（模型可解析、fresh 实例），<b>不能归因于 P5</b>（A/B 无收益）。</li>
<li><b>parent tier p50 {fmt(S['tiers']['parent']['D_total_click']['p50'])}ms</b>（p95 {fmt(S['tiers']['parent']['D_total_click']['p95'])}），显著高于 R10 口径；含 DEFECT 样本，属当前环境下需单独归因的残余（不得写成红/绿）。</li>
<li>identity 不可求值 6 例（缺 render_start/commit mark）——已显式登记，不参与 identity 判绿。</li>
<li>P5 实现保留为 opt-in（默认 OFF），A/B 证明无收益，<b>不启用</b>。</li>
<li><b>f34 完全闭合：未宣称</b>；GN-004 独立审查待发起（governance 若仍不可达则人工替代并登记）。</li>
</ul>

<h2>7. 证据索引</h2>
<ul>
<li>统计：<code>test_reports/f34/r11/stats_round11.json</code>；自检：<code>selfcheck_round11.json</code>；汇总：<code>R11_SUMMARY.json</code></li>
<li>逐片：<code>test_reports/f34/r11/harness/out/r11_matrix_*_*/timeline.json</code>；A/B：<code>out/ab_entry_narrow_*/timeline.json</code> + <code>ab_pairs/pair_*.json</code></li>
<li>F40 证据：<code>test_reports/f34/r11/harness/f40/**</code>；装置说明：<code>harness/HARNESS.md</code></li>
<li>R1 修复：<code>harness/_fix_model.py</code>、<code>_verify_agents.py</code>、<code>preflight_recovery.json</code></li>
</ul>
<div class="small">自包含：无外链、无脚本。未把 BLOCKED/UNDECIDABLE 改写为红/绿；未自批闭合。</div>
</div></body></html>'''
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf-8').write(html_doc)
print('wrote', OUT, len(html_doc))
