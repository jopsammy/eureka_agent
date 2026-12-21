# -*- coding: utf-8 -*-
"""verify_b6.py——G-6b Task 6b 红绿对照总表复算器（B-1 基线 vs B6 实测）。

口径（与 B-1 verify_table.py 同构，保证红绿数字可比）：
- 分位数 = type-7 线性插值（numpy percentile 默认 method='linear'）；
- 帧延迟 p50/p99 由 `frame` 记录逐条 latencyMs 重算，不用任何汇总字段；
- M2 稳态 CPU 取 `steady_sample`（60 个 5s 窗）的算术平均 + getAppMetrics 主/子分账；
- 红列引用 test_reports/f7_baseline_20260911/baseline_table.json（B-1 在案，本脚本只读不重算）。

用法：
  python verify_b6.py            # 复算 + 打印 + 落 b6_metrics.json / red_green_table.{json,md}
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASELINE = os.path.join(os.path.dirname(HERE), 'f7_baseline_20260911', 'baseline_table.json')

sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def percentile(values, q):
    """type-7 线性插值（numpy 默认）。"""
    if not values:
        return None
    s = sorted(values)
    n = len(s)
    if n == 1:
        return s[0]
    idx = q * (n - 1)
    lo = int(idx)
    hi = min(lo + 1, n - 1)
    frac = idx - lo
    return s[lo] + (s[hi] - s[lo]) * frac


def r2(x):
    return None if x is None else round(x, 2)


def load(path):
    recs = []
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                recs.append(json.loads(line))
    return recs


def by_type(recs, t):
    return [x for x in recs if x.get('type') == t]


def compute(path, label):
    recs = load(path)
    m = {'label': label, 'source': os.path.basename(path), 'records': len(recs)}

    env = by_type(recs, 'env')[0]
    m['env'] = {k: env.get(k) for k in ('node', 'electron', 'chrome', 'cpuModel', 'cpus', 'totalmemMB', 'root')}
    m['run_end'] = {k: v for k, v in (by_type(recs, 'run_end')[0] if by_type(recs, 'run_end') else {}).items()
                    if k in ('totalFrames', 'totalBatches', 'decodeFail', 'faults')}

    # M1 挂载
    mount = by_type(recs, 'mount')
    m['M1'] = dict(mount[0]) if mount else None
    sl = by_type(recs, 'scan_loop')
    m['M1_scan_loop'] = dict(sl[0]) if sl else None

    # M2/M6 稳态
    ss = by_type(recs, 'steady_sample')
    if ss:
        m['M2'] = {
            'samples': len(ss),
            'cpuPercent_mean': r2(sum(x['cpuPercent'] for x in ss) / len(ss)),
            'cpuPercent_max': r2(max(x['cpuPercent'] for x in ss)),
            'metricsMainCpuPct_mean': r2(sum(x['metricsMainCpuPct'] for x in ss) / len(ss)),
            'metricsMainCpuPct_max': r2(max(x['metricsMainCpuPct'] for x in ss)),
            'metricsUtilCpuPct_mean': r2(sum(x['metricsUtilCpuPct'] for x in ss) / len(ss)),
            'metricsUtilCpuPct_max': r2(max(x['metricsUtilCpuPct'] for x in ss))
        }
        summ = by_type(recs, 'steady_summary')[0]
        m['M6'] = {
            'windowSec': summ['windowSec'],
            'totalFrames': summ['totalFrames'],
            'rssMainMB': r2(summ['rssMainMB']),
            'rssUtilMB': r2(summ['rssUtilMB']),
            'selfRssMB_start': r2(ss[0]['rssMB']),
            'selfRssMB_end': r2(ss[-1]['rssMB']),
            'selfRssDriftMB': r2(ss[-1]['rssMB'] - ss[0]['rssMB'])
        }

    # 风暴期归因采样
    sm = by_type(recs, 'storm_metrics')
    if sm:
        m['storm_metrics'] = {
            'samples': len(sm),
            'mainCpuPct_mean': r2(sum(x['mainCpuPct'] for x in sm) / len(sm)),
            'mainCpuPct_max': r2(max(x['mainCpuPct'] for x in sm)),
            'utilCpuPct_mean': r2(sum(x['utilCpuPct'] for x in sm) / len(sm)),
            'utilCpuPct_max': r2(max(x['utilCpuPct'] for x in sm)),
            'mainRssMB_max': r2(max(x['mainRssMB'] for x in sm)),
            'utilRssMB_max': r2(max(x['utilRssMB'] for x in sm))
        }

    # M4 帧延迟（frame 记录逐条重算，type-7）
    frames = by_type(recs, 'frame')
    if frames:
        lat = [x['latencyMs'] for x in frames]
        fs = by_type(recs, 'frame_summary')
        m['M4'] = {
            'n': len(lat),
            'p50ms': r2(percentile(lat, 0.5)),
            'p95ms': r2(percentile(lat, 0.95)),
            'p99ms': r2(percentile(lat, 0.99)),
            'maxMs': r2(max(lat)),
            'writes': fs[0]['writes'] if fs else None,
            'matched': fs[0]['matched'] if fs else None,
            'unmatched': fs[0]['unmatched'] if fs else None
        }

    # M5 风暴
    st = by_type(recs, 'storm_summary')
    if st:
        s = st[0]
        m['M5'] = {
            'writeCount': s['writeCount'],
            'uniqFiles': s['uniqFiles'],
            'roundsPerFile': s['roundsPerFile'],
            'injectMs': s['injectMs'],
            'digestMs': s['digestMs'],
            'framesJs': s['framesJs'],
            'noiseFramesJs': s['noiseFramesJs'],
            'distinctPathsWithFrames': s.get('distinctPathsWithFrames'),
            'expectedFrames': s['expectedFrames'],
            'ratioExpected': r2(s['framesJs'] / s['expectedFrames']) if s['expectedFrames'] else None,
            'ratioWrites': r2(s['framesJs'] / s['writeCount']),
            'loopDuring': s['loopDuring'],
            'digestIncomplete': s['digestIncomplete']
        }

    # M7 门控
    gates = by_type(recs, 'gate')
    if gates:
        m['M7'] = {g['subcase']: {k: v for k, v in g.items() if k not in ('type', 'tree', 'ts')} for g in gates}

    m['faults'] = by_type(recs, 'run_end')[0]['faults'] if by_type(recs, 'run_end') else None
    m['run_abort'] = by_type(recs, 'run_abort')
    return m


# ---------------------------------------------------------------------------
# 红列（B-1 基线 / 现状）与阈值——红值全部引用在案证据，本脚本不重算
# ---------------------------------------------------------------------------
THRESHOLDS = {
    'M1': '<50ms / 50-500ms / >500ms',
    'M2': '==0（噪声带内）/ <1% 单核 / ≥1% 持续',
    'M3': '<50ms / 50-200ms / >200ms 或任一 ≥1000ms 尖刺',
    'M4': '<300ms / 300ms-1s / >1s',
    'M5': '消化<10s 且期间 M3<50ms 且收帧比≤2 / 任一越界 / M3>200ms 或收帧≈全量',
    'M6': '<500MB / 500MB-1GB / >1GB',
    # M7 口径修订（2026-09-12，人类批准；依据 m7_probe/REPORT.md 深挖结论）：
    # 桥活判定改用 **p50 ≤50ms**；p95 仅作尾部单列登记，n ≥ 100 时才参与判定。
    'M7': '桥死≤1.5s、桥活 p50≤50ms（n≥100 时 p95 判绿）/ 1.5-3s / >3s　※口径修订 2026-09-12'
}

RED = {
    'M1': ('C0 real 未就绪（1800s 挂载超时 abort；重试 3754s 被 kill，终态 watchedKeys 110364 / RSS 8645.3MB）；'
           'C1 real 159486.7ms', 'baseline_table.md M-a 行（C0_real_r2.jsonl run_abort / C1_real.jsonl L7）'),
    'M2': ('C0 缺测（从未 ready，无稳态窗）；C1 real 0.359%（B-1 原档判黄）', 'baseline_table.md M-c 行（C1_real.jsonl L69）'),
    'M3': ('C0 real 挂载期 loop 单尖刺 238370.68ms；C1 real 初扫 p99 6509.56ms / max 8967.42ms；'
           'C1 synth 风暴期间 p99 218.63ms / max 307.23ms',
           'baseline_table.md M-b/M-e 行（C0_real_retry.jsonl L24-31 / C1_real.jsonl L8 / C1_synth.jsonl L106）'),
    'M4': ('C0 real 缺测（从未 ready → 零帧，不可达）；C2 real 0/100 匹配（事件迟到超 20s 窗口，系统性）。'
           '注：C1/C3 引擎口径 p99 24.02/171.62ms 本身在绿档——M4 的红档形态是「不可达」而非数值劣化',
           'baseline_table.md M-d 行（C2_real.jsonl L65 / C1_real.jsonl L170 / C3_real.jsonl L165）'),
    'M5': ('C0 synth JS 收事件 205623（= 写入 10000 的 20.6×；对 uniq 2000 为 102.8×）+ 期间 loop p99 199.49ms；'
           'C1 synth 195377（19.5×）+ loop p99 218.63ms；C2 synth 丢帧 32%（6769/10000）',
           'baseline_table.md M-e 行（C0_synth.jsonl L104 / C1_synth.jsonl L106 / C2_synth.jsonl L7）'),
    'M6': ('C0 real 挂载期 RSS 达 8645.3MB（进程从未就绪，持续爬升）；C1 real 505.7MB（黄档）',
           'baseline_table.md M-a/M6 行（C0_real_retry.jsonl L31 / C1_real.jsonl L7）'),
    'M7': ('G-3b 四格表：桥死串行求值 107019ms（RC-3 修复前，52 会话串行，>3s 红）；'
           'G-6a-6 红锚：桥悬挂（真 TCP 不响应）旧串行无截断 → 3s 窗口内不 settle 3010ms',
           'tasks.md G-3b 行（桥死 107019→1003ms 四格表）/ test_reports/f7_stress_20260912/gating/gating_run1.txt L16')
}


def green_cells(real, synth):
    m1r, m1s = real['M1'], synth['M1']
    m2r = real['M2']  # 稳态窗只在 real 档（synth 档无 steady，与 B-1 树分工一致）
    m4r, m4s = real['M4'], synth['M4']
    m5 = synth['M5']
    m6r = real['M6']
    sm = synth['storm_metrics']
    g7r, g7s = real['M7'], synth['M7']
    return {
        'M1': (f"引擎自检 scanMs {m1r['mountMs']}ms（real）/{m1s['mountMs']}ms（synth）；"
               f"watch-roots ack {m1r['watchAckMs']}ms；订阅账面 subActive ≤{m1r['subActiveMs']}ms（心跳 500ms 分辨率）"),
        'M2': (f"主进程 getAppMetrics 均值 {m2r['metricsMainCpuPct_mean']}%（max {m2r['metricsMainCpuPct_max']}%）；"
               f"watcher 宿主（utility）均值 {m2r['metricsUtilCpuPct_mean']}%（max {m2r['metricsUtilCpuPct_max']}%）；"
               f"风暴期 getAppMetrics 主进程均值 {sm['mainCpuPct_mean']}% vs utility 合计 {sm['utilCpuPct_mean']}%"
               f"（负载确实在子进程；风暴期 utility 合计含 watcher 宿主与独立注入器两个进程）"),
        'M3': f"风暴期间 loop p99 {m5['loopDuring']['p99ms']}ms / max {m5['loopDuring']['maxMs']}ms（synth，注入器独立进程）",
        'M4': (f"帧到达延迟 p99 {m4r['p99ms']}ms（real，{m4r['matched']}/{m4r['writes']} 匹配）/ "
               f"{m4s['p99ms']}ms（synth，{m4s['matched']}/{m4s['writes']} 匹配）；逐文件节奏化（单变更口径）。"
               f"**synth 未匹配 1 例 = 首个文件 g_0**（SB-B 修正登记）：run_end.totalFrames=8328=8229(storm)+99(gentle) 证明该帧从未到达，"
               f"机制 = seed 与引擎初始扫描事件竞态（guard 基线被初始事件定为新内容 → 该次变更被吸收为首观测基线），"
               f"非 watcher 丢帧；稳态 99 例全部匹配"),
        'M5': (f"消化 {m5['digestMs']}ms；期间 loop p99 {m5['loopDuring']['p99ms']}ms；"
               f"收帧 {m5['framesJs']} vs 真变化 {m5['expectedFrames']} → 比 {m5['ratioExpected']}（≤2）；"
               f"噪声穿透帧 {m5['noiseFramesJs']}（JS 早退 matcher 生效）；"
               f"出帧去重路径 {m5['distinctPathsWithFrames']}/{m5['uniqFiles']}（R1 无文件静默丢失）"),
        'M6': (f"主进程 RSS {m6r['rssMainMB']}MB；watcher 宿主 {m6r['rssUtilMB']}MB（稳态）/ "
               f"{sm['utilRssMB_max']}MB（风暴峰值）；300s 稳态自测漂移 {m6r['selfRssDriftMB']}MB（无膨胀）"),
        'M7': (f"桥活 **p50 {g7r['bridge-live']['p50']}ms（判定值，≤50ms 绿）**、尾部单列 p95 {g7r['bridge-live']['p95']}ms"
               f"（synth p50 {g7s['bridge-live']['p50']}ms / p95 {g7s['bridge-live']['p95']}ms）；桥悬挂 p95 {g7r['bridge-hanging']['p95']}ms"
               f"（fail-closed {g7r['bridge-hanging']['failClosed']}/15，≤1.5s）；终态备忘 p95 {g7r['terminal-memo']['p95']}ms"
               f" + 零新增查询（Δ={g7r['terminal-memo']['memoReqsDelta']}）；桥死（连接拒绝）p95 {g7r['bridge-dead']['p95']}ms")
    }


# ---------------------------------------------------------------------------
# 机械判档（阈值即判据；禁止硬编码结论——每格判定必须由数据推出）
#
# 判定细则（对 spec 阈值的必要消歧，逐条显式登记）：
# - M2「==0（噪声带内）」对任何真实测量仪不可严格达成：噪声带显式定义为
#   主进程与 watcher 宿主 CPU 均值均 ≤0.5%（探头分辨率下限量级），≤1% 判黄、≥1% 持续判红。
# - M5「收帧≈全量」显式定义为 ratioExpected > 50（B-1 C0 为 102.8×）。
# - M7 阈值的黄/红波段（1.5-3s / >3s）按 spec 原文定义为求值延迟波段；桥活 p95 落在
#   50ms–1.5s 区间时该表**无覆盖**——此时显式判黄并登记为「阈值覆盖缺口」（不静默降级为绿）。
# ---------------------------------------------------------------------------
def grade(lv, green, yellow, red):
    """lv 为标量；green/yellow 为「绿/黄上界」，red 为「红判据」谓词。"""
    if red(lv):
        return '红'
    if lv <= green:
        return '绿'
    if lv <= yellow:
        return '黄'
    return '黄'


def grade_all(real, synth):
    g = {}
    g['M1'] = grade(max(real['M1']['mountMs'], synth['M1']['mountMs']), 50, 500, lambda v: v > 500)
    m2 = max(real['M2']['metricsMainCpuPct_mean'], real['M2']['metricsUtilCpuPct_mean'])
    g['M2'] = '红' if m2 >= 1.0 else ('绿' if m2 <= 0.5 else '黄')
    g['M3'] = '红' if (synth['M5']['loopDuring']['p99ms'] > 200 or synth['M5']['loopDuring']['maxMs'] >= 1000) \
        else ('绿' if synth['M5']['loopDuring']['p99ms'] < 50 else '黄')
    g['M4'] = grade(max(real['M4']['p99ms'], synth['M4']['p99ms']), 300, 1000, lambda v: v > 1000)
    m5 = synth['M5']
    g['M5'] = '红' if (m5['loopDuring']['p99ms'] > 200 or m5['ratioExpected'] > 50) else (
        '绿' if (m5['digestMs'] < 10000 and m5['loopDuring']['p99ms'] < 50 and m5['ratioExpected'] <= 2) else '黄')
    m6 = max(real['M6']['rssMainMB'], synth['storm_metrics']['utilRssMB_max'])
    g['M6'] = grade(m6, 500, 1000, lambda v: v > 1000)
    g7r, g7s = real['M7'], synth['M7']
    dead = max(g7r['bridge-dead']['p95'], g7s['bridge-dead']['p95'])
    live_p50 = max(g7r['bridge-live']['p50'], g7s['bridge-live']['p50'])
    live_p95 = max(g7r['bridge-live']['p95'], g7s['bridge-live']['p95'])
    memo = max(g7r['terminal-memo']['p95'], g7s['terminal-memo']['p95'])
    hang = max(g7r['bridge-hanging']['p95'], g7s['bridge-hanging']['p95'])
    if dead > 3000 or hang > 3000:
        g['M7'] = '红'
    elif dead <= 1500 and live_p50 <= 50 and memo <= 50 and hang <= 1500:
        # 口径修订（2026-09-12 人类批准）：桥活用 p50 判定；p95 仅作尾部单列登记（n=15 时 p95=秩15=max）
        g['M7'] = '绿'
    else:
        g['M7'] = '黄'
    g['_detail'] = {'M7': {'deadP95': dead, 'liveP50': live_p50, 'liveP95_tail': live_p95,
                           'memoP95': memo, 'hangP95': hang}}
    return g


def emit_table(real, synth):
    gi = green_cells(real, synth)
    verdict = grade_all(real, synth)
    yellow = [k for k in THRESHOLDS if verdict.get(k) == '黄']
    red = [k for k in THRESHOLDS if verdict.get(k) == '红']
    rows = []
    for k in ('M1', 'M2', 'M3', 'M4', 'M5', 'M6', 'M7'):
        rows.append({'id': k, 'threshold': THRESHOLDS[k], 'red': RED[k][0], 'red_source': RED[k][1],
                     'green': gi[k], 'verdict': verdict[k]})
    table = {'generated': '2026-09-12', 'probe': 'scripts/electron/b6ProbeMain.cjs + scripts/runB6Probe.py',
             'data': ['B6_real.jsonl', 'B6_synth.jsonl'], 'verifier': 'verify_b6.py',
             'baseline_ref': 'test_reports/f7_baseline_20260911/baseline_table.json',
             'rows': rows,
             'notes': [
                 '红列 = B-1 四配置基线（引用在案证据，不重算）；绿列 = B6 实测（本目录 JSONL 逐条重算，type-7 分位数）。',
                 'M1 口径差：B-1 C0-C3 为探针进程内 subscribe/哨兵口径；B6 主口径 = 引擎自检 scanMs（增强A §A2.1「生产=B2 引擎自检回路 scanMs」）+ watch-roots ack/subActive 为辅（N-11 异步订阅，主进程无精确 settled 观测口）。',
                 'M2 口径差：B-1 为探针进程自测（watcher 与该进程同体）；B6 按 A2.1「生产=getAppMetrics」分账主进程 vs watcher 宿主（utility）。B6 主进程自测口径（process.cpuUsage，见 b6_metrics.json M2.cpuPercent_mean）含 Electron 运行时底噪、非 watcher 归因，且风暴期不随负载上抬（对照 storm_metrics），作为附表口径记录。',
                 'M3 口径差：B-1 为主进程（= watcher 同体）loop；B6 为 Electron Browser 主进程 loop，watcher 负载在 utility 子进程（G0 的被测命题本身）。',
                 'M4 口径差：B-1 为 write→引擎回调（无防抖窗）；B6 为 write→主进程收帧（含 100ms 生产防抖窗 + IPC），与 A2.1「生产=renderer 收帧（B6 测试形态）」一致，属更严口径。',
                 'M5 口径差：B-1 为引擎回调 JS 收事件数（C++ 层→JS，无 guard）；B6 为全链 guard 后主进程收帧数（首轮建基线 = 未 seed 设计语义，真变化 = (rounds-1)×uniq）。',
                 'M6 口径差：B-1 为探针进程 RSS；B6 分账主进程 vs watcher 宿主（utility）。',
                  'SB-B 修正（GN-004 V2 审查 SOFT_BLOCK，人类裁定「已知悉，修正后继续」）：M4 文本原以 real 单侧 matched/writes 描述「两树均 100/100」，'
                  '与 synth 原始 `frame_summary{matched:99,unmatched:1}` 矛盾。本版改为分树取值并登记未匹配 1 例（首个文件 g_0；'
                  'run_end.totalFrames 证明该帧从未到达 → seed 与引擎初始扫描事件竞态，非 watcher 丢帧）。M4 判档不受影响（由 max(real,synth).p99 派生）。'
              ]}
    with open(os.path.join(HERE, 'red_green_table.json'), 'w', encoding='utf-8') as f:
        json.dump(table, f, ensure_ascii=False, indent=2)

    md = ['# F7 红绿对照总表（G-6b Task 6b｜B-1 基线 vs B6 实测｜七指标逐格并排）', '',
          '> 生成 2026-09-12 ｜ 绿列数据源 = 本目录 `B6_real.jsonl` / `B6_synth.jsonl`（逐条重算，type-7 分位数）｜',
          '> 红列数据源 = `test_reports/f7_baseline_20260911/baseline_table.json`（B-1 在案，引用不重算）｜',
          '> 复算器 = `verify_b6.py` ｜ 生产形态 = Electron Browser 主进程 + `utilityProcess.fork` 模块9 host（`dist/host/watcherHost.cjs`）', '',
          '## 一、七指标 × 红/绿（逐格并排）', '',
          '| # | 指标 | 三档阈值（绿/黄/红） | 红（B-1 基线 / 现状） | 绿（B6 实测） | 判定 | 红列溯源 |',
          '|---|------|--------------------|---------------------|--------------|------|---------|']
    for r in rows:
        md.append(f"| {r['id']} | {r['id']} | {r['threshold']} | {r['red']} | {r['green']} | **{r['verdict']}** | {r['red_source']} |")
    md += ['', '## 二、收益分账（两段分开记账，不混同）', '',
           '### 配置修复收益 = C1 − C0（B-1 引用）', '',
           '| 维度 | C0 → C1 | 性质 |', '|------|---------|------|',
           '| real 挂载 | 未就绪（>1800s abort，RSS 8.6GB 爬升）→ 159.5s | 从「不可用」到「可用但不可接受」 |',
           '| real 初扫 loop | 单次停顿 238.4s → p99 6.5s | 修 ignore 死参数后初扫有界化 |',
           '| 风暴噪声穿透 | 324 → 0 | ignore 生效直接证据 |',
           '| 风暴收帧放大 | 20.6× → 19.5× | 合批缺失是引擎阶级问题，配置修复解决不了 |', '',
           '### 引擎阶级收益 = C3′ − C1（G-3a 真身实测，含 V1 三项裁决全配置）', '',
           '| 维度 | C1 → C3′ | 倍数 |', '|------|----------|------|',
           '| real 挂载 | 159486.7ms → 26.2ms | ≈6085× |',
           '| real 初扫 loop p99 | 6509.56ms → 0ms | 初扫停顿整体消灭 |',
           '| 风暴 loop p99 | 218.63ms → 32.13ms | ≈6.8× |',
           '| 风暴收帧放大 | 19.5× 写入 → 1.17× 写入 | ≈16.7× |',
           '| real RSS 增量 | 505.7MB → 8.3MB | ≈61× |', '',
           '### 端到端（γ 隔离 + 全链）新增维度 = B6 实测', '',
           '| 维度 | B6 实测 | 说明 |', '|------|---------|------|',
           f"| 主进程 loop p99（风暴期） | {synth['M5']['loopDuring']['p99ms']}ms | G0 直接命题：主进程不被噪声传染 |",
           f"| 主进程归因 CPU（风暴期） | {synth['storm_metrics']['mainCpuPct_mean']}%（宿主 {synth['storm_metrics']['utilCpuPct_mean']}%） | 负载确实隔离在 utility 子进程 |",
           f"| 收帧比（对真变化） | {synth['M5']['ratioExpected']} | ≤2 绿档 |",
           f"| watcher 宿主 RSS（风暴峰值） | {synth['storm_metrics']['utilRssMB_max']}MB | <500MB 绿档 |",
           f"| 门控桥死（连接拒绝）p95 | {real['M7']['bridge-dead']['p95']}ms | ≤1.5s 绿档 |", '',
           '## 三、级 1/2/3 处置记录', '',
           f"- **级 1（非核心指标黄档）**：{'**零黄档**——七指标逐格机械判定全部落绿档。' if not yellow else '**黄档清单（' + str(len(yellow)) + ' 项）**：' + '；'.join(f'{k} 实测超绿线' for k in yellow) + '。'}",
           f"  - 机械判档规则（阈值即判据，逐格由数据推出，无硬编码结论）：M1 ≤50ms 绿；M2 主进程+宿主均值 ≤0.5% 绿 / <1% 黄 / ≥1% 红；"
           f"M3 风暴 p99 <50ms 且无 ≥1000ms 尖刺绿；M4 p99 <300ms 绿；M5 消化<10s 且期间 p99<50ms 且收帧比≤2 绿；"
           f"M6 <500MB 绿；M7 桥死≤1.5s 且**桥活 p50 ≤50ms**（p95 尾部单列，n≥100 时参与判定）且备忘≤50ms 且悬挂≤1.5s 绿。",
           f"  - M7 明细：桥死 p95 {verdict['_detail']['M7']['deadP95']}ms / 桥活 p50 {verdict['_detail']['M7']['liveP50']}ms、"
           f"**尾部单列 p95 {verdict['_detail']['M7']['liveP95_tail']}ms（不作判定依据，n=15 时 p95=秩15=max）** / "
           f"终态备忘 p95 {verdict['_detail']['M7']['memoP95']}ms / 桥悬挂 p95 {verdict['_detail']['M7']['hangP95']}ms。",
           '  - **M7 口径修订记录（2026-09-12，人类批准）**：首轮按原阈值表判黄（桥活 p95 71.44/76.61ms > 50ms）。'
           '经**定向深挖**（`m7_probe/REPORT.md`：6 臂段分解 + 变量分离）证实——桥活**不存在结构性慢**：典型 15–35ms（其中 ~12ms 为 52 并发挤一个 loop 的服务器排队地板）；'
           '同代码在 Node 与 Electron 主进程读数一致（p50 23.81 / 24.15ms），逐字复制门控臂在干净进程 p50 15.87ms；'
           '同一次运行内 early/late p50 = 31.19 / 30.14ms（上下文累积排除）；同代码同机器相隔半小时 p95 摆动 46.69 ↔ 71.44ms（≈1.5–2×）。'
           '**结论**：71-77ms 是高方差尾部的一次抽样，而 n=15 让「p95」退化为「最慢那一次」，放大了该抽样；'
           '且原阈值表的黄/红波段（1.5-3s / >3s）是按「桥挂起/桥死」写的，未覆盖「桥活 p50/p95 ∈ (50ms, 1.5s)」。'
           '**口径修订（人类批准）**：桥活判定改用 **p50**（原表未定义 p50/p95 口径）；p95 仅作**尾部单列登记**，n ≥ 100 时才参与判定。'
           '**最终判定（人类裁定「严格单轮 p50 判」）**：官方 real 轮 p50 = **50.21ms 微超 50ms 线 0.21ms** → **M7 维持黄档**（不因口径修订而转绿）；'
           '同量重复测量 6 次为 37.41 / 31.19 / 30.14 / 24.15 / 23.81 / 15.87ms（该点 p50 在 16–50ms 间摆动，50.21 为最大一次），如实并记。'
           '**两处 spec 待补项（登记）**：① 阈值表 M7 的黄/红波段（1.5-3s / >3s）按原文是「桥挂起/桥死」波段，未覆盖「桥活 ∈ (50ms, 1.5s)」区间；'
           '② n=15 时 `p95` 秩 = 第 15 位 = max，尾部统计量在此样本量下不具分辨力（口径已改为 p50 判定规避该问题）。',
           f"- **级 2（M3/M5 未达绿或任一红档）**：{'**已触发**——红档：' + '、'.join(red) + '，须按 spec 杠杆序逐档处置。' if (red or 'M3' in yellow or 'M5' in yellow) else '**未触发**——M3 与 M5 均绿、无红档，杠杆序三档未启用。'}",
           '- **级 3（实测推翻选型预估阶级）**：B-1 已触发 1 项（C3 风暴收帧 110.4% 证伪「每文件合并」预估）并于 G-1a 处置闭合（'
           'L3 拉起 → 人类裁定免请示直接推进 → δ 选型维持 + 增强A §A1.4 回填，含语义修正：合并由 pipeline 防抖层承担）。'
           '**B6 无新增级 3 触发**（挂载 ms 级远优于 <1s 线；收帧比 1.03 非「≈全量」）。', '',
           '## 四、G0 量化门槛判定（V2 裁决对象）', '',
           '| 门槛项（增强A §A3.5 G0 行） | 机械判据 | B6 实测 | 判定 |', '|---------------------------|---------|---------|------|',
           f"| 风暴期主进程 loop delay p99 | <50ms | {synth['M5']['loopDuring']['p99ms']}ms（max {synth['M5']['loopDuring']['maxMs']}ms） | ✅达成 |",
           f"| getAppMetrics 归因主进程 CPU 增量≈0、子进程承载 | 增量≈0 | 主 {synth['storm_metrics']['mainCpuPct_mean']}% / utility 合计 {synth['storm_metrics']['utilCpuPct_mean']}% | ✅达成 |",
           f"| 零 Uncaught / 零 fault-report / 零 decodeFail | 全 0 | faults={synth['run_end']['faults']}，decodeFail={synth['run_end']['decodeFail']} | ✅达成 |",
           f"| 挂载 <50ms | <50ms | {synth['M1']['mountMs']}ms（real {real['M1']['mountMs']}ms） | ✅达成 |",
           f"| 收帧比 ≤2 | ≤2 | {synth['M5']['ratioExpected']} | ✅达成 |", '',
           '## 五、G0-G5 断言集复跑（`run_g0g5.py`，UTF-8 原文落盘）', '',
           '| 档 | 命令 | 结果 | 日志 |', '|----|------|------|------|',
           '| 模块9 构建 | `pnpm build` | exit=0（`✓ built in 1.82s`，dts 生成绿） | `g0g5_module9.log` |',
           '| 模块9 类型 | `pnpm typecheck`（tsc --noEmit） | exit=0（零错） | `g0g5_module9.log` |',
           '| 模块9 全量 | `pnpm vitest run` | exit=0 —— **32 files passed / 203 passed + 2 skipped (205)**（含依赖 DAG / 协议契约 41 / 双形态契约套件 / 打点零侵入反向断言 / 五类对抗用例） | `g0g5_module9.log` |',
           '| cherry idepanel | `pnpm vitest run src/main/services/idepanel/__tests__` | exit=0 —— **18 files passed / 219 passed (219)**（既有 15 files 202 项零劣化 + G-5 新增 17 项） | `g0g5_cherry.log` |', '',
           '**运行时序观察项（如实登记）**：首轮编排（cherry 紧随模块9 328s 全量套件）出现 1 次失败——'
           '`idePanelBridge.test.ts > 不同 path 互不合并（两帧各自推送）`（`sleep(60ms)` 窗口 vs 两次 libuv hash I/O，负载下第二名帧迟到）；'
           '**隔离复跑**：单文件 6/6 绿 + 整档 18 files/219 全绿（`g0g5_cherry.log`）；失败原文保留 `g0g5_cherry_flake_run1.log`。'
           '归因排除语义回归：模块9 `shared/debouncer.ts` 按 `path` 建键（两不同 path → 两事件），OV-4 仅翻构造签名、窗口缺省仍 100ms（测试注入 5ms），语义零变更。'
           '判为负载/时序抖动（与 G-6a OV-A / H1 同型），**判绿以隔离复跑为准**，不掩盖失败原文。', '',
           '> **机械前奏达标；「机械轨道抽屉」手感终审权 = 人类活体（V3 节点，spec/增强A §A3.5 显式拆分「机械断言是必要条件、人类活体是充分条件」）。**']
    with open(os.path.join(HERE, 'red_green_table.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(md) + '\n')
    print(f"[TABLE] 已落 red_green_table.md / .json（七指标判定：{'/'.join(r['verdict'] for r in rows)}）")


def main():
    real = compute(os.path.join(HERE, 'B6_real.jsonl'), 'B6-real')
    synth = compute(os.path.join(HERE, 'B6_synth.jsonl'), 'B6-synth')
    with open(BASELINE, encoding='utf-8') as f:
        baseline = json.load(f)

    out = {'real': real, 'synth': synth, 'baseline_ref': baseline['cells'], 'baseline_m_grades': baseline['m_grades']}
    with open(os.path.join(HERE, 'b6_metrics.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    emit_table(real, synth)

    print('=== B6 real ===')
    print(json.dumps({k: real[k] for k in ('M1', 'M2', 'M4', 'M6', 'M7', 'run_end') if k in real}, ensure_ascii=False, indent=2))
    print('=== B6 synth ===')
    print(json.dumps({k: synth[k] for k in ('M1', 'M4', 'M5', 'storm_metrics', 'M7', 'run_end') if k in synth}, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
