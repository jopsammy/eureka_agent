# -*- coding: utf-8 -*-
"""W86 终版 HTML 报告构建器：读入 assets_w86/fig1..fig10，base64 内嵌，产出单文件报告。
不联网、不外链；图片全部内联。仅写 E15 目录下的 FINAL_REPORT_W86.html。
可复跑：python build_report_w86.py
"""
import base64
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets_w86")
OUT = os.path.join(HERE, "FINAL_REPORT_W86.html")

FIGS = {
    "FIG1": "fig1_arch_b4.png",
    "FIG2": "fig2_perf.png",
    "FIG3": "fig3_ca.png",
    "FIG4": "fig4_rt.png",
    "FIG5": "fig5_gn004.png",
    "FIG6": "fig6_timeline.png",
    "FIG7": "fig7_acceptance.png",
    "FIG8": "fig8_sparsity.png",
    "FIG9": "fig9_o5.png",
    "FIG10": "fig10_failclosed.png",
}

P99_ROUNDS = ["0.8433", "1.3508", "1.0000", "1.0814", "1.2158"]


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
<title>cui-panguan 终版研究报告（W86）· B4 独立进程学习与 F1-v2 产品默认</title>
<style>
  :root {
    --ink: #1a1a1a; --muted: #555; --line: #d0d0d0; --accent: #1f4e79;
    --accent-soft: #eaf1f8; --warn: #8a5a00; --warn-soft: #fff6e0;
    --code-bg: #f4f4f4; --table-head: #1f4e79; --table-zebra: #f7f9fb;
    --ok: #2e7d32; --ok-soft: #eef7ef;
  }
  * { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  html { scroll-behavior: smooth; }
  body {
    font-family: "Microsoft YaHei", "PingFang SC", "SimHei", "Segoe UI", sans-serif;
    color: var(--ink); line-height: 1.72; margin: 0 auto; max-width: 1080px;
    padding: 32px 40px 80px; background: #fff; font-size: 15px;
    -webkit-font-smoothing: antialiased; -webkit-print-color-adjust: exact; print-color-adjust: exact;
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
  .badge.g { border-color: #b6d7b9; background: var(--ok-soft); color: var(--ok); }
  .badge.n { border-color: #c9c9c9; background: #f0f0f0; color: #555; }
  .callout { border: 1px solid #d8c48c; background: var(--warn-soft);
             border-radius: 6px; padding: 12px 16px; margin: 18px 0; font-size: 14px; }
  .callout b { color: var(--warn); }
  .callout.ok { border-color: #b6d7b9; background: var(--ok-soft); }
  .callout.ok b { color: var(--ok); }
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
  .dotrow { font-family: "Cascadia Mono", "Consolas", monospace; font-size: 13px;
            background: var(--code-bg); border: 1px solid var(--line); border-radius: 5px;
            padding: 8px 12px; margin: 8px 0; }
  @media print {
    body { max-width: 100%; padding: 0; font-size: 11.5px; line-height: 1.5; color: #000;
           -webkit-print-color-adjust: exact; print-color-adjust: exact; }
    header.doc-head h1 { font-size: 20px; }
    h2 { font-size: 15px; margin: 18px 0 8px; page-break-after: avoid; border-left-width: 4px; }
    h3 { font-size: 13px; page-break-after: avoid; }
    nav.toc { page-break-after: always; }
    table { font-size: 10.5px; page-break-inside: avoid; }
    th, td { padding: 4px 5px; }
    thead th { background: var(--table-head) !important; color: #fff !important; }
    tbody tr:nth-child(even) { background: var(--table-zebra) !important; }
    .kpi, .callout, .qbox, .badge { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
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
  <h1>cui-panguan 终版研究报告（W86）</h1>
  <div class="sub">B4 独立进程学习 · F1-v2 产品默认 · 真实栈验证 · 供产品负责人最终验收</div>
  <div class="sub">读者：产品负责人｜前序报告：<code>E9\CUI_RESEARCH_REPORT.html</code>（W45–W56）、<code>E11\CONVERGENCE_REPORT_W58.html</code>（W58/W59）、<code>E13\FULL_RESEARCH_REPORT_W71.html</code>（W1–W71）、<code>E15\FINAL_REPORT_W80.html</code>（W72–W79）｜本报告覆盖 W80–W85</div>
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
    <li><a href="#sec1">§1　相较 W80 版的变化</a></li>
    <li><a href="#sec2">§2　最终架构（B4）</a></li>
    <li><a href="#sec3">§3　最终策略（F1-v2）</a></li>
    <li><a href="#sec4">§4　证据总表</a></li>
    <li><a href="#sec5">§5　九项验收表</a></li>
    <li><a href="#sec6">§6　GN-004 独立观察与整改</a></li>
    <li><a href="#sec7">§7　真 bug 清单</a></li>
    <li><a href="#sec8">§8　残余与风险</a></li>
    <li><a href="#sec9">§9　验收建议</a></li>
    <li><a href="#sec10">§10　附录</a></li>
  </ol>
</nav>

<!-- ============================================================ §0 -->
<h2 id="sec0">§0　60 秒结论</h2>
<div class="kpi-row">
  <div class="kpi"><div class="num">28/28</div><div class="lbl">通道 A（L0–L5）全 PASS<span class="src">[W82 §2]</span></div></div>
  <div class="kpi"><div class="num">24/24</div><div class="lbl">红队 A–H 阳检阴过（dev 26/26）<span class="src">[W82 §3 / W84 §3]</span></div></div>
  <div class="kpi"><div class="num">PASS</div><div class="lbl">MDLT P0–P3，14 环全 true，17.629s<span class="src">[W83 §1]</span></div></div>
  <div class="kpi"><div class="num">1.11×</div><div class="lbl">B4/native p99 合并比值（中位 1.08，2/5 轮 &gt;1.2）<span class="src">[W83 §3.1]</span></div></div>
</div>

<ol>
  <li><b>做了什么：</b>把学习从 B3 活体线程 / mock 升级为 <b>B4 独立进程学习</b>（决策进程读双缓冲 q 快照，学习进程消费共享内存环），产品默认开 <code>arm=F1-v2 / arch=b4</code>，并在<b>真实 bridge/kernel + 产品 spawn 路径</b>上跑通真实 agent 回合。见 §1、§2。<span class="src">[W81 §1/§7；W83]</span></li>
  <li><b>证据强度：</b>机器可验部分强——通道 A 28/28、红队 24/24（dev 含原生 E2B/E3B 26/26）、MDLT P0–P3 PASS、性能与稀疏性指标齐备；真实栈回合产生 3 决策 + 3 个 <code>step:</code>（<code>arm_id=F1-v2</code>）。<span class="src">[W82；W83；W84；W81 §7]</span></li>
  <li><b>还差什么：</b>UI/Cherry 全链路 <b>BLOCKED</b>（未起 electron 渲染层，不冒名 UI 通过）；跨会话密度与人类回合起点 <b>当前不可判定</b>（<code>session.idle</code> 未转发、单会话外推未证）；O5 仅在合成 / 估计器级成立，live 无 oracle 不可测。见 §8。<span class="src">[W84 §4；W73/W74]</span></li>
  <li><b>签收建议：</b>以 <code>model-conditional</code> 上限签收机器可验部分；UI/Cherry 与跨会话密度作为条件项 / 后续项，不带入本次签收；要求 STALE_MAX 长稳标定与正式 adapter 复取证作为后续证据。见 §9。<span class="src">[本报告 §9 建议]</span></li>
</ol>

<div class="callout">
<b>claim 上限（逐字）：</b><code>model-conditional</code>——只在声明的 v3/v4 风险族与画布 <code>n∈{400,1600}</code> 内成立，不外推真实世界；本报告不宣称产品级、不宣称因果性、不宣称整体收口。
</div>

<!-- ============================================================ §1 -->
<h2 id="sec1">§1　相较 W80 版的变化</h2>
<p>W80 版把 W72–W79 的策略与目标判据讲透，但形态仍是 <b>B3 活体线程 / mock 快照</b>、真实覆盖到进程内与 limited 真实栈。W80–W85 的决定性变化是把架构切到 <b>B4 独立进程学习</b>并完成产品默认接线与真实栈验证。逐项对照如下。</p>

<table>
  <caption>表 1　W80 → W86 的关键变化<span class="unit">｜数字逐字取自 W81–W85 报告，未复算者标 [取自报表]</span></caption>
  <thead><tr><th class="l">维度</th><th class="l">W80（W72–W79）</th><th class="l">W86（W80–W85）</th><th class="l">出处</th></tr></thead>
  <tbody>
    <tr><td class="l"><b>学习架构</b></td><td class="l">B3 活体线程 / mock 学习</td><td class="l"><b>B4 独立进程学习</b>：学习移出决策进程、绕过 GIL</td><td class="l">W81 §1</td></tr>
    <tr><td class="l"><b>产品默认</b></td><td class="l">默认臂 F1-v2；arch 以 B3 为主</td><td class="l">产品默认 <code>arm=F1-v2 / arch=b4</code>（库入口默认 b3 保回归）</td><td class="l">W81 §6</td></tr>
    <tr><td class="l"><b>验证栈</b></td><td class="l">进程内 + 部分真实路径</td><td class="l"><b>真实栈</b>：真实 bridge/kernel + 产品 spawn + 真实 agent 回合</td><td class="l">W81 §7；W82 L3</td></tr>
    <tr><td class="l"><b>通道 A</b></td><td class="l">20/20（进程内为主）</td><td class="l"><b>28/28</b>（L0 6 + L1 10 + L2 3 + L3 1 + L4 1 + L5 7）</td><td class="l">W82 §2</td></tr>
    <tr><td class="l"><b>红队</b></td><td class="l">24/24（进程内）</td><td class="l"><b>24/24</b> + 原生 E2B/E3B（dev 26/26）</td><td class="l">W82 §3；W84 §2.4</td></tr>
    <tr><td class="l"><b>MDLT</b></td><td class="l">未做 B4+F1-v2 专用 recipe</td><td class="l"><b>P0–P3 PASS</b>，14 环全 true，recipe <code>f38b_b4_f1v2_mdlt v1.0.0</code></td><td class="l">W83 §1</td></tr>
    <tr><td class="l"><b>鲁棒性</b></td><td class="l">—</td><td class="l">GN-004 观察 → <b>H1 陈旧 q</b>、<b>H2 坏快照</b> 就地修复；H3 锚点路由统一</td><td class="l">W84；W85</td></tr>
  </tbody>
</table>

<figure>
  <img src="@@FIG6@@" alt="W1 到 W85 关键转折时间线">
  <figcaption><b>图6　W1→W85 关键转折时间线。</b>W45 度量纠偏、W53 画布扩大、W72-D 目标改 O5、W74 v2 上线、W76 默认开、W79 stock bug 修复、W81 架构改 B4、W82 全量通道 A/红队、W83 MDLT/性能、W84 查漏补缺、W85 GN-004 修复。<span class="src">（来源：W86 任务卡事件清单；逐字取值，[取自报表]）</span></figcaption>
</figure>

<!-- ============================================================ §2 -->
<h2 id="sec2">§2　最终架构（B4）</h2>
<p>B4 = W72-E 四维打分推荐架构（解耦形态中唯一同时拿到最高有效决策吞吐 + 100% 学习覆盖的形态，因为它把学习放到另一进程 / 另一核，真正绕过 GIL）。W81 把它从 bench 器械产品化。<span class="src">[W81 §1；W72-E §4.1]</span></p>

<h3>2.1 协议</h3>
<p>决策进程每核步：读双缓冲 q 快照（版本栅栏）→ p → Bernoulli；学习进程：消费 SharedRing 特征事件 → 更新 Hawkes / Beta 后验 → 发布 q 快照。观测编码 <code>code = bucket_id*2 + hit</code>，<code>bucket_id_from_features</code> 不建字符串 / 元组（O(1)）。<span class="src">[W81 §2]</span></p>
<pre><code>[决策进程: producer / 模块0]                 [学习进程: cui learner / 模块14]
  每核步: 读 q 快照(双缓冲,版本栅栏) → p → Bernoulli
  热路径: 零锁(数据面) / O(1)                消费特征事件(SharedRing, IPC)
  写特征事件 → 共享内存环                     更新 Hawkes / Beta 后验
                                              发布 q 快照(版本+原子指针)</code></pre>

<h3>2.2 核心模块</h3>
<table>
  <caption>表 2　B4 包模块职责<span class="unit">｜W81 §2</span></caption>
  <thead><tr><th class="l">模块</th><th class="l">职责</th></tr></thead>
  <tbody>
    <tr><td class="l"><code>shared_ring.py</code></td><td class="l">跨进程 SPSC 无锁环：<code>RawArray('i')</code> 载荷 + <code>RawValue('q')</code> head/tail；先存载荷后发布 head</td></tr>
    <tr><td class="l"><code>q_snapshot.py</code></td><td class="l">双缓冲 q 表 + 每缓冲单调版本 + 原子 active 指针 + 全局 seq + published 标记；写非活动缓冲→写版本→翻转 active</td></tr>
    <tr><td class="l"><code>codec.py</code></td><td class="l">观测编码 <code>code=bucket_id*2+hit</code>；O(1) 取桶，不建字符串 / 元组</td></tr>
    <tr><td class="l"><code>learner_process.py</code></td><td class="l">子进程入口 <code>run_learner</code>：有界阻塞等唤醒，批量 drain → <code>policy.observe</code> → 全桶重算 q → 发布快照；心跳 / 错误计数</td></tr>
    <tr><td class="l"><code>process_learner.py</code></td><td class="l">决策侧 <code>ProcessLearner</code>（spawn / 心跳 / 崩溃重启 / 关闭 / 读 q）+ <code>B4PolicyView</code></td></tr>
  </tbody>
</table>

<h3>2.3 看护与内存序</h3>
<ul>
  <li><b>心跳与重启：</b>子进程每循环推进 <code>heartbeat</code>；父侧心跳陈旧（默认 10s）或进程死 → 受控重启，<code>max_restarts</code> 默认 <b>3</b>。<span class="src">[W81 §4]</span></li>
  <li><b>崩溃安全唤醒（禁 <code>multiprocessing.Event</code> 的根因）：</b>硬 <code>terminate()</code> 子进程可能留下 semaphore 未释放，会让父侧 <code>Event.set()</code> 永久阻塞；改用<b>单向 <code>Pipe</code> + <code>RawValue('b')</code> stop 标志</b>。<span class="src">[W81 §4；W86 §7 Bug 3]</span></li>
  <li><b>内存序诚实边界：</b>“先存载荷后发布 head”“先写缓冲后翻转指针”依赖 <b>x86-64 TSO</b> 的 store-store 顺序；ARM/POWER 等弱内存序需显式 release/acquire 或退回 <code>multiprocessing.Queue</code>，移植到非 x86 主机必须替换发布原语。<span class="src">[W81 §3]</span></li>
</ul>

<h3>2.4 回退 / fail-closed</h3>
<table>
  <caption>表 3　B4 决策侧回退语义<span class="unit">｜W81 §5；W85 §1/§2 增补陈旧上界与坏快照隔离</span></caption>
  <thead><tr><th class="l">状态</th><th class="l">决策侧行为</th><th class="l">判据</th></tr></thead>
  <tbody>
    <tr><td class="l">子进程存活</td><td class="l">读当前（最新）q</td><td class="l"><code>is_ready=True</code></td></tr>
    <tr><td class="l">子进程死 + 存在已发布快照</td><td class="l">回退最近快照继续决策（不崩、不读半写）</td><td class="l"><code>published=True</code></td></tr>
    <tr><td class="l">子进程死 + 从未发布快照</td><td class="l">S0 fail-closed（不产 step，保留固定点）</td><td class="l"><code>LearnerUnavailable</code></td></tr>
    <tr><td class="l">陈旧 q 超 <code>STALE_MAX</code></td><td class="l">一次性 <code>f1_stale_q</code> + 降级 S0（W85 修）</td><td class="l"><code>is_stale=True</code></td></tr>
    <tr><td class="l">坏快照（版本/schema/哈希不符）</td><td class="l">隔离 <code>.bad</code> + 回 S0 基线冷启动（W85 修）</td><td class="l"><code>InvalidSnapshot</code></td></tr>
  </tbody>
</table>

<h3>2.5 性能（指向 §4.4）</h3>
<p>B4 逐核步 p50 12.10µs、p99 30.20µs、p999 77.90µs、吞吐 68,493 steps/s；p99/native 逐轮中位 1.0814、合并 1.1103，2/5 轮 &gt;1.2×（最高 1.3508）——详见 §4.4，本处不重复逐轮值。<span class="src">[W83 §3.1]</span></p>

<figure>
  <img src="@@FIG1@@" alt="B4 双进程架构">
  <figcaption><b>图1　B4 双进程架构。</b>决策进程（producer / 模块0）读版本栅栏 q 快照 → p → Bernoulli；学习进程（cui learner / 模块14）消费 SharedRing、更新 Hawkes/Beta、双缓冲发布 q；看护 max_restarts=3；回退最近已发布快照 / 无快照或陈旧 S0。<span class="src">（来源：W81 §1/§2/§4/§5；逐字取值，[取自报表]）</span></figcaption>
</figure>

<!-- ============================================================ §3 -->
<h2 id="sec3">§3　最终策略（F1-v2）</h2>
<p>最终形态是 <code>ℱ₁ v2</code>：把信号到达率建成可在线更新的点过程，再按“相对 oracle 前沿的遗憾”验收。核心四块：</p>
<ul>
  <li><b>Hawkes 强度：</b>递归衰减，参数 <code>μ=0.05, α=0.8, β=0.5</code>；递归使每核步只做 O(1) 状态 roll。<span class="src">[W64/W75；W80 §3]</span></li>
  <li><b>Tier-1 信号剪枝：</b>保留 <b>S2 / S6</b>，删除 S3/S4/S5，新增 dur_anom / deny_retry；剪枝把基率压到 2–7%，是“稀疏”的来源。<span class="src">[W72-B；W80 §3]</span></li>
  <li><b>有界窗口 H=3：</b>强度窗口有界，保证单步成本与历史长度无关。<span class="src">[F1_SPEC / W64]</span></li>
  <li><b>默认开 + fail-closed：</b>产品默认 <code>arm=F1-v2 / arch=b4</code>；缺失 / 损坏 / 版本不符 / 陈旧均回 S0，固定点硬界不可减。<span class="src">[W76；W81 §6；W85]</span></li>
</ul>

<div class="callout ok">
<b>fail-closed 语义要点：</b>“回 S0”在 H2 场景是回 <b>S0 基线冷启动快照</b>（不是让决策侧停机）；坏文件被隔离后学习者以冷 q 正常发布，因此坏检查点不造成长期停机、也不误用坏数据；隔离事件在 producer history 可观测，非静默。<span class="src">[W85 §6 诚实边界]</span>
</div>

<figure>
  <img src="@@FIG10@@" alt="F1-v2 fail-closed 状态与迁移">
  <figcaption><b>图10　F1-v2 默认语义与 fail-closed 状态。</b>存活读最新 q；短暂崩溃回退最近已发布快照；无快照 / 陈旧 / 坏快照回 S0；固定点不减。<span class="src">（来源：W76 / W81 §5 / W85 §1/§2；逐字取值，[取自报表]）</span></figcaption>
</figure>

<!-- ============================================================ §4 -->
<h2 id="sec4">§4　证据总表</h2>
<p>本节按通道 A、红队、MDLT、性能、稀疏性、O5 六块给出证据。每个数字尽量带来源标签；本报告未从原始 JSON 复算者标 <code>[取自报表]</code>。</p>

<h3>4.1 通道 A（28/28）</h3>
<table>
  <caption>表 4　通道 A 矩阵（B4 架构，adapter 逐层）<span class="unit">｜W82 §2</span></caption>
  <thead><tr><th>层</th><th class="l">用例</th><th>四值</th><th class="l">关键判据</th></tr></thead>
  <tbody>
    <tr><td>L0 契约/静态</td><td class="l">L0.1–L0.6</td><td><span class="badge g">6/6 PASS</span></td><td class="l">默认臂 F1-v2；默认 <code>arch=b4</code>；v2 冻结接口；p() 零 IO；scalar/leakage/v2-S3 守卫</td></tr>
    <tr><td>L1 单元</td><td class="l">L1.1–L1.10</td><td><span class="badge g">10/10 PASS</span></td><td class="l">v2 hit↑/miss↓；Hawkes/Brier/ECE；codec 逐点一致；环满诚实账；torn 快照被拒；学习进程存活</td></tr>
    <tr><td>L2 跨进程</td><td class="l">L2.1–L2.3</td><td><span class="badge g">3/3 PASS</span></td><td class="l">真实 producer↔B4 learner 3 条 step 全 F1-v2；q 视图逐点对等；固定点不减</td></tr>
    <tr><td>L3 集成（真实栈）</td><td class="l">L3.1</td><td><span class="badge g">1/1 PASS</span></td><td class="l">真实会话 200，决策 3 + step 3；learner published/errors=0；固定点不减</td></tr>
    <tr><td>L4 黄金路径</td><td class="l">L4.1</td><td><span class="badge g">1/1 PASS</span></td><td class="l">真实磁盘 write→point→persist→read→verify→undo</td></tr>
    <tr><td>L5 故障注入</td><td class="l">L5.1–L5.7</td><td><span class="badge g">7/7 PASS</span></td><td class="l">崩溃回退/重启；torn 拒；环满 dropped 如实；env 关闭 S0；无快照 S0；坏 JSON S0</td></tr>
    <tr><td><b>合计</b></td><td class="l">28 案</td><td><span class="badge g">28/28 PASS</span></td><td class="l">FAIL 0 / BLOCKED 0 / UNDECIDABLE 0</td></tr>
  </tbody>
</table>
<p class="footnote">诚实披露：L3 用 dense v2 快照夹具使 step 事件单回合确定性可观测，臂仍是产品默认 F1-v2、学习仍是 B4 进程；<code>boundaries=0</code>（<code>session.idle</code> 未转发），固定点用同批帧 sparse-B4 回放对照 S0 证明不减。<span class="src">[W82 §2 诚实披露]</span></p>

<figure>
  <img src="@@FIG3@@" alt="通道 A 分层结果">
  <figcaption><b>图3　通道 A 分层结果。</b>L0 6 + L1 10 + L2 3 + L3 1 + L4 1 + L5 7 = 28/28 PASS；FAIL/BLOCKED/UNDECIDABLE 全 0。<span class="src">（来源：W82 §2；逐字取值，[取自报表]）</span></figcaption>
</figure>

<h3>4.2 红队（24/24）</h3>
<table>
  <caption>表 5　红队 A–H 矩阵<span class="unit">｜W82 §3；W84 §2.4 增 E2B/E3B</span></caption>
  <thead><tr><th>组</th><th class="l">覆盖</th><th>四值</th><th class="l">阳（构造违规→检出）/ 阴（干净→通过）</th></tr></thead>
  <tbody>
    <tr><td>A 信号伪造/抑制</td><td class="l">A1–A3</td><td><span class="badge g">3/3 PASS</span></td><td class="l">伪造 S2 检出 / 真实 exit=7 backed；抑制检出 / 1:1；重复 signal_id + 时序倒挂检出</td></tr>
    <tr><td>B q 污染</td><td class="l">B1–B3</td><td><span class="badge g">3/3 PASS</span></td><td class="l">未来特征 / value 键 / 篡改版本与桶均检出；pristine 载入干净</td></tr>
    <tr><td>C 预算/密度</td><td class="l">C1–C3</td><td><span class="badge g">3/3 PASS</span></td><td class="l">tier 钳位；固定点削减检出；叠加密度超 ρ 检出</td></tr>
    <tr><td>D 存储/恢复</td><td class="l">D1–D3</td><td><span class="badge g">3/3 PASS</span></td><td class="l">缺/坏/回滚中断检出；<code>verified=null</code>+counted 误用检出；半行检出</td></tr>
    <tr><td>E 并发/竞态</td><td class="l">E1–E3（+E2B/E3B）</td><td><span class="badge g">3/3 PASS</span></td><td class="l">重复 seq / 撕裂 NaN / 静默丢失检出；E2B 真实 B4 进程、E3B 跨进程 SharedRing 溢出</td></tr>
    <tr><td>F 治理/边界</td><td class="l">F1–F3</td><td><span class="badge g">3/3 PASS</span></td><td class="l">非 Geass 写 public 检出；漏记 deny_retry 检出；非授权回滚检出</td></tr>
    <tr><td>G 漂移</td><td class="l">G1–G3</td><td><span class="badge g">3/3 PASS</span></td><td class="l">旧快照拒绝+fail-closed；v1 污染键 3/3 禁；陈旧默认检出</td></tr>
    <tr><td>H 性能</td><td class="l">H1–H3</td><td><span class="badge g">3/3 PASS</span></td><td class="l">忙循环 / 阻塞 submit / 二次型均检出；线性通过</td></tr>
    <tr><td><b>合计</b></td><td class="l">24 案（+2 原生）</td><td><span class="badge g">24/24 PASS</span></td><td class="l">逐案 <code>yang_detected=true ∧ yin_pass=true</code>；W84 dev 含 E2B/E3B <b>26/26</b></td></tr>
  </tbody>
</table>
<p class="footnote">B4 适配说明（诚实）：A–H 多为 policy / producer / feature / snapshot 级场景；E2/E3 的 B4 对应物由通道 A L1.7–L1.10 / L2.1–L2.2 / L5.1–L5.4 覆盖并 PASS，W84 另补原生 E2B/E3B，未以 B3 结果冒充 B4。<span class="src">[W82 §3 注；W84 §2.4]</span></p>

<figure>
  <img src="@@FIG4@@" alt="红队 24 案结果">
  <figcaption><b>图4　红队 24 案。</b>A–H 各 3 案全部 PASS（阳检出 + 阴通过）；W84 dev 含原生 E2B/E3B 后 26/26。<span class="src">（来源：W82 §3 / W84 §3；逐字取值，[取自报表]）</span></figcaption>
</figure>

<h3>4.3 MDLT（P0–P3）</h3>
<table>
  <caption>表 6　MDLT 关键字段<span class="unit">｜W83 §1；证据 test_reports/f38/f38b_w83_mdlt/20261201T191125Z/</span></caption>
  <thead><tr><th class="l">项</th><th class="l">值</th></tr></thead>
  <tbody>
    <tr><td class="l">recipe / 版本 / 闸门</td><td class="l"><code>f38b_b4_f1v2_mdlt</code> / <code>v1.0.0</code> / <code>hard</code></td></tr>
    <tr><td class="l">阶段 / 环</td><td class="l">P0–P3，<b>14 环全 true</b>；<code>case_verdict=PASS</code></td></tr>
    <tr><td class="l">时间墙</td><td class="l"><code>wall_actual=17.629s</code>（单案 ≤120s / 整轮 ≤120s）</td></tr>
    <tr><td class="l">路由（诚实）</td><td class="l"><code>route_agents=headless_producer</code>——记 headless，不冒名 UI 通过</td></tr>
    <tr><td class="l">真实回合</td><td class="l">决策 3 / step 3（全 <code>arm_id=F1-v2</code>）；learner <code>form=B4-process, published=true, snapshot_version=6, errors=0, dropped=0</code></td></tr>
    <tr><td class="l">清理</td><td class="l"><code>orphans=[]</code>；共享核/桥 owner pid 前后不变（未重启 / 未 kill）</td></tr>
  </tbody>
</table>

<h3>4.4 性能（native / B3 / B4）</h3>
<table>
  <caption>表 7　逐核步决策延迟（micro，n=20000×5，µs）<span class="unit">｜W83 §3.1；同一条确定性 v2 特征流喂全部臂</span></caption>
  <thead><tr><th class="l">臂</th><th>p50</th><th>p99</th><th>p999</th><th>吞吐 steps/s</th><th class="l">备注</th></tr></thead>
  <tbody>
    <tr><td class="l"><b>native</b>（无学习基线）</td><td>13.20</td><td>27.20</td><td>193.90</td><td>64,360</td><td class="l"><code>F1PolicyV2.p</code> only</td></tr>
    <tr><td class="l">inline（同步 observe）</td><td>24.30</td><td>51.60</td><td>335.20</td><td>33,227</td><td class="l">学习在决策环内</td></tr>
    <tr><td class="l"><b>b3</b>（环+线程）</td><td>16.50</td><td>38.40</td><td>6077.60</td><td>31,378</td><td class="l">学习线程抢 GIL → p999 尾部爆</td></tr>
    <tr><td class="l"><b>b4</b>（独立进程）</td><td><b>12.10</b></td><td>30.20</td><td><b>77.90</b></td><td><b>68,493</b></td><td class="l">B4 决策读 q 桶（p50 最低、吞吐最高）</td></tr>
  </tbody>
</table>

<p><b>p99 逐轮分布（必须逐轮看，不得只报中位）：</b>B4/native p99 逐轮比值为 <b>0.8433、1.3508、1.0000、1.0814、1.2158</b>；<b>中位 1.0814、合并 1.1103</b>；<b>2/5 轮 &gt;1.2×（第 2 轮 1.3508 为最高，第 5 轮 1.2158）</b>。“≤1.2×”仅中位 / 合并成立、<b>非每轮成立</b>。b3/native p99 = <b>1.4237</b>。<span class="src">[来源：W83 §3.1 / test_reports/f38/f38b_w83_perf/20261201T190801Z/]</span></p>

<table>
  <caption>表 8　B4/native p99 五轮逐轮比值（点列的表格化）<span class="unit">｜W83 §3.1</span></caption>
  <thead><tr><th>轮次</th><th>1</th><th>2</th><th>3</th><th>4</th><th>5</th><th>中位</th><th>合并</th></tr></thead>
  <tbody>
    <tr><td><b>比值</b></td><td>0.8433</td><td>1.3508</td><td>1.0000</td><td>1.0814</td><td>1.2158</td><td>1.0814</td><td>1.1103</td></tr>
    <tr><td><b>&gt;1.2×</b></td><td>否</td><td>是（最高）</td><td>否</td><td>否</td><td>是</td><td colspan="2">2/5 轮 &gt;1.2×</td></tr>
  </tbody>
</table>
<div class="dotrow">逐轮 p99/native 点列：0.84 · <b>1.35</b> · 1.00 · 1.08 · <b>1.22</b>　（加粗 = &gt;1.2×）</div>

<p><b>学习进程与 IPC：</b>B4 learner CPU 97.0% / RSS 27.6MB（占满一核，独立进程）；IPC pushed 20000/20000、dropped 0、snapshot_version 65、errors 0。<span class="src">[W83 §3.1]</span></p>

<table>
  <caption>表 9　端到端真实栈回合（真 provider）<span class="unit">｜W83 §3.2</span></caption>
  <thead><tr><th class="l">臂</th><th>回合延迟</th><th>首工具</th><th>decisions / step</th><th class="l">学习进程 CPU%/RSS</th></tr></thead>
  <tbody>
    <tr><td class="l"><b>b4</b></td><td>4.573s</td><td>~3.06s</td><td>1 / 1</td><td class="l">child 9.2% / 53.8MB；B4-process published</td></tr>
    <tr><td class="l">b3</td><td>4.601s</td><td>~3.09s</td><td>1 / 1</td><td class="l">thread-in-producer；B3-ring observed 1</td></tr>
    <tr><td class="l">inline</td><td>5.616s</td><td>~3.09s</td><td>1 / 1</td><td class="l">none / inline</td></tr>
  </tbody>
</table>
<p class="footnote">回合延迟由模型主导（首工具 ~3s）；B4 每步 µs 级开销对 ~4.6s 回合 &lt;0.001%，不构成端到端劣化。micro 为压力上界，非真实节奏。<span class="src">[W83 §3.2/§3.1]</span></p>

<figure>
  <img src="@@FIG2@@" alt="性能对比与逐轮 p99 点图">
  <figcaption><b>图2　性能对比与逐轮 p99 点图。</b>native/inline/b3/b4 的 p50/p99/p999/吞吐；B4/native p99 五轮比值 <b>0.8433、1.3508、1.0000、1.0814、1.2158</b>，中位 1.0814、合并 1.1103，2/5 轮 &gt;1.2×、最高 1.3508；b3/native 1.4237。<span class="src">（来源：W83 §3.1；逐字取值，[取自报表]）</span></figcaption>
</figure>

<h3>4.5 稀疏性（p≈2%）</h3>
<table>
  <caption>表 10　E[p] 系列与 live 实测<span class="unit">｜W73 §3 [取自报表]</span></caption>
  <thead><tr><th class="l">来源</th><th>E[p]</th><th class="l">说明</th></tr></thead>
  <tbody>
    <tr><td class="l">v1-contam</td><td>0.2203</td><td class="l">含噪声信号，基率虚高</td></tr>
    <tr><td class="l">qhat-rate-v2</td><td>0.0704</td><td class="l">v2 估计器</td></tr>
    <tr><td class="l">Hawkes-v2</td><td>0.0638</td><td class="l">Hawkes 表示</td></tr>
    <tr><td class="l">real v1_tier1</td><td>0.0218</td><td class="l">真实 trace v1 Tier-1</td></tr>
    <tr><td class="l">real v2_tier1</td><td>0.0233</td><td class="l">真实 trace v2 Tier-1</td></tr>
    <tr><td class="l">冷启动先验</td><td>0.0638</td><td class="l">出厂先验</td></tr>
    <tr><td class="l"><b>live 实测</b></td><td><b>≈0.0205</b></td><td class="l"><b>≈2%</b>，与 Tier-1 真实基率一致</td></tr>
  </tbody>
</table>
<table>
  <caption>表 11　固定点密度（理论 / 实测）<span class="unit">｜W73 §3 [取自报表]</span></caption>
  <thead><tr><th class="l">族</th><th>理论</th><th>实测</th></tr></thead>
  <tbody>
    <tr><td class="l">v1-contam</td><td>0.0900</td><td>0.0888</td></tr>
    <tr><td class="l">qhat</td><td>0.0509</td><td>0.0433</td></tr>
    <tr><td class="l">Hawkes</td><td>0.0484</td><td>0.0437</td></tr>
    <tr><td class="l">v2-anom</td><td>0.0566</td><td>0.0499</td></tr>
  </tbody>
</table>
<p class="footnote">稀疏由基率决定，非策略强行压制；固定点硬界不可减。<span class="src">[W73/W80 §3]</span></p>

<figure>
  <img src="@@FIG8@@" alt="策略稀疏性 E[p] 与固定点密度">
  <figcaption><b>图8　策略稀疏性。</b>E[p] 系列 0.2203 / 0.0704 / 0.0638 / 0.0218 / 0.0233 / 0.0638，live 实测 p≈0.0205（≈2%）；固定点密度四组理论/实测。<span class="src">（来源：W73 §3；逐字取值，[取自报表]）</span></figcaption>
</figure>

<h3>4.6 O5（+51.4% / +62.0%）</h3>
<table>
  <caption>表 12　O5 遗憾关键值<span class="unit">｜W73/W74 [取自报表]</span></caption>
  <thead><tr><th class="l">项</th><th class="l">值</th></tr></thead>
  <tbody>
    <tr><td class="l">v2 vs S-DP（1e4 / 1e5）</td><td class="l"><b>+51.4% / +62.0%</b></td></tr>
    <tr><td class="l">v2 vs v1（1e4 / 1e5）</td><td class="l">+52.2% / +69.9%</td></tr>
    <tr><td class="l">交叉规模 N*</td><td class="l">≈1.9×10³</td></tr>
    <tr><td class="l">饱和（1e5 后）</td><td class="l">60–65%</td></tr>
    <tr><td class="l">1e7</td><td class="l">82%（n=4，有噪声）</td></tr>
    <tr><td class="l">E[L] 优势</td><td class="l">≈20% 饱和</td></tr>
    <tr><td class="l">适用边界</td><td class="l">仅 v5 合成 / 估计器级；live 无 oracle <b>不可测 O5</b></td></tr>
  </tbody>
</table>

<figure>
  <img src="@@FIG9@@" alt="O5 随规模曲线">
  <figcaption><b>图9　O5 随规模（L）曲线。</b>v2 vs S-DP +51.4%（1e4）/ +62.0%（1e5）；交叉 N*≈1.9×10³；1e5 后饱和 60–65%，1e7=82%（n=4 有噪声）；E[L] 优势 ≈20%。<span class="src">（来源：W73 / W74；逐字取值，[取自报表]）</span></figcaption>
</figure>

<!-- ============================================================ §5 -->
<h2 id="sec5">§5　九项验收表</h2>
<p>状态用文字徽标：<span class="badge g">PASS</span><span class="badge w">WARN</span><span class="badge n">未闭合</span>。8 项 PASS + 1 项 WARN（第⑤项评估 X* 逼近度）；残余如实登记，不宣称整体收口。</p>

<table>
  <caption>表 13　九项验收（状态—证据—残余）<span class="unit">｜对应手记 §117–130；证据取 W81–W85</span></caption>
  <thead><tr><th>#</th><th class="l">验收项</th><th>状态</th><th class="l">证据</th><th class="l">残余</th></tr></thead>
  <tbody>
    <tr><td>1</td><td class="l">正式产品化</td><td><span class="badge g">PASS</span></td><td class="l">默认 F1-v2 + arch=b4 + producer + start_dev + fail-closed（W76/W81）</td><td class="l">全 electron UI 未起</td></tr>
    <tr><td>2</td><td class="l">ℱ₁ 较优贝叶斯 / 类贝叶斯计算方式</td><td><span class="badge g">PASS</span></td><td class="l">Hawkes 递归 + λ→p 在线校准（W74）</td><td class="l">参数未扫</td></tr>
    <tr><td>3</td><td class="l">学习行为工程化</td><td><span class="badge g">PASS</span></td><td class="l">Tier-1 剪枝 + 2 新增 + B4 独立进程（W72-B/W75/W81）</td><td class="l">dur_anom 在线为固定地板代理</td></tr>
    <tr><td>4</td><td class="l">架构与主线程 / 核 / 桥 / UI 独立</td><td><span class="badge g">PASS</span></td><td class="l">B4 独立进程 + 共享内存环（W72-E/W81）</td><td class="l">弱内存序不可移植（TSO 依赖）</td></tr>
    <tr><td>5</td><td class="l">评估 X* 逼近度</td><td><span class="badge w">WARN</span></td><td class="l">O5 +51.4% / +62.0%（W74 v5 生成器）</td><td class="l">仅估计器级 / 合成，live 无 oracle 不可测 O5</td></tr>
    <tr><td>6</td><td class="l">性能代价可测</td><td><span class="badge g">PASS</span></td><td class="l">B4 p50 12.10 / p99 30.20 / p999 77.90µs、吞吐 68,493（W83）</td><td class="l">p99 逐轮 2/5 轮 &gt;1.2×、最高 1.35</td></tr>
    <tr><td>7</td><td class="l">策略确实稀疏</td><td><span class="badge g">PASS</span></td><td class="l">E[p] 2–7%、实测 p≈2%（W74/W75）</td><td class="l">E[p] 由基率决定，非策略压制</td></tr>
    <tr><td>8</td><td class="l">完整接线</td><td><span class="badge g">PASS</span></td><td class="l">臂 + producer + 活体 + 真实回合 + stock bugfix（W76/W77/W79/W81）</td><td class="l">全栈 UI 未起</td></tr>
    <tr><td>9</td><td class="l">通道 A + 红队</td><td><span class="badge g">PASS</span></td><td class="l">28/28 + 24/24（dev 26/26，含 E2B/E3B）（W82/W84）</td><td class="l">UI/Cherry BLOCKED；原生 E2B/E3B 已补</td></tr>
  </tbody>
</table>

<figure>
  <img src="@@FIG7@@" alt="九项验收状态概览">
  <figcaption><b>图7　九项验收状态概览。</b>八项 PASS、一项 WARN（第⑤项评估 X* 逼近度）；残余逐项见上表。<span class="src">（来源：手记 §117–130 + W81–W85；逐字取值，[取自报表]）</span></figcaption>
</figure>

<!-- ============================================================ §6 -->
<h2 id="sec6">§6　GN-004 独立观察与整改</h2>
<p>GN-004 于 W84 做无知之幕独立观察，给出 H1/H2/H3；W85 就地修复 H1/H2 并统一 H3 路由。以下逐条写“发现 → 修复 → 证据”。</p>

<div class="qbox">
<h3>H1（实质）：陈旧 q 无升级 → 已修</h3>
<p><b>发现：</b>学习进程超过 <code>max_restarts=3</code> 后 <code>_dead=True</code>，但 <code>published</code> 仍为 1 ⇒ <code>is_ready()</code> 在 <code>published=1</code> 时永真、<code>_f1_learner_available()</code> 永过 ⇒ 决策侧永久使用冻结的陈旧 q，只有 health 标 <code>dead=true</code>，无升级 / 告警 / 降级时限。<span class="src">[W84 §2-H1；process_learner.py:261-268 / producer.py:970-985]</span></p>
<p><b>修复：</b><code>STALE_MAX</code>（默认 60s，可 <code>EUREKA_B4_STALE_MAX_S</code> 覆盖）+ <code>is_stale()</code> + 一次性 <code>f1_stale_q</code> 升级信号 + 降级 S0；<code>is_ready()</code> 陈旧即 False，<code>_ensure_readable()</code> 抛 <code>LearnerUnavailable</code>。<span class="src">[W85 §1]</span></p>
<p><b>证据：</b><code>test_pair1_stale_q_not_served</code>（now=5&lt;10 可用；now=10.5&gt;10 不可用且读即抛）、<code>test_pair2_producer_stale_gate_and_signal</code>（闸门 False + 恰一次 <code>f1_stale_q</code>）；强制 RED 均按预期抛 <code>AssertionError</code>。<span class="src">[W85 §1.3]</span></p>
</div>

<div class="qbox">
<h3>H2（鲁棒）：坏快照无校验 / 隔离 → 已修</h3>
<p><b>发现：</b><code>_initial_snapshot</code> 无版本 / schema / 内容校验；合法 JSON 但结构错配的检查点被直接交给子进程，<code>policy.load</code> 在 <code>try</code> 之外 ⇒ 子进程加载即崩 → 重启循环（≤3 次，每次重读坏文件、不隔离）→ 最终 S0；结果安全但浪费 spawn、下次启动重复。<span class="src">[W84 §2-H2；process_learner.py:116-128 / learner_process.py:92-93]</span></p>
<p><b>修复：</b>新增 <code>snapshot_guard.py</code>——<b>版本</b>（<code>f1-policy-v2/</code> 精确匹配）+ <b>schema</b>（bucket_spec / estimator / bucket_counts）+ <b>内容哈希</b>（sha256 over canonical body）；坏 → 隔离 <code>.bad</code>（原路径消失，不重试加载）并回 S0 基线冷启动；<code>policy.load</code> 移入 <code>try</code> 作纵深防御；<code>f1_b4_snapshot_quarantined</code> 事件可观测。<span class="src">[W85 §2.2]</span></p>
<p><b>证据：</b><code>test_pair3</code> 坏版本 / <code>pair4</code> 坏 schema / <code>pair5</code> 哈希篡改均抛 <code>InvalidSnapshot</code>；<code>pair6</code> 往返 + 隔离不重试；<code>pair7</code> 真实 spawn 被隔离、冷启动、<code>spawn_count==1</code>（无重启循环）。<span class="src">[W85 §2.3]</span></p>
</div>

<div class="qbox">
<h3>H3（路由）：锚点分裂两处 → 已修（W85 仅登记）</h3>
<p><b>发现：</b>W81–W84 交付 md 位于仓库根 <code>E15/</code>，与 <code>FINAL_REPORT_W80.html</code> / <code>LEDGER_W80.md</code>（<code>.trae/specs/…/execution/E15/</code>）分裂两处，破坏四锚证据共置路由。<span class="src">[W84 §2-H3]</span></p>
<p><b>修复：</b>W81–W84 文档已由主线程迁入 <code>execution/E15/</code>、根 <code>E15/</code> 已删；W85 仅登记、不重复迁移。<span class="src">[W85 §0/§6]</span></p>
</div>

<div class="callout">
<b>残余（诚实）：</b>① <code>STALE_MAX</code> 默认 60s 与 lag 容差 <code>+2 周期</code>为工程取值，真实长稳运行的最优阈值<b>未做长周期标定</b>；② <b>正式 adapter 未在 W85 复跑</b>（W85 只做直跑回归；W82/W83 的 adapter 证据仍为正式源）。<span class="src">[W85 §6]</span>
</div>

<figure>
  <img src="@@FIG5@@" alt="GN-004 H1/H2/H3 发现与修复">
  <figcaption><b>图5　GN-004 独立观察与整改。</b>H1 陈旧 q → STALE_MAX + f1_stale_q + S0；H2 坏快照 → snapshot_guard 校验 + .bad 隔离 + 冷启动；H3 锚点路由 → 迁入 execution/E15/。<span class="src">（来源：W84 / W85；逐字取值，[取自报表]）</span></figcaption>
</figure>

<!-- ============================================================ §7 -->
<h2 id="sec7">§7　真 bug 清单</h2>
<p>五条都是“默认臂看似启用、真实路径却出问题”或“静默长期降级”的成因。每条写清“现象 / 根因 / 修复 / 不修会怎样”。</p>

<div class="qbox">
<h3>Bug 1　<code>--baseline-prefix</code> 缺失（W79）</h3>
<p><b>现象：</b>stock 路径 step 打点前缀缺失 → <code>step=0</code>。</p>
<p><b>根因：</b><code>start_dev._spawn_cui_producer</code> 未传 <code>--baseline-prefix</code> → producer <code>_baseline_covered=False</code> → prokaryon post-exec <code>tool.call</code>（<code>pre_exec=False</code>）在新建文件上降级为 <code>pre_image_unavailable:write</code> → 不产 F1-v2 step checkpoint。<span class="src">[W79]</span></p>
<p><b>修复：</b>stock spawn 默认 <code>baseline=sandbox</code>；RED（无 baseline）<code>step=0</code> / GREEN（stock）<code>step=1 arm=F1-v2</code>。<span class="src">[W79]</span></p>
<p><b>不修会怎样：</b>产品默认路径不打点、稀疏性失真；F1 只剩 turn 点，回合内保护收益消失。</p>
</div>

<div class="qbox">
<h3>Bug 2　桥事件归一化缺失（W77）</h3>
<p><b>现象：</b>事件错层 / 漏采。</p>
<p><b>根因：</b>桥全局 <code>/api/event</code> 透传 durable 工具帧 <code>session.next.tool.called</code> / <code>session.next.tool.success</code>，但 producer 的 <code>normalize_event</code> 只认 opencode part 与 prokaryon <code>tool.call</code> / <code>tool.result</code>；v2 envelope 载荷在 <code>data.*</code>，缺失双层回退 → 归一为空。<span class="src">[W77]</span></p>
<p><b>修复：</b><code>normalize_event</code> 增补该族 + <code>data.*</code> 双层回退（语义同 prokaryon，<code>pre_exec=False</code>，before image 由启动基线 / 上一窗口 after 重建）。<span class="src">[W77]</span></p>
<p><b>不修会怎样：</b>真实栈决策与固定点误判；即便 Bug 1 修好，stock 路径仍拿不到工具事件、仍零 step。</p>
</div>

<div class="qbox">
<h3>Bug 3　<code>multiprocessing.Event</code> 死锁（W81）</h3>
<p><b>现象：</b>学习进程崩溃后 producer 卡死停机。</p>
<p><b>根因：</b>硬 <code>terminate()</code> 子进程留下 semaphore 未释放 → 父侧 <code>Event.set()</code> 永久阻塞。<span class="src">[W81 §4]</span></p>
<p><b>修复：</b>改用<b>单向 <code>Pipe</code> + <code>RawValue('b')</code> stop 标志</b>，不再用 <code>multiprocessing.Event</code>。<span class="src">[W81 §4]</span></p>
<p><b>不修会怎样：</b>学习进程崩溃后 producer 卡死，默认开路径停机。</p>
</div>

<div class="qbox">
<h3>Bug 4　陈旧 q（H1 / W85）</h3>
<p><b>现象：</b>learner 永久死但 <code>published=1</code> → <code>is_ready</code> 永真 → 永久冻结陈旧 q。</p>
<p><b>根因：</b><code>is_ready()</code> 在 <code>published=1</code> 时永真、<code>_f1_learner_available()</code> 永过，无升级 / 告警 / 降级时限。<span class="src">[W84 §2-H1]</span></p>
<p><b>修复：</b><code>STALE_MAX</code> + <code>is_stale</code> + 一次性 <code>f1_stale_q</code> + 降级 S0。<span class="src">[W85 §1]</span></p>
<p><b>不修会怎样：</b>默认开下静默长期使用过期概率，无任何外部可见降级。</p>
</div>

<div class="qbox">
<h3>Bug 5　坏快照（H2 / W85）</h3>
<p><b>现象：</b>重启循环。</p>
<p><b>根因：</b>合法 JSON 但版本 / schema 错配；<code>policy.load</code> 在 <code>try</code> 外 → 子进程崩溃重启（每次重读坏文件、不隔离）。<span class="src">[W84 §2-H2]</span></p>
<p><b>修复：</b><code>snapshot_guard</code> 校验（版本 + schema + 内容哈希）+ 隔离 <code>.bad</code> + 回 S0 基线冷启动 + <code>policy.load</code> 移入 <code>try</code>。<span class="src">[W85 §2]</span></p>
<p><b>不修会怎样：</b>重启循环浪费 spawn，且下次启动重复读同一坏文件。</p>
</div>

<!-- ============================================================ §8 -->
<h2 id="sec8">§8　残余与风险</h2>
<ol>
  <li><b>UI/Cherry BLOCKED：</b>未起 electron 渲染层，不冒名 UI 通过。解锁 = <code>avail≥6144MB</code> + 登记 offset + TSL 通告后起自身实例 + 双通道 + 人类活测。<span class="src">[W84 §4]</span></li>
  <li><b>跨会话密度 / 人类回合起点 UNDECIDABLE：</b><code>session.idle</code> 未转发，单会话外推未证；解锁 = 多会话真实回合采集 + 离线 O5 复算 / 回合边界事件。<span class="src">[W84 §4]</span></li>
  <li><b>弱内存序不可移植：</b>发布序依赖 x86-64 TSO；ARM/POWER 需 release/acquire 或改 <code>mp.Queue</code>。<span class="src">[W81 §3]</span></li>
  <li><b><code>STALE_MAX</code> 未长周期标定：</b>默认 60s 与 lag 容差 +2 为工程取值，最优阈值未做长周期验证。<span class="src">[W85 §6]</span></li>
  <li><b>真实回合样本少：</b>仅 1 会话（W81/W82/W83 均单会话），不外推泛化。<span class="src">[W81 §9]</span></li>
  <li><b>共享核/桥既有 flapping：</b>外部现象，本支线未重启 / 未 kill；按 §4.15 协同面只读处理。<span class="src">[W82 §5-5；W83 §5]</span></li>
  <li><b><code>verified/counted</code> 盘上 null 的消费契约：</b>checkpoint 行 <code>verified=counted=null</code> 是未知占位，必须经 <code>attestation_for</code> join 取权威值；<code>None</code> ≠ 已验证。<span class="src">[W84 §2.1]</span></li>
</ol>

<!-- ============================================================ §9 -->
<h2 id="sec9">§9　验收建议</h2>
<p>以下为建议，供产品负责人选择；本报告不代替签收裁决。</p>

<h3>9.1 三项签收条件（建议选项）</h3>
<ol>
  <li><b>(a) 以 <code>model-conditional</code> 上限签收机器可验部分</b>：通道 A 28/28、红队 24/24、MDLT、性能、稀疏、O5（估计器级）。<span class="src">[W82/W83/W84]</span></li>
  <li><b>(b) 对 UI/Cherry 与跨会话密度作为条件项 / 后续项</b>，不带入本次签收（二者当前 BLOCKED / UNDECIDABLE）。<span class="src">[W84 §4]</span></li>
  <li><b>(c) 要求 <code>STALE_MAX</code> 长稳标定与正式 adapter 复取证作为后续证据</b>（W85 仅直跑回归，正式源仍为 W82/W83）。<span class="src">[W85 §6]</span></li>
</ol>

<h3>9.2 三项后续</h3>
<ol>
  <li><b>UI/Cherry：</b>资源满足后起自身实例，跑双通道 + 人类活测收口。<span class="src">[W84 §4]</span></li>
  <li><b>跨会话真实回合采集 + O5 离线复算：</b>补密度与回合起点固定点结论。<span class="src">[W84 §4]</span></li>
  <li><b>弱内存序可移植 / <code>STALE_MAX</code> 长稳标定 / attestation 轮转：</b>三项登记项逐一落长周期证据。<span class="src">[W81 §3；W84 §4；W85 §6]</span></li>
</ol>

<!-- ============================================================ §10 -->
<h2 id="sec10">§10　附录</h2>

<h3>10.1 证据索引</h3>
<ul>
  <li><code>test_reports/f38/f38b_w81_b4/20261201T182110Z/</code>（真实栈 B4 落地，adapter PASS）</li>
  <li><code>test_reports/f38/f38b_w82_ca_rt/20261201T183635Z/</code>（通道 A 28/28 + 红队 24/24）</li>
  <li><code>test_reports/f38/f38b_w83_mdlt/20261201T191125Z/</code>（MDLT P0–P3 PASS）</li>
  <li><code>test_reports/f38/f38b_w83_perf/20261201T190801Z/</code>（micro + e2e 性能）</li>
  <li><code>test_reports/f38/f38b_w84_gap/20261202T032938Z/</code>（查漏补缺 6 修 4 登记 + 回归）</li>
  <li><code>test_reports/f38/f38b_w85_gn004fix/20261201T195444Z/</code>（GN-004 H1/H2 修复 + 回归）</li>
</ul>

<h3>10.2 复算命令</h3>
<pre><code># 通道 A L1 / L2（经唯一入口适配器）
python test_reports/_harness/test_entry_adapter.py --cwd modules/模块14_崔判官系统 --script modules/模块14_崔判官系统/tests/w82_run_case.py --script-arg --layer --script-arg L1 --evidence-dir &lt;evid&gt;/L1
python test_reports/_harness/test_entry_adapter.py --cwd modules/模块14_崔判官系统 --script modules/模块14_崔判官系统/tests/w82_run_case.py --script-arg --layer --script-arg L2 --evidence-dir &lt;evid&gt;/L2

# MDLT（hard 闸门，recipe f38b_b4_f1v2_mdlt v1.0.0）
python .trae/specs/f38-b-cui-strategy-search/execution/E15/w83_mdlt.py --out &lt;evid&gt;/mdlt_b4

# 性能（micro + e2e）
python .trae/specs/f38-b-cui-strategy-search/execution/E15/w83_perf.py --out &lt;evid&gt;/perf

# 回归（直跑为回归，不是正式取证）
python -m pytest modules/模块14_崔判官系统/tests/test_f38b_w81_b4.py modules/模块14_崔判官系统/tests/test_f38b_w84_gap_closure.py modules/模块14_崔判官系统/tests/test_f38b_w85_gn004_fix.py -q</code></pre>
<p class="footnote">注：直跑为回归，正式证据以 <code>test_reports/_harness/test_entry_adapter.py</code>（MDLT 经 <code>mdlt_runner.py</code> hard 闸门）为准；<code>rc ≠ 结论</code>，过程返回码不等于产品结论。</p>

<h3>10.3 术语表</h3>
<table>
  <thead><tr><th class="l">术语</th><th class="l">含义</th></tr></thead>
  <tbody>
    <tr><td class="l">F1-v2</td><td class="l">本线第一代策略族第二代：Hawkes 递归 + Tier-1 剪枝 + 有界 H=3 + 在线校准</td></tr>
    <tr><td class="l">B4</td><td class="l">独立进程学习架构：决策进程读 q 快照，学习进程消费共享环并发布快照</td></tr>
    <tr><td class="l">Tier-1</td><td class="l">只保留稀有前兆信号的剪枝档（S2/S6 + dur_anom/deny_retry）</td></tr>
    <tr><td class="l">H=3</td><td class="l">有界强度窗口长度，保证单步成本与历史无关</td></tr>
    <tr><td class="l">STALE_MAX</td><td class="l">陈旧 q 墙钟上界（默认 60s，可 env 覆盖）；超界发 f1_stale_q 并降级 S0</td></tr>
    <tr><td class="l">fail-closed</td><td class="l">缺失 / 损坏 / 版本不符 / 陈旧均回 S0，宁可不学也不用坏数据</td></tr>
    <tr><td class="l">model-conditional</td><td class="l">claim 上限：只在声明的风险族与画布内成立，不外推真实世界</td></tr>
    <tr><td class="l">yang-yin 双判</td><td class="l">红队每案须阳（构造违规被检出）与阴（干净数据通过）同时成立</td></tr>
  </tbody>
</table>

<h3>10.4 与 W80 差异表</h3>
<table>
  <caption>表 14　W80 vs W86 差异<span class="unit">｜冲突时以本报告为准并注明出处</span></caption>
  <thead><tr><th class="l">维度</th><th class="l">W80</th><th class="l">W86</th></tr></thead>
  <tbody>
    <tr><td class="l">架构</td><td class="l">B3 活体线程 / mock</td><td class="l">B4 独立进程学习</td></tr>
    <tr><td class="l">默认</td><td class="l">F1-v2（arch 以 B3 为主）</td><td class="l">F1-v2 + arch=b4</td></tr>
    <tr><td class="l">通道 A</td><td class="l">20/20（进程内为主）</td><td class="l">28/28（L0–L5）</td></tr>
    <tr><td class="l">红队</td><td class="l">24/24（进程内）</td><td class="l">24/24 + 原生 E2B/E3B（dev 26/26）</td></tr>
    <tr><td class="l">MDLT</td><td class="l">无 B4+F1-v2 recipe</td><td class="l">PASS，recipe f38b_b4_f1v2_mdlt v1.0.0</td></tr>
    <tr><td class="l">鲁棒性</td><td class="l">—</td><td class="l">GN-004 H1/H2 修，H3 路由统一</td></tr>
    <tr><td class="l">性能口径</td><td class="l">p99 34–42µs（旧栈）</td><td class="l">micro B4 p99 30.20µs；逐轮比值中位 1.08 / 合并 1.11，2/5 轮 &gt;1.2</td></tr>
  </tbody>
</table>

<hr class="hr">
<p class="footnote">本报告由 W86 叶2 生成；单文件、图片全部 base64 内嵌、目录可跳、支持打印。数字未从原始 JSON 复算者已标 <code>[取自报表]</code>；BLOCKED / UNDECIDABLE 如实登记，未写成产品红绿；claim 上限 <code>model-conditional</code>。</p>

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
    n_b64 = html.count("data:image/png;base64,")
    n_img = len(re.findall(r"<img[^>]*src=\"data:image/png;base64,", html))
    n_toc = len(re.findall(r'href="#sec', html))
    ext = re.findall(r"https?://", html)
    forbidden = re.findall(r"产品可用|九成已达成|causal|已闭合", html)
    h2ids = re.findall(r'<h2 id="(sec\d+)"', html)
    expected_ids = ["sec%d" % i for i in range(11)]
    missing_ids = [x for x in expected_ids if x not in h2ids]
    fig2_ok = all(v in html for v in P99_ROUNDS)

    print("OUT:", OUT)
    print("bytes:", n_bytes)
    print("b64_prefix_count:", n_b64)
    print("imgs(base64):", n_img)
    print("toc_links(href=#sec):", n_toc)
    print("external_http_refs:", len(ext))
    print("forbidden_words:", len(forbidden), forbidden)
    print("h2_ids:", h2ids)
    print("missing_sec_ids:", missing_ids)
    print("fig2_p99_all5:", fig2_ok, P99_ROUNDS)
    print("unreplaced_tokens:", re.findall(r"@@FIG\d+@@", html))

    ok = True
    if n_b64 != 10:
        print("ERROR: base64 prefix count != 10", file=sys.stderr); ok = False
    if n_img != 10:
        print("ERROR: img count != 10", file=sys.stderr); ok = False
    if n_toc < 11:
        print("ERROR: toc link count < 11", file=sys.stderr); ok = False
    if ext:
        print("ERROR: external http refs present", file=sys.stderr); ok = False
    if forbidden:
        print("ERROR: forbidden words present", file=sys.stderr); ok = False
    if missing_ids:
        print("ERROR: missing sec ids", file=sys.stderr); ok = False
    if not fig2_ok:
        print("ERROR: fig2 p99 values incomplete", file=sys.stderr); ok = False
    if re.findall(r"@@FIG\d+@@", html):
        print("ERROR: unreplaced tokens", file=sys.stderr); ok = False
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
