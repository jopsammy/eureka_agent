# -*- coding: utf-8 -*-
"""W80 终版 HTML 报告构建器：读入 assets/fig1..fig12，base64 内嵌，产出单文件报告。
不联网、不外链；图片全部内联。仅写 E15 目录。"""
import base64
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
OUT = os.path.join(HERE, "FINAL_REPORT_W80.html")

FIGS = {
    "FIG1": "fig1_timeline.png",
    "FIG2": "fig2_objective.png",
    "FIG3": "fig3_o5_scale.png",
    "FIG4": "fig4_signal_lift.png",
    "FIG5": "fig5_v1v2.png",
    "FIG6": "fig6_threads.png",
    "FIG7": "fig7_realperf.png",
    "FIG8": "fig8_channelA.png",
    "FIG9": "fig9_redteam.png",
    "FIG10": "fig10_acceptance.png",
    "FIG11": "fig11_sparsity.png",
    "FIG12": "fig12_form.png",
}


def data_uri(name):
    path = os.path.join(ASSETS, name)
    with open(path, "rb") as f:
        raw = f.read()
    b64 = base64.b64encode(raw).decode("ascii")
    return "data:image/png;base64," + b64


HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>cui-panguan 终版研究报告（W80）· F1-v2 与 O5 遗憾</title>
<style>
  :root {
    --ink: #1a1a1a; --muted: #555; --line: #d0d0d0; --accent: #1f4e79;
    --accent-soft: #eaf1f8; --warn: #8a5a00; --warn-soft: #fff6e0;
    --code-bg: #f4f4f4; --table-head: #1f4e79; --table-zebra: #f7f9fb;
  }
  * { box-sizing: border-box; }
  html { scroll-behavior: smooth; }
  body {
    font-family: "Microsoft YaHei", "PingFang SC", "SimHei", "Segoe UI", sans-serif;
    color: var(--ink); line-height: 1.72; margin: 0 auto; max-width: 1080px;
    padding: 32px 40px 80px; background: #fff; font-size: 15px;
    -webkit-font-smoothing: antialiased;
  }
  header.doc-head { border-bottom: 3px solid var(--accent); padding-bottom: 18px; margin-bottom: 26px; }
  header.doc-head h1 { font-size: 27px; margin: 0 0 8px; color: var(--accent); letter-spacing: 0.5px; }
  header.doc-head .sub { color: var(--muted); font-size: 14px; margin: 2px 0; }
  header.doc-head .meta-chip {
    display: inline-block; background: var(--warn-soft); color: var(--warn);
    border: 1px solid #e7cf96; border-radius: 4px; padding: 2px 9px;
    font-size: 12.5px; margin-top: 8px; margin-right: 6px;
  }
  h2 { font-size: 21px; color: var(--accent); border-left: 5px solid var(--accent);
       padding-left: 12px; margin: 42px 0 14px; scroll-margin-top: 14px; }
  h3 { font-size: 17px; color: #12395c; margin: 24px 0 10px; }
  h4 { font-size: 15px; color: #12395c; margin: 18px 0 8px; }
  p { margin: 10px 0; }
  a { color: var(--accent); text-decoration: none; }
  a:hover { text-decoration: underline; }
  ul, ol { margin: 10px 0; padding-left: 26px; }
  li { margin: 5px 0; }
  code { background: var(--code-bg); font-family: "Cascadia Mono", "Consolas", monospace;
         font-size: 13px; padding: 1px 5px; border-radius: 3px; }
  pre { background: var(--code-bg); border: 1px solid var(--line); border-radius: 5px;
        padding: 12px 14px; overflow-x: auto; font-size: 13px; line-height: 1.55; }
  pre code { background: none; padding: 0; }
  blockquote { border-left: 4px solid #b9c8d8; background: var(--accent-soft);
               margin: 14px 0; padding: 10px 16px; color: #333; font-size: 14px; }
  table { width: 100%; border-collapse: collapse; margin: 18px 0; font-size: 13.5px; }
  caption { caption-side: top; text-align: left; font-weight: 700; color: #12395c;
            font-size: 14px; padding-bottom: 7px; }
  caption .unit { font-weight: 400; color: var(--muted); font-size: 12.5px; }
  th, td { border: 1px solid var(--line); padding: 7px 9px; text-align: center; vertical-align: middle; }
  thead th { background: var(--table-head); color: #fff; font-weight: 600; border-color: #2c5d8c; }
  tbody tr:nth-child(even) { background: var(--table-zebra); }
  tbody tr:hover { background: #eef4fa; }
  td.l, th.l { text-align: left; }
  figure { margin: 24px 0; text-align: center; border: 1px solid var(--line);
           border-radius: 6px; padding: 14px; background: #fcfcfd; }
  figure img { max-width: 100%; height: auto; }
  figcaption { margin-top: 10px; font-size: 13px; color: var(--muted); line-height: 1.55; }
  figcaption b { color: #12395c; }
  .src { font-size: 12px; color: #6b6b6b; }
  .badge { display: inline-block; font-size: 11.5px; border-radius: 3px; padding: 1px 7px;
           margin: 0 3px 0 0; border: 1px solid #b9c8d8; background: #eef4fa;
           color: #1f4e79; vertical-align: middle; font-weight: 600; }
  .badge.w { border-color: #e7cf96; background: var(--warn-soft); color: var(--warn); }
  .badge.g { border-color: #b6d7b9; background: #eef7ef; color: #2e7d32; }
  .badge.n { border-color: #c9c9c9; background: #f0f0f0; color: #555; }
  .callout { border: 1px solid #d8c48c; background: var(--warn-soft);
             border-radius: 6px; padding: 12px 16px; margin: 18px 0; font-size: 14px; }
  .callout b { color: var(--warn); }
  nav.toc { background: #f6f8fb; border: 1px solid var(--line); border-radius: 8px;
            padding: 18px 26px; margin: 26px 0 10px; }
  nav.toc h2 { border: none; padding-left: 0; margin: 0 0 12px; font-size: 18px; }
  nav.toc ol { columns: 2; column-gap: 40px; margin: 0; padding-left: 20px; }
  nav.toc li { margin: 4px 0; break-inside: avoid; }
  .kpi-row { display: flex; gap: 14px; flex-wrap: wrap; margin: 16px 0; }
  .kpi { flex: 1 1 180px; border: 1px solid var(--line); border-top: 4px solid var(--accent);
         border-radius: 6px; padding: 12px 16px; background: #fcfdff; }
  .kpi .num { font-size: 22px; font-weight: 700; color: var(--accent); }
  .kpi .lbl { font-size: 12.5px; color: var(--muted); margin-top: 3px; }
  .hr { border: 0; border-top: 1px dashed var(--line); margin: 30px 0; }
  .footnote { font-size: 12.5px; color: var(--muted); }
  .qbox { border: 1px solid #c9d8e8; border-radius: 8px; padding: 4px 20px 14px;
          margin: 18px 0; background: #fbfdff; }
  .qbox h3 { border-bottom: 1px dashed var(--line); padding-bottom: 8px; }
  @media print {
    body { max-width: 100%; padding: 0; font-size: 11.5px; line-height: 1.5; color: #000; }
    header.doc-head h1 { font-size: 20px; }
    h2 { font-size: 15px; margin: 18px 0 8px; page-break-after: avoid; border-left-width: 4px; }
    h3 { font-size: 13px; page-break-after: avoid; }
    nav.toc { page-break-after: always; }
    table { font-size: 10.5px; page-break-inside: avoid; }
    th, td { padding: 4px 5px; }
    figure { page-break-inside: avoid; border: 1px solid #bbb; }
    figure img { max-height: 420px; }
    a { color: #000; text-decoration: none; }
    .kpi { page-break-inside: avoid; }
    a[href^="#"]::after { content: ""; }
    thead { display: table-header-group; }
    tr { page-break-inside: avoid; }
  }
</style>
</head>
<body>

<header class="doc-head">
  <h1>cui-panguan 终版研究报告（W80）</h1>
  <div class="sub">F1-v2 上线 · 主判据改 O5 遗憾 · 两处真 bug 修复 · 供最终验收</div>
  <div class="sub">读者：产品负责人｜前序报告：<code>E9\CUI_RESEARCH_REPORT.html</code>（W45–W56）、<code>E11\CONVERGENCE_REPORT_W58.html</code>（W58/W59）、<code>E13\FULL_RESEARCH_REPORT_W71.html</code>（W1–W71）｜本报告覆盖 W72–W79</div>
  <div>
    <span class="meta-chip">claim 上限：model-conditional</span>
    <span class="meta-chip">不宣称产品级</span>
    <span class="meta-chip">因果性未宣称</span>
    <span class="meta-chip">不宣称整体收口</span>
  </div>
</header>

<nav class="toc">
  <h2>目录</h2>
  <ol>
    <li><a href="#sec0">§0　60 秒结论</a></li>
    <li><a href="#sec1">§1　全局回顾：三次转向</a></li>
    <li><a href="#sec2">§2　手记意图与三处变更</a></li>
    <li><a href="#sec3">§3　最终方法论</a></li>
    <li><a href="#sec4">§4　关键实验与结论</a></li>
    <li><a href="#sec5">§5　决定性数字</a></li>
    <li><a href="#sec6">§6　九项验收表</a></li>
    <li><a href="#sec7">§7　两个真 bug 与修复</a></li>
    <li><a href="#sec8">§8　目标语义裁决</a></li>
    <li><a href="#sec9">§9　残余与风险</a></li>
    <li><a href="#sec10">§10　验收建议</a></li>
    <li><a href="#sec11">§11　附录</a></li>
  </ol>
</nav>

<!-- ============================================================ §0 -->
<h2 id="sec0">§0　60 秒结论</h2>
<ol>
  <li><b>收口范围：</b>本报告收 W72–W79 的规模 / 目标 / 信号 / 线程 / 接线 / 两 bug，供最终验收。<span class="src">[W72–W79]</span></li>
  <li><b>三次转向：</b>度量（W45）→ 画布（W53）→ 目标（W72-D：O1 覆盖 → O5 遗憾）。<span class="src">[W45/W53/W72-D]</span></li>
  <li><b>主判据改 O5 后 q 大幅胜出：</b>v2 相对 S-DP +51.4%（1e4）/ +62.0%（1e5），相对 v1 +52.2% / +69.9%。<span class="src">[W74]</span></li>
  <li><b>默认臂切换：</b>由结构表 / S0 切到 F1-v2，fail-closed 可回 S0；真实路径通道 A 20/20，红队 24/24（进程内）。<span class="src">[W76/W77/W78]</span></li>
  <li><b>两真 bug 已修：</b><code>--baseline-prefix</code> 与桥事件归一化；不修则真实 stock 路径零 step 打点。<span class="src">[W79/W77]</span></li>
  <li><b>边界：</b>O5 仅 v5 合成 / 估计器级、live 无 oracle 不可测；真实回合仅 1 个；不宣称产品级。<span class="src">[W74/W75]</span></li>
</ol>

<!-- ============================================================ §1 -->
<h2 id="sec1">§1　全局回顾：三次转向</h2>
<p>前序报告已把早期器械、推导与候选策略讲透（<span class="src">E9：探索过程 W45–W56；E11：W58/W59 收敛与产品形态；E13：W1–W71 全量</span>），本报告只对它们做摘要引用，不重复展开。本节只给三次<b>改变了问题本身</b>的转向；W80 的数字与结论以本报告为准。</p>

<table>
  <caption>表 1　三次转向（结论 + 出处）<span class="unit">｜W80 终版口径</span></caption>
  <thead><tr><th class="l">转向</th><th class="l">从 → 到</th><th class="l">为什么要转（一句话）</th><th class="l">出处</th></tr></thead>
  <tbody>
    <tr><td class="l"><b>度量</b></td><td class="l">存在性（“有没有打点”）→ 丢失量 L（“崩溃时最多丢多少”）</td><td class="l">存在性口径把“打了点但离崩溃很远”算作安全、掩盖长间隔；不改度量，d 无法表达。</td><td class="l">W45 · <code>E9 / E5 PLAN_AUDIT_W45.md</code></td></tr>
    <tr><td class="l"><b>画布</b></td><td class="l">n=19 小画布 → n=400 → n=1600</td><td class="l">小画布上的增益是抽样膨胀；扩样后效应量显著收缩，决策必须在足够画布上做。</td><td class="l">W53 · <code>E11 / E7 SCALE_W53.md</code></td></tr>
    <tr><td class="l"><b>目标</b></td><td class="l">O1 覆盖（有没有覆盖到）→ O5 遗憾（相对 oracle 前沿的缺口，定义即 X*）</td><td class="l">覆盖在 d 处饱和且尾部盲；遗憾口径把价值缺口与成本浪费双侧计入，最贴 X*。</td><td class="l">W72-D · <code>OBJECTIVES_W72D.md §3/§4/§6</code></td></tr>
  </tbody>
</table>

<p>一句话概括：早期“q 被结构表支配”的结论，是在<b>覆盖口径 + 小真实规模 + 含噪声 Tier-2 信号</b>下得到的；W72-D 把主判据改为 O5（遗憾）后，W73/W74 在合成规模与大 L 上把结论<b>翻转</b>为 q 大幅胜出（详见 §4、§5）。这不是推翻旧测量，而是换了一个更贴 X* 的判据后，量纲与结论随之改变。</p>

<figure>
  <img src="@@FIG1@@" alt="W1 到 W79 关键转折时间线">
  <figcaption><b>图1　W1→W79 关键转折时间线。</b>W45 度量纠偏、W53 画布扩大、W72-D 目标改 O5、W74 v2 上线、W76 默认开、W79 stock bug 修复，是后续所有实验的分水岭。<span class="src">（来源：W45/W53/W72-D/W74/W76/W79 任务卡；逐字取值，[取自报表]）</span></figcaption>
</figure>

<!-- ============================================================ §2 -->
<h2 id="sec2">§2　手记意图与三处变更</h2>
<p>人类手记（<code>cui-panguan手写笔记.md</code>）是本线的权威意图，已由 <code>VISION.md §10.1</code> 结构化转录。它带来三处<b>方向性</b>变更，W72 之后全部实验都在这三条约束下推进。</p>

<div class="qbox">
<h3>变更一：d 不再作为产品输入（只保留“检测延迟 / 事后距离量”语义）</h3>
<blockquote>“d 作为理想物理量，直接决定 1/(d+1) 这个保护上限；以此作输入几乎就不需要算法，就是一个计算器……d 作为输入参数其实是不及格的。”（手记 §106；转录 VISION §10.1-1）</blockquote>
<p>理由：① 把 d 当输入，策略退化成计算器，q 变得无关；② 把灾难责任与风险重新推回操作员。d 之后只用于<b>描述检测延迟、事后评价抗灾距离</b>，不作 K 的量化替代。</p>
</div>

<div class="qbox">
<h3>变更二：目标改为可机械断言的“代理信号到达率”</h3>
<blockquote>“把输入从‘灾’换成‘灾风险行为’——用已知可机械化断言的信号作为灾的代理，来逼近 X*。”（手记 §115；转录 VISION §10.1-2）</blockquote>
<p>产品<b>不定义灾、不定义“成功抗灾”</b>；承诺对象收窄为“<b>按预测的信号到达率布点</b>”。q 是“代理信号的到达率”，不是“灾的概率”；claim 上限统一 <code>model-conditional</code>。</p>
</div>

<div class="qbox">
<h3>变更三：放弃价值判断</h3>
<blockquote>“目标函数 = 信号概率。我们放弃对价值本身的判断……价值不进入目标函数；不做价值分档，也不做价值加权。”（手记 §159–§162；转录 VISION §10.1-3）</blockquote>
<p>因此早期价值加权口径下的 <b>+13.57 / +22.50 / +39.45pp 只作备查，不进产品</b>。第一代 ε=α=0.1：ε 是价值缺口（相对上帝参照最多差一成），α 是保护失败率（保护下界 ≥1−α），二者不是同一个量、也不是定律<span class="src">（手记 §113）</span>。</p>
</div>

<!-- ============================================================ §3 -->
<h2 id="sec3">§3　最终方法论</h2>
<p>最终形态是 <code>ℱ₁ v2</code>：把信号到达率建成可在线更新的点过程，再按“相对 oracle 前沿的遗憾”验收。四块拼起来如下。</p>

<h3>3.1 强度模型：Hawkes 递归（O(1)）+ 有界窗口</h3>
<p>强度用 Hawkes 递归衰减，参数 <code>μ=0.05, α=0.8, β=0.5</code>；递归展开使<b>每个核步只做 O(1) 的状态 roll</b>，不需要回扫历史。强度窗口有界 <code>H=3</code>，保证单步成本与历史长度无关。<span class="src">[F1_SPEC / W64 / W75]</span></p>

<h3>3.2 Tier-1 剪枝：只留稀有前兆</h3>
<p>在 W72-B 的可观测性审计基础上做 Tier-1 剪枝：<b>保留 S2 / S6，删除 S3 / S4 / S5，新增 dur_anom / deny_retry</b>。理由见 §4「W72-B」：S3 是反前兆、S4 与 S3 高度冗余、S5 无独立增益。剪枝把基率压到 2–7%，是“稀疏”的来源。</p>

<h3>3.3 λ→p 校准与固定点硬界</h3>
<p>强度 λ 到概率 p 用 <code>HawkesCalibrator</code> 做在线 Beta 校准；离线用真实 trace 求 ECE / slope 检验校准质量（W74）。<b>固定点硬界不可减</b>：三族五时点 + 人类回合起点始终保留，F1 只在其间增加 step 点、不替换固定点。</p>

<h3>3.4 验收口径与架构</h3>
<p>验收 = <b>O5 遗憾</b>：相对 oracle <code>(V,C)</code> 前沿的缺口，价值缺口与成本浪费<b>双侧罚</b>。<span class="src">[OBJECTIVES_W72D §6]</span> 架构二选一落地：<b>B3</b> = 双线程无锁环、事件驱动；<b>B4</b> = 独立进程、覆盖率 100%。生产默认走 B3 的活体线程形态（W75/W76）。</p>

<figure>
  <img src="@@FIG12@@" alt="F1-v2 最终形态结构">
  <figcaption><b>图12　F1-v2 最终形态。</b>Hawkes 递归（μ=0.05, α=0.8, β=0.5）+ Tier-1 剪枝 + 有界 H=3 窗口 + 在线 Beta 校准；固定点硬界不可减。<span class="src">（来源：W64/W75/W76/F1_SPEC 任务卡；逐字取值，[取自报表]）</span></figcaption>
</figure>

<figure>
  <img src="@@FIG6@@" alt="线程架构 B0/B1/B3/B4 吞吐与覆盖率">
  <figcaption><b>图6　线程架构对比。</b>B0 基线 3.59M/s；B1 忙循环 0.78M/s；B4 独立进程 1.23M/s、p99 1.1µs、覆盖 100%、dropped 0；B3 事件驱动 994k/s、零分配、覆盖 0.546。忙循环 0.4344（≈0.43×）为 native-anchor B1/B0（原生 F1Policy 锚 43168.5/99363.8），<b>非</b>架构桶 B1/B0。<span class="src">（来源：W72-E table/summary；逐字取值，[取自报表]）</span></figcaption>
</figure>

<!-- ============================================================ §4 -->
<h2 id="sec4">§4　关键实验与结论（逐波）</h2>
<p>下表逐波给出“做了什么 → 结论 → 关键数字 → 出处”。数字逐字取自各波报告表格；本报告未从原始 JSON 复算者标 <code>[取自报表]</code>。</p>

<table>
  <caption>表 2　W72–W79 逐波结论<span class="unit">｜数字逐字取自各波报告，未复算者标 [取自报表]</span></caption>
  <thead><tr><th>波次</th><th class="l">实验</th><th class="l">结论</th><th class="l">关键数字</th><th class="l">出处</th></tr></thead>
  <tbody>
    <tr><td>W72-A</td><td class="l">规模律</td><td class="l">O-exp 存在交叉点；O-cov 恒无交叉（覆盖口径不随规模翻转）</td><td class="l">O-exp 交叉 N*≈2.7×10³（独立 2–3×10³）；饱和 ≈20%；Spearman 0.943；ceiling 20.7%；learning gap ∝ L^−0.71</td><td class="l"><code>W72-A summary</code></td></tr>
    <tr><td>W72-D</td><td class="l">目标语义</td><td class="l">O1 循环、O2 需 E[L]-子、O3 结构恒优、O4 自证不可作验收尺；O5=定义即 X*，最不循环</td><td class="l">O1 覆盖（均匀 hazard）；O2 均值；O3 尾部；O4 自证；O5 遗憾（残余=模拟 𝒢）；推荐主判据 O5</td><td class="l"><code>OBJECTIVES_W72D §3/§4/§6</code></td></tr>
    <tr><td>W72-B</td><td class="l">信号层 v2</td><td class="l">剪枝定档；四表示近似等价；结构表 P=1.0 支配不可破</td><td class="l">S2 5.55×、S6 5.97× 保留；S3 AUC .4625/lift 0.596×（反前兆）降级；S4 与 S3 r=.928 冗余；dur_anom 2.67×、deny_retry 8.35×；rate≈fold≈Hawkes（AUC .755–.760，Hawkes ECE .0028 最低）；survival 在 W_win 反超 .717</td><td class="l"><code>SIGNAL_LAYER_V2_W72B §1/§3/§5</code></td></tr>
    <tr><td>W72-E</td><td class="l">线程架构</td><td class="l">B4 覆盖率最高；B3 零分配事件驱动；忙循环明显掉吞吐</td><td class="l">B0 3.59M/s；B4 1.23M/s、p99 1.1µs、覆盖 100%、dropped 0；B3 994k/s、零分配、覆盖 .546；B1/B0=0.4344</td><td class="l"><code>W72-E table</code></td></tr>
    <tr><td>W73</td><td class="l">集成</td><td class="l">O5 随规模交叉；v1 含噪声信号使 E[L] 虚高、O5 更差</td><td class="l">O5 N*≈1.9×10³；L≥1e5 饱和 60–65%，1e7 82%（n=4）；E[L]≈20%；E[p]=.0704（‖dev‖.0024）；v1 使 E[L] 虚高 51% 但 O5 差 −24~−41%；Δ(X̂) 大 L ≈.0035–.0067</td><td class="l"><code>INTEGRATED_W73</code></td></tr>
    <tr><td>W74</td><td class="l">v2 上线</td><td class="l">真实 trace 上 v2 校准更好（ECE 更低）；O5 大幅胜出</td><td class="l">v1 AUC .7212/ECE .0046/slope 1.147/E[p] .0218；v2 .6723/.0030/1.477/.0233；O5 v2 vs S-DP +51.4%(1e4)/+62.0%(1e5)，vs v1 +52.2%/+69.9%；红先 9/9、pytest 24 passed</td><td class="l"><code>SIGNAL_V2_DEF §5/§6；V2_ROLLOUT_W74</code></td></tr>
    <tr><td>W75</td><td class="l">活体线程</td><td class="l">真实会话跑通 B3；step 点稀疏符合 p≈2%；固定点不减</td><td class="l">会话 <code>ses_ojrdxtnlgxcbsqhfbfccexat</code> 捕获 S2_exit_nonzero；step 打点 0（p≈2%）；turn 固定点 1 且与 S0 集合一致；学习线程 CPU 0.28s、dropped 0、restore_ok=true；bridge p50/p99 4.80/20.82ms、kernel 10.22/42.35ms；回归 32 passed</td><td class="l"><code>LIVE_E2E_W75</code></td></tr>
    <tr><td>W76</td><td class="l">默认开启</td><td class="l">默认臂切 F1-v2；fail-closed 三态 + 一键关；固定点不减</td><td class="l">fail-closed 三态（缺失/损坏/版本不符）+ <code>EUREKA_F1_DISABLE=1</code>；live 3 决策 + 1 step 打点（arm_id=F1-v2）；单元 9 对 + 真实栈 7 对红先；全 electron 栈 BLOCKED(resource：avail 4429&lt;6144)</td><td class="l"><code>DEFAULT_ON_W76</code></td></tr>
    <tr><td>W77</td><td class="l">真实通道 A</td><td class="l">真实路径全项通过；修桥事件归一化</td><td class="l">20/20（L0 5 / L1 6 / L2 2 / L3 1 / L4 1 / L5 5）；真实会话 <code>ses_vfyfyfj2voi3ioittbpd2qd3</code> arm=F1-v2</td><td class="l"><code>W77 summary/detail</code></td></tr>
    <tr><td>W78</td><td class="l">红队</td><td class="l">进程内 24/24（阳检出 + 阴通过）；adapter 受资源阻断</td><td class="l">24 案（A–H 各 3）；in-process 24/24；adapter 正式取证 PASS 8 / BLOCKED 16(resource) / FAIL 0 / UNDECIDABLE 0；独立脚本 10/10</td><td class="l"><code>REDTEAM_V2_W78</code></td></tr>
    <tr><td>W79</td><td class="l">stock bug 修复</td><td class="l">补 <code>--baseline-prefix</code>；stock 路径恢复 step 打点</td><td class="l">stock L2 2 / L3 1 / L4 1 全 PASS；RED(无 baseline) step=0、GREEN(stock) step=1 arm=F1-v2；真实会话 <code>ses_wggdv34eca6qdbhnc27ecqws</code></td><td class="l"><code>W79 detail</code></td></tr>
  </tbody>
</table>

<p><b>目标语义的落点（O5）。</b>O5 定义为相对 oracle <code>(V,C)</code> 前沿的遗憾、双侧罚，因此“定义即 X*”的循环度最低；它的唯一残余是“用 𝒢 模拟真实灾生成”，所以 O5 只在声明画布 / 生成器内成立（<code>model-conditional</code>），不外推真实世界。<span class="src">[OBJECTIVES_W72D §6]</span></p>

<figure>
  <img src="@@FIG2@@" alt="O1-O5 目标语义对比">
  <figcaption><b>图2　五种目标语义对比。</b>O1 覆盖在 d 处饱和、尾部盲；O2 均值掩盖稀有巨灾；O3 尾部结构恒优；O4 内嵌 q 自证欺骗；O5 定义即 Δ(X,𝒢)，最贴 X*。<span class="src">（来源：OBJECTIVES_W72D / CROSS_TABLE 非均匀态；逐字取值，[取自报表]）</span></figcaption>
</figure>

<figure>
  <img src="@@FIG5@@" alt="v1 与 v2 的 O5 对照">
  <figcaption><b>图5　v1 vs v2（O5 口径）。</b>v2 相对 S-DP +51.4%（1e4）/ +62.0%（1e5），相对 v1 +52.2% / +69.9%；真实 trace 上 v2 ECE .0030 优于 v1 .0046。<span class="src">（来源：V2_ROLLOUT_W74 / SIGNAL_V2_DEF §5/§6；逐字取值，[取自报表]）</span></figcaption>
</figure>

<!-- ============================================================ §5 -->
<h2 id="sec5">§5　决定性数字</h2>
<div class="kpi-row">
  <div class="kpi"><div class="num">+51.4% / +62.0%</div><div class="lbl">O5：v2 相对 S-DP（1e4 / 1e5）<span class="src">[W74]</span></div></div>
  <div class="kpi"><div class="num">1.9×10³</div><div class="lbl">O5 交叉规模 N*<span class="src">[W73]</span></div></div>
  <div class="kpi"><div class="num">≈20%</div><div class="lbl">E[L] 饱和（rate-v2 19.1–20.0%）<span class="src">[W73]</span></div></div>
  <div class="kpi"><div class="num">24/24</div><div class="lbl">红队 in-process<span class="src">[W78]</span></div></div>
</div>

<h3>5.1 目标（O5）</h3>
<ul>
  <li>O5：v2 相对 S-DP +51.4%（1e4）/ +62.0%（1e5）；交叉规模 1.9×10³；1e7 处 82%。<span class="src">[W74/W73]</span></li>
  <li>E[L]：≈20% 饱和（rate-v2 19.1–20.0%）。<span class="src">[W73 §1.2/§2]</span></li>
</ul>

<h3>5.2 信号</h3>
<ul>
  <li>S3 为反前兆：lift 0.596×（AUC .4625 &lt; 0.5）；dur_anom 2.67×；deny_retry 8.35×。<span class="src">[W72-B]</span></li>
</ul>

<h3>5.3 性能</h3>
<ul>
  <li>核步决策 p99 34–42µs；O(1) 递归 1,517,968 步 0 IO；学习线程 0.4% CPU / 0.28s。<span class="src">[W69/W75]</span></li>
</ul>

<h3>5.4 稀疏</h3>
<ul>
  <li>E[p] 2–7%；实测 p≈2%。<span class="src">[W73/W74/W75]</span></li>
</ul>

<h3>5.5 通道 A / 红队</h3>
<ul>
  <li>通道 A 20/20（真实）+ W79 stock PASS；红队 24/24（进程内）。<span class="src">[W77/W79/W78]</span></li>
</ul>

<figure>
  <img src="@@FIG3@@" alt="O5 随规模变化曲线">
  <figcaption><b>图3　O5 随规模（L）曲线。</b>交叉 N*≈1.9×10³；L≥1e5 饱和 60–65%，1e7 处 82%（n=4）；叠加 W74 的 v2-anom。<span class="src">（来源：O5 曲线（任务卡逐字）+ W74 v2-anom；[取自报表]）</span></figcaption>
</figure>

<figure>
  <img src="@@FIG4@@" alt="各信号 lift 与冗余">
  <figcaption><b>图4　信号 lift 与冗余。</b>S2 5.55×、S6 5.97× 保留；S3 lift 0.596×（反前兆）、S4 与 S3 r=.928 冗余，均被剪枝；dur_anom 2.67×、deny_retry 8.35× 新增。<span class="src">（来源：SIGNAL_LAYER_V2_W72B §1/§3；逐字取值，[取自报表]）</span></figcaption>
</figure>

<figure>
  <img src="@@FIG7@@" alt="真实栈性能 p99 与 CPU">
  <figcaption><b>图7　真实栈性能。</b>每核步决策 p99 34–42µs；学习线程 0.4% CPU / 0.28s；1,517,968 步 0 IO。<span class="src">（来源：W69 / W75 任务卡；逐字取值，[取自报表]）</span></figcaption>
</figure>

<figure>
  <img src="@@FIG11@@" alt="策略稀疏性 E[p] 与实测 p">
  <figcaption><b>图11　策略稀疏性。</b>E[p] 2–7%，实测 p≈2%；稀疏由基率决定，非策略强行压制。<span class="src">（来源：W73 §3；逐字取值，[取自报表]）</span></figcaption>
</figure>

<!-- ============================================================ §6 -->
<h2 id="sec6">§6　九项验收表</h2>
<p>状态用文字徽标：<span class="badge g">通过</span><span class="badge w">注意</span><span class="badge n">未闭合</span>。每项给“状态 / 证据 / 残余”。</p>

<table>
  <caption>表 3　九项验收（状态—证据—残余）<span class="unit">｜残余如实登记，不宣称整体收口</span></caption>
  <thead><tr><th>#</th><th class="l">验收项</th><th>状态</th><th class="l">证据</th><th class="l">残余</th></tr></thead>
  <tbody>
    <tr><td>1</td><td class="l">正式产品化</td><td><span class="badge g">通过</span></td><td class="l">默认 F1-v2 + producer + start_dev + fail-closed（W76）</td><td class="l">全 electron UI 未起</td></tr>
    <tr><td>2</td><td class="l">ℱ₁ 较优贝叶斯 / 类贝叶斯计算方式</td><td><span class="badge g">通过</span></td><td class="l">Hawkes 递归 + λ→p 校准（W74）</td><td class="l">参数未扫</td></tr>
    <tr><td>3</td><td class="l">学习行为工程化</td><td><span class="badge g">通过</span></td><td class="l">六类剪枝 + 2 新增 + 活体线程（W72-B/W75）</td><td class="l">dur_anom 在线为固定地板代理</td></tr>
    <tr><td>4</td><td class="l">架构与主线程 / 核 / 桥 / UI 独立</td><td><span class="badge g">通过</span></td><td class="l">B3/B4 事件驱动（W72-E/W75）</td><td class="l">真实栈并发因果无损未做 A/B</td></tr>
    <tr><td>5</td><td class="l">评估 X* 逼近度</td><td><span class="badge w">注意</span></td><td class="l">O5 +51.4/+62.0%（W74 v5 生成器）</td><td class="l">仅估计器级 / 合成，live 无 oracle 不可测 O5</td></tr>
    <tr><td>6</td><td class="l">性能代价可测</td><td><span class="badge g">通过</span></td><td class="l">p99 34–42µs、1.52M 步 0 IO、0.28s/0.4% CPU（W69/W75）</td><td class="l">核步级 p99 有 / 无对照无端点</td></tr>
    <tr><td>7</td><td class="l">策略确实稀疏</td><td><span class="badge g">通过</span></td><td class="l">E[p] 2–7%、实测 p≈2%（W74/W75/W76）</td><td class="l">E[p] 由基率决定，非策略压制</td></tr>
    <tr><td>8</td><td class="l">完整接线</td><td><span class="badge g">通过</span></td><td class="l">臂 + producer + 活体 + 真实回合 + stock bugfix（W76/W77/W79）</td><td class="l">全栈 UI 未起</td></tr>
    <tr><td>9</td><td class="l">通道 A + 红队</td><td><span class="badge g">通过</span></td><td class="l">W68 24/24、W77 20/20、W79 L2–L4 PASS、红队 24/24（W78）</td><td class="l">adapter 16 案因资源 BLOCKED（in-process 24/24）</td></tr>
  </tbody>
</table>

<figure>
  <img src="@@FIG10@@" alt="九项验收状态概览">
  <figcaption><b>图10　九项验收状态概览。</b>八项通过、一项注意（评估 X* 逼近度）；残余逐项见上表。<span class="src">（来源：手记 §117–130 + W72–W79 任务卡；逐字取值，[取自报表]）</span></figcaption>
</figure>

<figure>
  <img src="@@FIG8@@" alt="通道 A 结果分布">
  <figcaption><b>图8　通道 A 结果。</b>W77 真实路径 20/20（L0 5 / L1 6 / L2 2 / L3 1 / L4 1 / L5 5）；W79 stock L2–L4 PASS。<span class="src">（来源：W68 / W77 / W79 任务卡；逐字取值，[取自报表]）</span></figcaption>
</figure>

<figure>
  <img src="@@FIG9@@" alt="红队 24 案结果">
  <figcaption><b>图9　红队 24 案。</b>in-process 24/24（阳检出 + 阴通过）；adapter 正式取证 PASS 8 / BLOCKED 16(resource) / FAIL 0 / UNDECIDABLE 0；独立脚本 10/10。<span class="src">（来源：REDTEAM_V2_W78；逐字取值，[取自报表]）</span></figcaption>
</figure>

<!-- ============================================================ §7 -->
<h2 id="sec7">§7　两个真 bug 与修复</h2>
<p>两个 bug 都是“<b>默认臂看似启用、真实 stock 路径却零 step 打点</b>”的成因；不修则会显著削弱回合内保护收益。以下写清机制与“不修会怎样”。</p>

<div class="qbox">
<h3>Bug 1　<code>--baseline-prefix</code> 缺失（W79）</h3>
<p><b>机制：</b><code>start_dev._spawn_cui_producer</code> 未传 <code>--baseline-prefix</code> → producer <code>_baseline_covered=False</code> → prokaryon post-exec <code>tool.call</code>（pre_exec=False）在新建文件上降级为 <code>pre_image_unavailable:write</code> → 不产 F1-v2 step checkpoint。</p>
<p><b>修复：</b>stock spawn 默认 baseline=sandbox。</p>
<p><b>验证：</b>W79 L2.1 RED（无 baseline）step=0 / GREEN（stock）step=1 arm=F1-v2。</p>
<p><b>不修会怎样：</b>产品默认臂“看似启用”，真实 stock 路径却永不落 step 点，F1 只剩 turn 点，<b>回合内保护收益消失</b>。</p>
</div>

<div class="qbox">
<h3>Bug 2　桥事件归一化缺失（W75/W77 暴露）</h3>
<p><b>机制：</b>桥全局 <code>/api/event</code> 透传 durable 工具帧 <code>session.next.tool.called</code> / <code>session.next.tool.success</code>，但 producer 的 normalize_event 只认 opencode part 与 prokaryon <code>tool.call</code> / <code>tool.result</code> → stock spawn 订阅全局流时收到该族却归一为空 → 无工具事件 → 无 step checkpoint。</p>
<p><b>修复：</b>normalize_event 增补该族（语义同 prokaryon，pre_exec=False，before image 由启动基线 / 上一窗口 after 重建）。</p>
<p><b>不修会怎样：</b>即便 baseline-prefix 修好，stock 路径仍拿不到工具事件，仍零 step 打点；<b>两 bug 叠加造成“默认开但零 step”</b>。</p>
</div>

<!-- ============================================================ §8 -->
<h2 id="sec8">§8　目标语义裁决</h2>
<p>主判据必须在“可机械断言、不循环、不自我欺骗”之间取舍。下表是五种候选的对照，以及人类裁决。</p>

<table>
  <caption>表 4　目标语义对照（O1–O5）<span class="unit">｜来源：OBJECTIVES_W72D §5/§6；SIGNAL_V2_DEF 头</span></caption>
  <thead><tr><th class="l">候选</th><th class="l">含义</th><th class="l">问题</th></tr></thead>
  <tbody>
    <tr><td class="l">O1 覆盖</td><td class="l">看是否覆盖到</td><td class="l">在 d 处饱和、尾部盲（S-DP 可留 512 步盲区）</td></tr>
    <tr><td class="l">O2 均值</td><td class="l">看平均损失</td><td class="l">均值掩盖稀有巨灾，需 E[L]-子</td></tr>
    <tr><td class="l">O3 尾部 / min-gap</td><td class="l">看最坏间隔</td><td class="l">结构恒优（不需学习即达上限）</td></tr>
    <tr><td class="l">O4 自证</td><td class="l">用策略自身量自证</td><td class="l">内嵌 q、自证欺骗，<b>不可作验收尺</b></td></tr>
    <tr><td class="l">O5 遗憾</td><td class="l">定义即 Δ(X,𝒢)（价值缺口 + 成本浪费双侧）</td><td class="l">最贴 X*；残余=模拟 𝒢</td></tr>
  </tbody>
</table>

<div class="callout">
<b>人类裁决（2026-12-01）：只用 O5 作主判据</b>；辅助 O1 作可解释、O3 作尾部安全带。<span class="src">[OBJECTIVES_W72D §5/§6；SIGNAL_V2_DEF 头]</span>
</div>

<!-- ============================================================ §9 -->
<h2 id="sec9">§9　残余与风险</h2>
<ol>
  <li><b>live 无法测 O5</b>（无 oracle）：O5 目前只在合成 / 估计器级成立。<span class="src">[W75 §7]</span></li>
  <li><b>核步级 p99 有 / 无对照无端点</b>，当前不可判定。<span class="src">[W75 §7]</span></li>
  <li><b>v2 真实 AUC 略降</b>（.672 vs .721；删 S3 活跃度代理所致，预期权衡）。<span class="src">[W74]</span></li>
  <li><b>真实回合样本少</b>（1 个会话）。<span class="src">[W75]</span></li>
  <li><b>共享核既有 flapping</b>（非本支线所致，需跨线留意）。<span class="src">[W76 §5.2]</span></li>
  <li><b><code>verified/counted</code> 盘上为 null 的消费陷阱</b>（权威在 PublishResult）。<span class="src">[W76 §4；W78 D2]</span></li>
  <li><b>S6/deny_retry 识别依赖 deny 文案</b>（上游改词会漏检）。<span class="src">[W78 §4-4；W74]</span></li>
</ol>

<!-- ============================================================ §10 -->
<h2 id="sec10">§10　验收建议</h2>
<h3>10.1 三项签收条件</h3>
<ol>
  <li><b>接受 claim 上限 = <code>model-conditional</code></b>：O5 仅合成 / 估计器级、live 不可测。<span class="src">[W74/W75]</span></li>
  <li><b>接受真实回合样本少与 v2 AUC 略降为已知权衡。</b><span class="src">[W74/W75]</span></li>
  <li><b>接受红队 adapter 16 案 BLOCKED 需资源满足后复跑</b>（in-process 24/24 已过）。<span class="src">[W78]</span></li>
</ol>

<h3>10.2 三项后续</h3>
<ol>
  <li>avail ≥ 6144 时复跑红队 24 案 adapter + 全 electron stock stack。<span class="src">[W76/W78]</span></li>
  <li>补产品核步计数器 / 代理 oracle，使真实路径可测 O5 与密度。<span class="src">[W75]</span></li>
  <li>S6/deny_retry 改结构化字段（decision/scope），<code>verified/counted</code> 消费语义固化。<span class="src">[W76/W78/W74]</span></li>
</ol>

<!-- ============================================================ §11 -->
<h2 id="sec11">§11　附录</h2>

<h3>11.1 证据索引</h3>
<ul>
  <li>前序总报告：<code>E13\FULL_RESEARCH_REPORT_W71.html</code>（W1–W71）；<code>E9\CUI_RESEARCH_REPORT.html</code>（W45–W56）；<code>E11\CONVERGENCE_REPORT_W58.html</code>（W58/W59）。</li>
  <li>各波记录：<code>E14</code> 下实际存在的 <code>.md</code>——<code>OBJECTIVES_W72D.md</code>、<code>SIGNAL_LAYER_V2_W72B.md</code>、<code>INTEGRATED_W73.md</code>、<code>SIGNAL_V2_DEF.md</code>、<code>V2_ROLLOUT_W74.md</code>、<code>LIVE_E2E_W75.md</code>、<code>DEFAULT_ON_W76.md</code>、<code>REDTEAM_V2_W78.md</code>；W72-A / W72-E / W77 / W79 无独立 <code>.md</code>，以 <code>test_reports\f38\</code> 对应证据目录与任务卡为准。</li>
  <li>运行取证目录：<code>test_reports\</code>（通道 A / 红队 adapter 证据按 run-scoped 目录落地）。</li>
  <li>本报告图表：<code>E15\assets\fig1..fig12.png</code>；来源清单 <code>E15\FIGURES_PROVENANCE_W80.md</code>。</li>
</ul>

<h3>11.2 复算命令</h3>
<pre><code># W72-B 信号层：Tier-1 剪枝 + 四表示对比（经唯一入口适配器）
python test_reports/_harness/test_entry_adapter.py --script .trae/specs/f38-b-cui-strategy-search/execution/E14/w72b_signal_v2.py --script-arg --out --script-arg &lt;evid&gt;/analysis --evidence-dir &lt;evid&gt;/adapter --case-timeout-s 120 --whole-timeout-s 120 --mdlt-gate off

# W73 集成：O5 交叉与饱和
cd modules/模块14_崔判官系统/bench/f38b/v5/w73
python run_w73.py --out-dir &lt;evidence_dir&gt; --deadline-s 280

# W74 v2 上线：真实 trace 校准 + O5 vs S-DP / v1
python modules/模块14_崔判官系统/cui/f1/run_v2_eval.py --out &lt;dir&gt;

# W77 真实路径通道 A（L0–L5，逐层经适配器）
python test_reports/_harness/test_entry_adapter.py --script modules/模块14_崔判官系统/tests/w77_real_path.py --script-arg --layer --script-arg L3 --evidence-dir &lt;evid&gt;/L3

# W78 红队（逐案 A1..H3）
python test_reports/_harness/test_entry_adapter.py --cwd modules/模块14_崔判官系统 --script modules/模块14_崔判官系统/tests/redteam_v2/rtv2_run_case.py --script-arg --case --script-arg A1 --case-id A1 --evidence-dir &lt;evid&gt;/A1

# W79 stock bug 修复红先验证（L2–L4）
python test_reports/_harness/test_entry_adapter.py --cwd modules/模块14_崔判官系统 --script modules/模块14_崔判官系统/tests/w79_run_case.py --script-arg --layer --script-arg L2 --evidence-dir &lt;evid&gt;/L2</code></pre>
<p class="footnote">注：以上为入口示意（相对 / 绝对路径均可）；正式执行必须经 <code>test_reports/_harness/test_entry_adapter.py</code>，过程返回码不等于产品结论。</p>

<h3>11.3 术语表</h3>
<table>
  <thead><tr><th class="l">术语</th><th class="l">含义</th></tr></thead>
  <tbody>
    <tr><td class="l">O5</td><td class="l">遗憾口径：相对 oracle (V,C) 前沿的缺口，价值缺口 + 成本浪费双侧罚，定义即 X*</td></tr>
    <tr><td class="l">ℱ₁</td><td class="l">本线第一代策略族；v2 = Hawkes 递归 + Tier-1 剪枝 + 在线校准</td></tr>
    <tr><td class="l">Tier-1</td><td class="l">只保留稀有前兆信号的剪枝档（S2/S6 + dur_anom/deny_retry）</td></tr>
    <tr><td class="l">H=3</td><td class="l">有界强度窗口长度，保证单步成本与历史无关</td></tr>
    <tr><td class="l">B3 / B4</td><td class="l">B3 = 双线程无锁环、事件驱动；B4 = 独立进程、覆盖率 100%</td></tr>
    <tr><td class="l">固定点</td><td class="l">三族五时点 + 人类回合起点；硬界，不可减</td></tr>
    <tr><td class="l">E[p]</td><td class="l">期望打点率（信号到达率）</td></tr>
    <tr><td class="l">S2 / S6</td><td class="l">保留的两类前兆信号</td></tr>
    <tr><td class="l">dur_anom</td><td class="l">时长异常（新增信号，lift 2.67×）</td></tr>
    <tr><td class="l">deny_retry</td><td class="l">拒绝后重试风暴（新增信号，lift 8.35×）</td></tr>
    <tr><td class="l">Δ(X̂)</td><td class="l">估计遗憾；大 L 下 ≈.0035–.0067</td></tr>
  </tbody>
</table>

<h3>11.4 与前两份报告的差异</h3>
<ul>
  <li><b>E13（W1–W71）</b>结论为“结构表支配 q”、q 价值被挤到很窄。</li>
  <li><b>W72–W79</b> 在 <b>O5 判据 + 真实规模 + 剪枝 v2</b> 下<b>反转</b>为 q 大幅胜出（+51.4% / +62.0% vs S-DP）。</li>
  <li><b>默认臂</b>由 S0 / 结构表切到 F1-v2，fail-closed 可回 S0。</li>
  <li>冲突时<b>以本报告为准</b>并注明出处；本报告不宣称整体收口、不宣称产品级，claim 上限 <code>model-conditional</code>。</li>
</ul>

<hr class="hr">
<p class="footnote">本报告由 W80 叶2 生成；单文件、图片全部 base64 内嵌、目录可跳、支持打印。数字未从原始 JSON 复算者已标 <code>[取自报表]</code>。</p>

</body>
</html>
"""


def main():
    html = HTML
    for token, fname in FIGS.items():
        uri = data_uri(fname)
        html = html.replace("@@" + token + "@@", uri)

    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)

    raw = html.encode("utf-8")
    n_bytes = len(raw)
    n_img = len(re.findall(r"<img[^>]*src=\"data:image/png;base64,", html))
    n_toc = len(re.findall(r'href="#sec', html))
    ext = re.findall(r"https?://", html)
    forbidden = re.findall(r"产品可用|九成已达成|causal|已闭合", html)

    print("OUT:", OUT)
    print("bytes:", n_bytes)
    print("imgs(base64):", n_img)
    print("toc_links(href=#sec):", n_toc)
    print("external_http_refs:", len(ext))
    print("forbidden_words:", len(forbidden), forbidden)
    print("unreplaced_tokens:", re.findall(r"@@FIG\d+@@", html))
    if n_img != 12:
        print("ERROR: img count != 12", file=sys.stderr)
        sys.exit(1)
    if n_toc != 12:
        print("ERROR: toc link count != 12", file=sys.stderr)
        sys.exit(1)
    if ext:
        print("ERROR: external http refs present", file=sys.stderr)
        sys.exit(1)
    if forbidden:
        print("ERROR: forbidden words present", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
