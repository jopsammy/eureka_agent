# -*- coding: utf-8 -*-
"""Generate self-contained F02_TERMINATION_REPORT_ROUND13.html (N++ / R13)."""
import glob
import json
import os
import statistics

R13 = r'D:\eureka_agent\test_reports\f34\r13'
OUT = os.path.join(R13, 'F02_TERMINATION_REPORT_ROUND13.html')
S = json.load(open(os.path.join(R13, 'stats_r13.json'), encoding='utf-8'))
SUM = json.load(open(os.path.join(R13, 'R13_SUMMARY.json'), encoding='utf-8'))
KEYS = ['D_total', 'D_proj', 'D_abort', 'A_main', 'B_render', 'D_commit', 'D_DOM']
CN = {'D_total': 'D_total', 'D_proj': 'D_proj', 'D_abort': 'D_abort', 'A_main': 'A_main',
      'B_render': 'B_render', 'D_commit': 'D_commit (store→commit)', 'D_DOM': 'D_DOM (commit→DOM)'}


def samples(arm):
    rows = []
    for f in glob.glob(os.path.join(R13, 'out', 'r13_%s_single_*' % arm, 'timeline.json')):
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        for s in d.get('samples') or []:
            if s.get('status') != 'OK':
                continue
            m = (s.get('r13_metrics') or {}).get('metrics') or {}
            v = (m.get('D_total') or {}).get('value')
            dd = (m.get('D_DOM') or {}).get('value')
            if isinstance(v, (int, float)):
                rows.append((v, dd if isinstance(dd, (int, float)) else None))
    return rows


def scatter_svg():
    on, off = samples('on'), samples('off')
    W, H = 820, 300
    left, right, top, bottom = 56, 18, 20, 42
    ymax = max([v for v, _ in on + off] + [300]) * 1.1

    def y(v):
        return top + (H - top - bottom) * (1 - min(v, ymax) / ymax)

    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" height="{H}">',
             f'<rect width="{W}" height="{H}" fill="#fff"/>']
    for g in range(0, int(ymax) + 1, 100):
        yy = y(g)
        parts.append(f'<line x1="{left}" y1="{yy:.1f}" x2="{W-right}" y2="{yy:.1f}" stroke="#edf2f7"/>')
        parts.append(f'<text x="6" y="{yy+4:.1f}" font-size="10" fill="#718096">{g}</text>')
    yy = y(300)
    parts.append(f'<line x1="{left}" y1="{yy:.1f}" x2="{W-right}" y2="{yy:.1f}" stroke="#c05621" stroke-dasharray="6 4"/>')
    parts.append(f'<text x="{W-right-62}" y="{yy-5:.1f}" font-size="10" fill="#c05621">300ms 门</text>')
    for idx, (v, dd) in enumerate(on):
        x = 230 + (idx % 7) * 14
        color = '#2b6cb0' if (dd is not None and dd <= 200) else '#c53030'
        parts.append(f'<circle cx="{x}" cy="{y(v):.1f}" r="4" fill="{color}" opacity=".85"/>')
    for idx, (v, dd) in enumerate(off):
        x = 540 + (idx % 7) * 14
        color = '#4a5568' if (dd is not None and dd <= 200) else '#dd6b20'
        parts.append(f'<circle cx="{x}" cy="{y(v):.1f}" r="4" fill="{color}" opacity=".85"/>')
    for x0, x1, val, color in ((190, 340, S['on']['metrics']['D_total']['p50'], '#2b6cb0'),
                               (500, 650, S['off']['metrics']['D_total']['p50'], '#4a5568')):
        yy = y(val)
        parts.append(f'<line x1="{x0}" y1="{yy:.1f}" x2="{x1}" y2="{yy:.1f}" stroke="{color}" stroke-width="2"/>')
        parts.append(f'<text x="{x1-52}" y="{yy-6:.1f}" font-size="11" fill="{color}">p50 {val}ms</text>')
    parts.append(f'<text x="245" y="{H-16}" font-size="12" fill="#2b6cb0">N++ ON</text>')
    parts.append(f'<text x="548" y="{H-16}" font-size="12" fill="#4a5568">OFF（生产默认）</text>')
    parts.append(f'<text x="{left}" y="{H-16}" font-size="11" fill="#718096">D_total (ms)；红/橙 = D_DOM&gt;200 慢模式</text>')
    parts.append('</svg>')
    return ''.join(parts)


def bars_svg():
    W, H = 820, 300
    left, top = 150, 22
    barh = 24
    maxv = max([S['on']['metrics'][k]['p50'] or 0 for k in KEYS] + [1])
    scale = (W - left - 130) / maxv
    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" height="{H}">', f'<rect width="{W}" height="{H}" fill="#fff"/>']
    y = top
    for k in KEYS:
        onv = S['on']['metrics'][k]['p50'] or 0
        offv = S['off']['metrics'][k]['p50'] or 0
        parts.append(f'<text x="6" y="{y+15}" font-size="12" fill="#1a202c">{CN[k]}</text>')
        parts.append(f'<rect x="{left}" y="{y}" width="{onv*scale:.1f}" height="{barh-7}" fill="#2b6cb0"/>')
        parts.append(f'<text x="{left+onv*scale+6:.1f}" y="{y+13}" font-size="11" fill="#2b6cb0">ON {onv:.1f}</text>')
        parts.append(f'<rect x="{left}" y="{y+barh-6}" width="{offv*scale:.1f}" height="{barh-10}" fill="#a0aec0"/>')
        parts.append(f'<text x="{left+offv*scale+6:.1f}" y="{y+barh+6}" font-size="11" fill="#4a5568">OFF {offv:.1f}</text>')
        y += barh + 26
    parts.append('</svg>')
    return ''.join(parts)


def dist_svg():
    # D_DOM distribution (fast vs slow)
    vals = []
    for arm in ('on', 'off'):
        for f in glob.glob(os.path.join(R13, 'out', 'r13_%s_single_*' % arm, 'timeline.json')):
            try:
                d = json.load(open(f, encoding='utf-8'))
            except Exception:
                continue
            for s in d.get('samples') or []:
                if s.get('status') != 'OK':
                    continue
                v = (((s.get('r13_metrics') or {}).get('metrics') or {}).get('D_DOM') or {}).get('value')
                if isinstance(v, (int, float)):
                    vals.append(v)
    W, H = 820, 220
    left, top, bottom = 56, 18, 34
    bins = [0, 20, 40, 60, 80, 100, 150, 200, 250, 300, 350]
    counts = [0] * (len(bins) - 1)
    for v in vals:
        for i in range(len(bins) - 1):
            if bins[i] <= v < bins[i + 1]:
                counts[i] += 1
                break
    mx = max(counts) or 1
    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" height="{H}">', f'<rect width="{W}" height="{H}" fill="#fff"/>']
    bw = (W - left - 20) / len(counts)
    for i, c in enumerate(counts):
        h = (H - top - bottom) * c / mx
        x = left + i * bw + 4
        y = H - bottom - h
        color = '#c53030' if bins[i] >= 200 else '#2b6cb0'
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw-8:.1f}" height="{h:.1f}" fill="{color}" opacity=".8"/>')
        parts.append(f'<text x="{x+bw/2-4:.1f}" y="{H-18}" font-size="9" fill="#718096">{bins[i]}</text>')
        if c:
            parts.append(f'<text x="{x+bw/2-8:.1f}" y="{y-3:.1f}" font-size="10" fill="#1a202c">{c}</text>')
    parts.append(f'<text x="{left}" y="{H-4}" font-size="11" fill="#718096">D_DOM (ms) 分布（ON+OFF）；红 = &gt;=200ms 慢模式</text>')
    parts.append('</svg>')
    return ''.join(parts)


def row(k):
    o = S['on']['metrics'][k]
    f = S['off']['metrics'][k]
    return (f"<tr><td>{CN[k]}</td><td>{o['p50']}</td><td>{o['p95']}</td><td>{o['n']}</td>"
            f"<td>{f['p50']}</td><td>{f['p95']}</td><td>{f['n']}</td></tr>")


fs = S['fast_slow']
html_doc = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>F02 终止链 · 第十三轮（R13）N++ 工程落地与实测</title>
<style>
 body{{font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;margin:0;background:#f7fafc;color:#1a202c;line-height:1.6}}
 .wrap{{max-width:1180px;margin:0 auto;padding:26px 20px 60px}}
 h1{{font-size:26px;margin:0 0 6px}} h2{{font-size:19px;margin:30px 0 10px;border-left:5px solid #2b6cb0;padding-left:10px}}
 .sub{{color:#4a5568;font-size:13px}}
 .banner{{background:#fff5f5;border:1px solid #feb2b2;border-radius:8px;padding:14px 16px;margin:18px 0}}
 .banner b{{color:#c53030}}
 table{{border-collapse:collapse;width:100%;background:#fff;font-size:12.5px;margin:8px 0}}
 th,td{{border:1px solid #e2e8f0;padding:5px 7px;text-align:left}} th{{background:#edf2f7}}
 .tag{{display:inline-block;padding:1px 7px;border-radius:10px;font-size:11.5px;color:#fff}}
 .ok{{background:#2f855a}} .bad{{background:#c53030}} .unk{{background:#b7791f}}
 code{{background:#edf2f7;padding:1px 4px;border-radius:3px;font-size:12px}}
 ul{{margin:6px 0 6px 22px;padding:0}} li{{margin:3px 0}}
 .small{{font-size:12px;color:#4a5568}} .chart{{background:#fff;border:1px solid #e2e8f0;border-radius:8px;padding:10px;margin:10px 0}}
</style></head><body><div class="wrap">
<h1>F02 终止链 · 第十三轮（R13）<span class="small">N++（DOM/SVG 增量）工程落地 + 真实 live/MDLT</span></h1>
<div class="sub">生成时间 {__import__('time').strftime('%Y-%m-%d %H:%M:%S')} · 支线 f34 · 决策：N++（见 <code>test_reports/f34/r12_equiv3/decision/DECISION_NPLUSPLUS_R13.md</code>）</div>

<div class="banner">
<b>R13 判定：NOT_MET。</b>single <b>D_total p50 {S['on']['metrics']['D_total']['p50']}ms</b> ≥ 300（n={S['on']['n']}；p95 {S['on']['metrics']['D_total']['p95']}）。<br>
<b>A_main 已实测补齐：{S['on']['metrics']['A_main']['p50']}ms</b>（R10 119.0；F701 <code>A_main_kernel</code> 31.5 vs 409.0 为不同事件语义，未混算）。<br>
<b>关键发现</b>：D_DOM 呈双峰——<b>慢模式（&gt;200ms）占 {fs['on']['n_slow']}/{S['on']['n']}</b>，且 OFF 臂同样存在（{fs['off']['n_slow']}/{S['off']['n']}）。<b>快模式（D_DOM≤200）ON p50 {fs['on']['fast_p50']}ms（n={fs['on']['n_fast']}）/ OFF {fs['off']['fast_p50']}ms</b> ⇒ N++ 在 commit 段中性，端到端被慢模式主导。<br>
<b>fallback（n&gt;160）路径：UNDECIDABLE</b>（强制路径未 honored，样本 STALL）；<b>f34 完全闭合未宣称</b>。
</div>

<h2>0. 三值速览</h2>
<table>
<tr><th>项</th><th>四值</th><th>依据</th></tr>
<tr><td>single D_total p50 &lt;300</td><td><span class="tag bad">NOT_MET</span></td><td>{S['on']['metrics']['D_total']['p50']}ms（n={S['on']['n']}）</td></tr>
<tr><td>A_main 必测</td><td><span class="tag ok">已实测</span></td><td>{S['on']['metrics']['A_main']['p50']}ms（null=0）</td></tr>
<tr><td>七项齐全</td><td><span class="tag ok">已取得</span></td><td>见 §1（全部 n&gt;0）</td></tr>
<tr><td>iso 路径（≤160）</td><td><span class="tag ok">已取得</span></td><td>{S['on']['paths'].get('iso', 0)} 样本</td></tr>
<tr><td>fallback 路径（&gt;160）</td><td><span class="tag unk">UNDECIDABLE</span></td><td>强制路径未 honored / STALL，未伪造 n&gt;160 数据</td></tr>
<tr><td>N++ 代码</td><td><span class="tag ok">已落地（默认 OFF）</span></td><td>见 §3；typecheck/tests 全绿</td></tr>
<tr><td>f34 闭合</td><td><span class="tag bad">未宣称</span></td><td>需 GN-004</td></tr>
</table>

<h2>1. 七项指标（ON=N++ / OFF=生产默认，single，p50/p95/n）</h2>
<table>
<tr><th>指标</th><th>ON p50</th><th>ON p95</th><th>ON n</th><th>OFF p50</th><th>OFF p95</th><th>OFF n</th></tr>
{''.join(row(k) for k in KEYS)}
</table>
<div class="small">口径（决策 §4.2）：<code>A_main=t_frame_emit−t_decide</code>；<code>D_commit=t_commit−t_store_post</code>；<code>D_DOM=t_ui−t_commit</code>；恒等式 <code>A_main+B_render≈D_total</code> 逐样本误差 0.0ms。</div>

<h2>2. 图 1：D_total 分布（含 300ms 门）</h2>
<div class="chart">{scatter_svg()}</div>
<div class="small">蓝/灰 = D_DOM≤200 的快模式；红/橙 = D_DOM&gt;200 的慢模式。两条实线为各臂 p50。分布双峰明显，且两臂都受影响。</div>

<h2>3. 图 2：七项 p50 对比</h2>
<div class="chart">{bars_svg()}</div>
<div class="small">N++ 后 <code>D_commit</code> {S['on']['metrics']['D_commit']['p50']} vs OFF {S['off']['metrics']['D_commit']['p50']}（基本持平）；<code>D_DOM</code> p50 {S['on']['metrics']['D_DOM']['p50']} vs {S['off']['metrics']['D_DOM']['p50']}，但慢模式拉高 <code>D_total</code>。</div>

<h2>4. 图 3：D_DOM 双峰分布（ON+OFF）</h2>
<div class="chart">{dist_svg()}</div>
<div class="small">慢模式集中在 200–300ms 区间；与 arm 无关 ⇒ 不是 N++ 引入，也不是 N++ 能消除的。</div>

<h2>5. N++ 工程落地（默认 OFF，可逐字回退）</h2>
<ul>
<li><b>结构/状态分离</b>：<code>domain/structureState.ts</code>（<code>structuralKeyOf/stateKeyOf/reuseEqualClusterNodes/descendantCountsOf</code>）；Iso/宿主布局按 structuralKey memo，state-only 复用 iso/points。</li>
<li><b>稳定对象/回调/memo</b>：<code>buildClusterTree</code> 等值节点复用（宿主侧 <code>reuseEqualClusterNodes</code>）；<code>IsoNode</code> 单一组件类型 + 值比较器（OFF 恒 false = 旧行为）；回调 ref 稳定；<code>points</code> state-only 引用稳定。</li>
<li><b>per-node bail</b>：未变化节点跳过 re-render/commit（memo 值比较，等价于 node 级订阅；不跨 step 合并）。</li>
<li><b>descendants/labels/rails</b>：后代数预计算；label placement 与 state 分离（state-only 不重解）；rails 几何按 edge/结构键缓存。</li>
<li><b>camera/fit</b>：只在结构 bounds/显式 fit/resize 时 fit；setCamera 前比较 k/tx/ty；state-only 不触发。</li>
<li><b>对象池/复活</b>：稳定 id key，不 unmount/remount；<code>data-*</code> 锚点/aria 保留。</li>
<li><b>fallback</b>：<code>isLarge</code>/<code>fallback-large</code> 行为不变；新增测试钩子 <code>__eureka_r13_force_fallback</code>（仅 ON 生效）用于路径覆盖。</li>
<li><b>验证</b>：模块12 <code>tsc</code> RC0；<code>vitest</code> 37 files / 395 tests PASS；cherry <code>typecheck:web</code> RC0；模块12 <code>dist</code> 已重建。</li>
</ul>

<h2>6. 根因与残余</h2>
<ul>
<li><b>慢模式</b>：约 {fs['on']['n_slow']}/{S['on']['n']}（ON）与 {fs['off']['n_slow']}/{fs['off']['n_fast']+fs['off']['n_slow']}（OFF）样本的 <code>D_DOM</code> 为 200–300ms；快模式 p50 {fs['on']['fast_p50']}（ON）/ {fs['off']['fast_p50']}（OFF）⇒ N++ 中性，慢模式是端到端主因。</li>
<li><b>A_main 未改善</b>（{S['on']['metrics']['A_main']['p50']} vs R10 119.0）⇒ 本轮收益只在渲染层，不能宣称「新核端到端收益」。</li>
<li><b>fallback 覆盖 UNDECIDABLE</b>：<code>--force-fallback</code> 注入/readback=true，但 <code>honored=false</code>（样本 STALL，路径 unknown）；未取得 n&gt;160 的真实/强制样本，不得伪造。</li>
<li><b>A/B 切臂缺陷（器械）</b>：同实例 AB 模式在 OFF→ON 切臂后目标节点 DOM flip 未被观测（waiting_flip STALL）；ON/OFF 顺序矩阵数据保留并披露漂移。属器械/切换缺陷，不写成产品红。</li>
<li>残余：慢模式的成分（渲染层 post-commit 长任务/流式竞争/第二次 commit）需下一轮定位；本轮不无限重试。</li>
</ul>

<h2>7. 红先证 / 器械自检 / 环境</h2>
<ul>
<li>红先证：缺 <code>frame_emit</code> ⇒ <code>AssertionError: R13 metric A_main missing</code>；40ms 加性误差 ⇒ <code>r13_identity_exceeds_tolerance</code>；全字段 ⇒ pass（F40，见 <code>r13/harness/red_first/**</code>）。</li>
<li>器械自检：注入 nonce 核侧可检索、目标 DOM 锚点命中、端口 owner=dev-51（live 样本满足；静态接线另记）。</li>
<li>环境：dev-51（5224/9384/23384）；共享核 4096(29028)/桥 8770(17960) 只读 attach 未重启；23333(32184) 未触；每案前 trim 空闲 working set（不降阈值）；F40 唯一入口，单案 ≤120s、片 ≤300s。</li>
<li>GN-004：见 §8（不得自批闭合）。</li>
</ul>

<h2>8. 产物 / 证据</h2>
<ul>
<li>本报告：<code>test_reports/f34/r13/F02_TERMINATION_REPORT_ROUND13.html</code>；汇总：<code>R13_SUMMARY.json</code>；统计：<code>stats_r13.json</code></li>
<li>决策回填：<code>test_reports/f34/r12_equiv3/decision/R13.json</code> → <code>R1_R13_PERFORMANCE.{{csv,html}}</code></li>
<li>逐样本：<code>r13/out/r13_on_single_*</code>、<code>r13/out/r13_off_single_*</code>；F40：<code>r13/f40/**</code>；装置：<code>r13/harness/**</code></li>
<li>N++ 代码：<code>modules/模块12_集群树可视化/src/**</code> + cherry <code>ClusterTreeTrigger.tsx</code>（默认 OFF，开关 <code>__eureka_r13_nplus</code>）</li>
</ul>
<div class="small">自包含：无外链/脚本。未把 NOT_MET 写成通过；未自批闭合；未伪造 fallback 数据。</div>
</div></body></html>'''
open(OUT, 'w', encoding='utf-8').write(html_doc)
print('wrote', OUT, len(html_doc))
