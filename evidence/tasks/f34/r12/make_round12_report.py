# -*- coding: utf-8 -*-
"""Generate self-contained F02_TERMINATION_REPORT_ROUND12.html (small-scale stop report, chart 1)."""
import glob
import json
import os
import time

R12 = r'D:\eureka_agent\test_reports\f34\r12'
OUT = r'D:\eureka_agent\test_reports\f34\f02_report\F02_TERMINATION_REPORT_ROUND12.html'
S = json.load(open(os.path.join(R12, 'stats_small.json'), encoding='utf-8'))


def per_samples(arm):
    xs = []
    for f in sorted(glob.glob(os.path.join(R12, 'out', 'r12_ab_r12_cube_memo_%s_*' % arm, 'timeline.json'))):
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        for s in d.get('samples') or []:
            if s.get('status') != 'OK':
                continue
            v = (s.get('deltas') or {}).get('D_total_click')
            if isinstance(v, (int, float)):
                xs.append(v)
    return xs


on = per_samples('on')
off = per_samples('off')


def esc(v):
    return str(v).replace('&', '&amp;').replace('<', '&lt;')


# ---- chart 1a: per-sample scatter (y = ms, 0..800) ----
def scatter_svg():
    W, H = 760, 300
    left, right, top, bottom = 54, 18, 18, 40
    ymax = 800
    def y(v):
        return top + (H - top - bottom) * (1 - min(v, ymax) / ymax)
    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" height="{H}" role="img">',
             f'<rect x="0" y="0" width="{W}" height="{H}" fill="#ffffff"/>']
    for g in range(0, ymax + 1, 100):
        yy = y(g)
        parts.append(f'<line x1="{left}" y1="{yy:.1f}" x2="{W-right}" y2="{yy:.1f}" stroke="#edf2f7"/>')
        parts.append(f'<text x="6" y="{yy+4:.1f}" font-size="10" fill="#718096">{g}</text>')
    # 300ms threshold
    yy = y(300)
    parts.append(f'<line x1="{left}" y1="{yy:.1f}" x2="{W-right}" y2="{yy:.1f}" stroke="#c05621" stroke-dasharray="6 4"/>')
    parts.append(f'<text x="{W-right-64}" y="{yy-5:.1f}" font-size="10" fill="#c05621">300ms 门</text>')
    # ON column x=260, OFF x=520
    for idx, v in enumerate(on):
        x = 240 + (idx % 3) * 26
        parts.append(f'<circle cx="{x}" cy="{y(v):.1f}" r="4" fill="#2b6cb0" opacity="0.85"/>')
    for idx, v in enumerate(off):
        x = 500 + (idx % 3) * 26
        parts.append(f'<circle cx="{x}" cy="{y(v):.1f}" r="4" fill="#718096" opacity="0.85"/>')
    # p50 lines
    for x0, x1, val, color in ((200, 330, S['on']['p50'], '#2b6cb0'), (460, 590, S['off']['p50'], '#4a5568')):
        yy = y(val)
        parts.append(f'<line x1="{x0}" y1="{yy:.1f}" x2="{x1}" y2="{yy:.1f}" stroke="{color}" stroke-width="2"/>')
        parts.append(f'<text x="{x1-46}" y="{yy-6:.1f}" font-size="11" fill="{color}">p50 {val}ms</text>')
    parts.append(f'<text x="250" y="{H-14}" font-size="12" fill="#2b6cb0">ON（Cube memo）</text>')
    parts.append(f'<text x="508" y="{H-14}" font-size="12" fill="#4a5568">OFF（生产默认）</text>')
    parts.append(f'<text x="{left}" y="{H-14}" font-size="11" fill="#718096">D_total_click (ms)</text>')
    parts.append('</svg>')
    return ''.join(parts)


# ---- chart 1b: decomposition bars (p50) ----
def decomp_svg():
    keys = [('帧→renderer', 'frame_to_stream'), ('stream→store', 'stream_to_store'),
            ('store→commit', 'store_to_commit'), ('commit→DOM', 'commit_to_ui')]
    W, H = 760, 250
    left, top = 120, 22
    barh = 26
    maxv = max([S['segments_on'][k]['p50'] or 0 for _, k in keys] +
               [S['segments_off'][k]['p50'] or 0 for _, k in keys] + [1])
    scale = (W - left - 120) / maxv
    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" height="{H}" role="img">',
             f'<rect x="0" y="0" width="{W}" height="{H}" fill="#ffffff"/>']
    y = top
    for label, k in keys:
        onv = S['segments_on'][k]['p50'] or 0
        offv = S['segments_off'][k]['p50'] or 0
        parts.append(f'<text x="6" y="{y+17}" font-size="12" fill="#1a202c">{esc(label)}</text>')
        parts.append(f'<rect x="{left}" y="{y}" width="{onv*scale:.1f}" height="{barh-6}" fill="#2b6cb0"/>')
        parts.append(f'<text x="{left+onv*scale+6:.1f}" y="{y+15}" font-size="11" fill="#2b6cb0">ON {onv:.1f}</text>')
        parts.append(f'<rect x="{left}" y="{y+barh-4}" width="{offv*scale:.1f}" height="{barh-8}" fill="#a0aec0"/>')
        parts.append(f'<text x="{left+offv*scale+6:.1f}" y="{y+barh+9}" font-size="11" fill="#4a5568">OFF {offv:.1f}</text>')
        y += barh + 30
    parts.append('</svg>')
    return ''.join(parts)


p = S['paired']
html_doc = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>F02 终止链 · 第十二轮（R12）小规模 MDLT 停止报告</title>
<style>
 body{{font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;margin:0;background:#f7fafc;color:#1a202c;line-height:1.6}}
 .wrap{{max-width:1120px;margin:0 auto;padding:26px 20px 60px}}
 h1{{font-size:26px;margin:0 0 6px}} h2{{font-size:19px;margin:30px 0 10px;border-left:5px solid #2b6cb0;padding-left:10px}}
 .sub{{color:#4a5568;font-size:13px}}
 .banner{{background:#fff5f5;border:1px solid #feb2b2;border-radius:8px;padding:14px 16px;margin:18px 0}}
 .banner b{{color:#c53030}}
 table{{border-collapse:collapse;width:100%;background:#fff;font-size:12.5px;margin:8px 0 4px}}
 th,td{{border:1px solid #e2e8f0;padding:5px 7px;text-align:left}} th{{background:#edf2f7}}
 .tag{{display:inline-block;padding:1px 7px;border-radius:10px;font-size:11.5px;color:#fff}}
 .ok{{background:#2f855a}} .bad{{background:#c53030}} .unk{{background:#b7791f}}
 code{{background:#edf2f7;padding:1px 4px;border-radius:3px;font-size:12px}}
 ul{{margin:6px 0 6px 22px;padding:0}} li{{margin:3px 0}}
 .small{{font-size:12px;color:#4a5568}}
 .chart{{background:#fff;border:1px solid #e2e8f0;border-radius:8px;padding:10px;margin:10px 0}}
</style></head><body><div class="wrap">
<h1>F02 终止链 · 第十二轮（R12）<span class="small">子组件 render+commit 定向优化 · 小规模 MDLT 停止报告</span></h1>
<div class="sub">生成时间 {time.strftime('%Y-%m-%d %H:%M:%S')} · 支线 f34 · 人类口径：<b>single &lt;300ms 为通过</b> · 小规模未达即停止，不再连续重试</div>

<div class="banner">
<b>小规模结论：未通过（停止）。</b>ON（Cube memo）single p50 <b>{S['on']['p50']}ms</b> ≥ 300ms（9 样本，under300 {S['on']['under300']}/9）；OFF 生产默认 p50 <b>{S['off']['p50']}ms</b>。<br>
配对 3 对：均值差 <b>{p['mean_delta']}ms</b>，t=<b>{p['t']}</b>（不显著，方差主导）。<br>
<b>identity 修复已生效</b>：两臂 3/3 case 均可求值（max_abs_err 0.0），R11 的不可求值路径已在本装置消除。<br>
<b>按人类规则：不进入大规模档，不宣称 &lt;300ms，不宣称 F34 闭合。</b>
</div>

<h2>0. 三值速览</h2>
<table>
<tr><th>项</th><th>四值</th><th>依据</th></tr>
<tr><td>小规模 single &lt;300ms（ON）</td><td><span class="tag bad">未达</span></td><td>p50 {S['on']['p50']}ms（n={S['n_on']}）</td></tr>
<tr><td>配对 A/B 净收益</td><td><span class="tag unk">不显著</span></td><td>Δ {p['mean_delta']}ms，t={p['t']}，n={p['n']} 对</td></tr>
<tr><td>identity 可求值（修）</td><td><span class="tag ok">已闭合</span></td><td>ON 3/3、OFF 3/3；max_abs_err 0.0</td></tr>
<tr><td>parent tier</td><td><span class="tag unk">未验证</span></td><td>小规模未通过 ⇒ 未进入大规模，parent 修复未实施</td></tr>
<tr><td>大规模 7 tier</td><td><span class="tag bad">未执行</span></td><td>按人类规则停止</td></tr>
<tr><td>F34 闭合</td><td><span class="tag bad">未宣称</span></td><td>—</td></tr>
</table>

<h2>1. 图 1：D_total 分布与分解（小规模，single）</h2>
<div class="chart">{scatter_svg()}</div>
<div class="small">图 1a：逐样本 <code>D_total_click</code>（ON 蓝 / OFF 灰），橙虚线 = 300ms 门；实线 = 该臂 p50。ON 与 OFF 分布大幅重叠，ON 的改善不成立。</div>
<div class="chart">{decomp_svg()}</div>
<div class="small">图 1b：B_render 四段 p50（上=ON，下=OFF）。<b>store→commit 仍是绝对主导</b>；本轮 memo 未降低该段（ON {S['segments_on']['store_to_commit']['p50']} vs OFF {S['segments_off']['store_to_commit']['p50']}）。</div>

<h2>2. 小规模档定义（取自 R10/R11 原文，非自造）</h2>
<ul>
<li>R5 档：<code>F02_TERMINATION_REPORT_ROUND10.html</code> 对照表 “R5 … single n=8”；R10.1 输入包接续拓扑：“先 single n≈8 插桩定性”。</li>
<li>R12 冻结：tier=single；配对 A/B（ON=Cube memo / OFF=生产默认）；<b>3 对 = 9 样本/臂（≥8）</b>；判据 ON p50 &lt;300ms。</li>
</ul>

<h2>3. 实现与归因（R11 → R12）</h2>
<ul>
<li>R11 归因：<code>store→commit</code> 151.0ms = 调度等待 10.4 + 宿主 render 体 0.5 + <b>子组件 render+commit 136.5</b>。</li>
<li>R12 新增模块12 只读插桩（<code>r12Marks</code>）：<code>shell/panel/iso/canvas/label/cube</code> 起止 + <code>iso_layout/canvas_layout/label_layout</code>，定位到：<b>各组件 render 体 ≤2.8ms，~120–160ms 落在 commit 阶段（DOM 变更 + 子组件 layout effects）</b>。</li>
<li>定向优化：<code>Cube</code> 子树 <code>memo</code>（未变化节点跳过 re-render/commit），开关 <code>__eureka_r12_cube_memo</code>（默认 OFF）。</li>
<li>结果：未降低 <code>store→commit</code>（ON {S['segments_on']['store_to_commit']['p50']} vs OFF {S['segments_off']['store_to_commit']['p50']}），配对差 {p['mean_delta']}ms（t={p['t']}）。<b>假设不成立</b>。</li>
</ul>

<h2>4. identity 修复（已生效）</h2>
<ul>
<li>根因：R12 探针副本的 <code>FRAME_LOG</code> 指向 r12 目录下不存在的日志 ⇒ <code>frame_emit</code> 全缺 ⇒ identity 全部不可求值。</li>
<li>修复：<code>FRAME_LOG</code> 指向实际 launcher 日志（r11/harness/dev51_r11_stdout.log）。</li>
<li>结果：两臂 3/3 case identity ok，<b>0 例不可求值</b>（R11 为 6/146）。</li>
<li>边界：R11 那 6 例的直接成因是缺 <code>render_start/commit</code> mark；本修复消除的是 frame_emit 缺失路径，<b>未逐例回放 R11 的 6 例</b>。</li>
</ul>

<h2>5. 环境 / 纪律 / 台账</h2>
<table>
<tr><th>项</th><th>事实</th></tr>
<tr><td>dev</td><td>dev-51；vite 5224 / cdp 9384 / api 23384</td></tr>
<tr><td>共享面</td><td>核 4096 / 桥 8770 只读 attach，未重启；人类 Cherry 23333 未触</td></tr>
<tr><td>F40</td><td>唯一入口；单案 ≤120s；每调用（片）≤300s；单步 ≤30s；stall 30s</td></tr>
<tr><td>资源</td><td>每案前 trim 空闲 working set（可逆、不杀）；preflight 均 ≥6144；<b>未降阈值</b></td></tr>
<tr><td>墙</td><td>6 个 case 全部 PASS（0 STALL/TIMEOUT）；单案 wall 69–79s</td></tr>
</table>

<h2>6. 残余（供人类权衡）</h2>
<ul>
<li><b>&lt;300ms 未达</b>（ON p50 {S['on']['p50']}ms，n=9；ABS 值受当前机器负载影响，但判据是绝对值）。</li>
<li>memo(Cube) 方向不成立：commit 阶段仍 ~150ms，需换杠杆（例如：终态投影不走整棵 Canvas 重渲染，而走 <b>独立的、非合成的</b>终态投影通道；或把 Canvas 的 commit 负担拆成 feature-off A/B 的 LOD）。任何此类改造涉及终态语义/投影分层 ⇒ 属架构取舍，<b>需人类裁决后再开新轮</b>。</li>
<li>parent tier 未修/未验证（R11：p50 725.3 / p95 1908.1，含 DEFECT）；本轮按规则未进入大规模。</li>
<li>identity 修复边界见 §4。</li>
</ul>

<h2>7. 证据索引</h2>
<ul>
<li>小规模统计：<code>test_reports/f34/r12/stats_small.json</code>；brief：<code>R12_BRIEF.md</code></li>
<li>逐案：<code>r12/out/r12_ab_r12_cube_memo_{on,off}_{1,2,3}/timeline.json</code>；F40：<code>r12/f40/**</code></li>
<li>代码：<code>modules/模块12_集群树可视化/src/domain/r12Marks.ts</code>、<code>view/CubeNode.tsx</code>（memo）、<code>view/ClusterTreeCanvas.tsx</code>（开关选型 + 插桩）、<code>LabelLayer/Iso/Panel</code>（插桩）、cherry <code>f02OptimizationSwitches.ts</code></li>
</ul>
<div class="small">自包含：无外链、无脚本。未把未达写成通过；未自批闭合。</div>
</div></body></html>'''
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf-8').write(html_doc)
print('wrote', OUT, len(html_doc))
