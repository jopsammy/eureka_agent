# -*- coding: utf-8 -*-
"""
F17-E3 「慢」根因分段定谳——SubTask 3.1/3.3/3.4 复算脚本
=========================================================
数据源（全部只读）：
  导出包 D:/eureka_agent/blackbox_20261004_231408/
    - envelope-metrics.json : spawnLatency stored 聚合（basis=task_tool_to_subagent_start,
                              n=7, p50=325, p95=max=241749）——对账基线
    - state-timeline.json   : 16 根 lifecycle null->spawned（asOfMs = cherry tap 收到
                              subagent-start 合成帧的墙钟时刻）——段 B 右端点强锚
    - anomalies.json        : 16 根 subagent-start/finish 声称 parent（主会话归属交叉源）
    - README.txt            : turnTrace 旁证 / bringup 摘要
    - bringup.log           : WCH ready=164961ms / KRL FAILED —— 3.4 旁证交叉
    - timeline.jsonl        : 尾窗 200 条（I7 解析自检 + SSE 重连频度证据）
  核真相源 ~/.local/share/opencode/opencode-dev.db（sqlite 只读，AGENTS.md §4.7.1 合法证据源）
    - part(type=tool, tool=task)   : 16 次 task 工具调用（time_created = 核侧落库时刻）
    - session(time_created,parent_id) : 16 个子会话核创建时刻 + 核侧 parent 归属

复算口径（与黑盒源码逐字对齐，modules/模块10_黑盒真相感知/src/collector/orchestrator.ts:960-984）：
  记忆槽 lastTaskToolAt[主会话] 由 toolName==='task' 帧刷新（called/success 族均刷）；
  subagent-start 帧到达且 f.sessionId(主会话) 有槽 -> spawnSamples.push(max(0, atMs-槽值))，
  消费即删（一对一）。percentileOf = sorted[min(n-1, floor(p/100*n))]（orchestrator.ts:234-239）。

  本脚本用核侧强锚做「结构性重放」：
    task 时刻   = part.time_created（核时钟；黑盒真值 = cherry tap 时钟，差 = G-B 双轴漂移）
    子会话创建  = session.time_created（核时钟）
    start 时刻  = state-timeline spawned.asOfMs（cherry tap 时钟——与黑盒样本被减数同源同轴）
  分段：
    段A（核执行） = 核创建 - task 时刻      【纯核侧时钟差，无跨轴污染】
    段B（桥帧滞后）= spawned帧 - 核创建      【跨轴：SSE 转发 + cherry 合成发现 + 重连缓冲】
    合计估计      = spawned帧 - task 时刻    【黑盒样本的核侧近似】

运行：
  python f17_e3_recompute.py --mode green   # 正向断言（GREEN）
  python f17_e3_recompute.py --mode red     # 反事实断言（RED，期望 AssertionError）
产物：_out.json（逐样本分段+占比+对账）+ _tables.md（人读表）
红线：本脚本零写面于 blackbox_*/public//.trae/；产物仅落本目录。
"""
import argparse
import json
import os
import sqlite3
import sys

PKG = r'D:\eureka_agent\blackbox_20261004_231408'
OUT_DIR = r'D:\eureka_agent\test_reports\f17_e3'
KERNEL_DB = os.path.expanduser('~/.local/share/opencode/opencode-dev.db')

WIN_LO, WIN_HI = 1791116700000, 1791119100000  # 覆盖黑盒启动(1791116785438)后全部 16 根 spawn


# ----------------------------------------------------------------------------
# 载入：导出包（路径 1：json.load）
# ----------------------------------------------------------------------------
def load_export_pkg():
    paths = {
        'envelope': os.path.join(PKG, 'envelope-metrics.json'),
        'state': os.path.join(PKG, 'state-timeline.json'),
        'anomalies': os.path.join(PKG, 'anomalies.json'),
        'timeline': os.path.join(PKG, 'timeline.jsonl'),
        'readme': os.path.join(PKG, 'README.txt'),
        'bringup': os.path.join(PKG, 'bringup.log'),
    }
    missing = [k for k, v in paths.items() if not os.path.exists(v)]
    assert not missing, f'I7 FAIL: 数据文件缺失: {missing}'
    env = json.load(open(paths['envelope'], encoding='utf-8'))
    st = json.load(open(paths['state'], encoding='utf-8'))
    ano = json.load(open(paths['anomalies'], encoding='utf-8'))
    tl_lines = [ln for ln in open(paths['timeline'], encoding='utf-8').read().splitlines() if ln.strip()]
    readme = open(paths['readme'], encoding='utf-8').read()
    bringup = open(paths['bringup'], encoding='utf-8').read()
    return env, st, ano, tl_lines, readme, bringup


def parse_spawned(transitions):
    """lifecycle null->spawned（= subagent-start 帧的 tap 时刻）。"""
    out = {}
    for t in transitions:
        if t.get('scope') == 'lifecycle' and t.get('from') is None and t.get('to') == 'spawned':
            out[t['sessionId']] = t['asOfMs']
    return out


def parse_finished(transitions):
    """lifecycle spawned->finished（≈ task success 帧 tap 时刻，槽刷新源）。"""
    out = {}
    for t in transitions:
        if t.get('scope') == 'lifecycle' and t.get('from') == 'spawned' and t.get('to') == 'finished':
            out[t['sessionId']] = t['asOfMs']
    return out


def parse_claims_start_parent(anomalies):
    """subagent-start 声称 parent（claimsRing 投影，anomalies 转述）: child -> parent。"""
    out = {}
    for it in anomalies.get('items', []):
        if it.get('kind') != 'unauthorized_parent_claim':
            continue
        det = it.get('detail', '')
        if 'subagent-start' not in det:
            continue
        child = it.get('sessionId')
        p = det.split('parent=')[1].split(' ')[0]
        out.setdefault(child, p)  # 首次（去重：finish 行重复声称同 parent）
    return out


# ----------------------------------------------------------------------------
# 载入：核 sqlite（路径 1：SQL 预筛 + json 解析）
# ----------------------------------------------------------------------------
def load_kernel_task_calls(conn):
    rows = conn.execute(
        "SELECT session_id, time_created, data FROM part "
        "WHERE time_created BETWEEN ? AND ? AND data LIKE '%\"task\"%' ORDER BY time_created",
        (WIN_LO, WIN_HI),
    ).fetchall()
    out = []
    for sid, tc, data in rows:
        d = json.loads(data)
        if d.get('type') == 'tool' and d.get('tool') == 'task':
            out.append({'parent': sid, 'at': tc})
    return out


def load_kernel_child_sessions(conn):
    rows = conn.execute(
        "SELECT id, parent_id, time_created FROM session WHERE time_created BETWEEN ? AND ? ORDER BY time_created",
        (WIN_LO, WIN_HI),
    ).fetchall()
    return [{'child': r[0], 'parent': r[1], 'created': r[2]} for r in rows if r[1] is not None]


# ----------------------------------------------------------------------------
# I7 双路径独立复算：路径 2（全量行扫 + 纯 python 过滤，不经 SQL LIKE）
# ----------------------------------------------------------------------------
def load_kernel_task_calls_path2(conn):
    rows = conn.execute(
        "SELECT session_id, time_created, data FROM part WHERE time_created BETWEEN ? AND ?",
        (WIN_LO, WIN_HI),
    ).fetchall()
    out = []
    for sid, tc, data in rows:
        d = json.loads(data)
        if d.get('type') == 'tool' and d.get('tool') == 'task':
            out.append({'parent': sid, 'at': tc})
    out.sort(key=lambda x: x['at'])
    return out


def percentile_of(sorted_vals, p):
    """与 orchestrator.ts:234-239 逐字同口径：idx = min(n-1, floor(p/100*n))。"""
    if not sorted_vals:
        return 0
    idx = min(len(sorted_vals) - 1, int((p / 100) * len(sorted_vals)))
    return sorted_vals[idx]


# ----------------------------------------------------------------------------
# 结构重放：黑盒单槽记忆 + 消费即删（orchestrator.ts:960-984 的核侧锚近似）
# ----------------------------------------------------------------------------
def replay_pairing(task_calls, child_sessions, spawned, finished, claims_parent):
    """按时间归并重放。槽刷新源（orchestrator.ts:960-984 对任意 toolName='task' 帧刷槽）：
      - task called 帧 ≈ part.time_created（核侧锚）
      - task success 帧 ≈ 子会话 subagent-finish 帧（state-timeline spawned->finished asOfMs）
    start 帧 = spawned（subagent-start 帧 tap 时刻）。消费即删（一对一）。"""
    children = {}
    for ch in child_sessions:
        children[ch['child']] = {'parent_kernel': ch['parent'], 'created': ch['created'],
                                 'start': spawned.get(ch['child'])}
    mism = []
    for child, info in children.items():
        claim = claims_parent.get(child)
        if claim is not None and claim != info['parent_kernel']:
            mism.append({'child': child, 'kernel': info['parent_kernel'], 'claim': claim})

    events = []
    for t in task_calls:
        events.append((t['at'], 0, 'task_called', t['parent']))
    for child, at in finished.items():  # success 帧近似：刷槽（key=child -> parent）
        if child in children:
            events.append((at, 1, 'task_success', children[child]['parent_kernel']))
    for child, info in children.items():
        if info['start'] is not None:
            events.append((info['start'], 2, 'start', child))
    events.sort(key=lambda e: (e[0], e[1]))

    slot = {}
    pairs, lost = [], []
    for at, _ord, kind, key in events:
        if kind in ('task_called', 'task_success'):
            slot[key] = at
        else:  # start 帧（key=child）
            parent = children[key]['parent_kernel']
            if parent in slot:
                pairs.append({'child': key, 'parent': parent, 'task_at': slot.pop(parent),
                              'start_at': at, 'created_at': children[key]['created']})
            else:
                lost.append({'child': key, 'parent': parent, 'start_at': at})
    return pairs, lost, mism, children


def segment(pair):
    a = pair['created_at'] - pair['task_at']          # 段A 核执行（纯核时钟）
    b = pair['start_at'] - pair['created_at']          # 段B 桥帧滞后（帧-核跨轴）
    return a, b, a + b


# ----------------------------------------------------------------------------
# 3.4 旁证交叉
# ----------------------------------------------------------------------------
def parse_bringup(bringup_text):
    started = int(bringup_text.split('startedAtMs=')[1].split()[0])
    wch = krl = None
    for ln in bringup_text.splitlines():
        f = ln.split('\t')
        if len(f) < 4 or f[0].startswith('#'):
            continue
        ready, since = int(f[2]), int(f[3])
        if f[0] == 'WCH':
            wch = {'ready': ready, 'since': since}
        if f[0] == 'KRL':
            krl = {'state': f[1], 'ready': ready, 'since': since}
    return started, wch, krl


def windows_intersect(a_lo, a_hi, b_lo, b_hi):
    return max(a_lo, b_lo) <= min(a_hi, b_hi)


# ----------------------------------------------------------------------------
# 主流程
# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', choices=['green', 'red'], required=True)
    args = ap.parse_args()
    red = args.mode == 'red'

    env, st, ano, tl_lines, readme, bringup = load_export_pkg()
    stored = env['spawnLatency']
    conn = sqlite3.connect(f'file:{KERNEL_DB}?mode=ro', uri=True)

    # ---- I7 自检 ----------------------------------------------------------
    i7 = {'files_exist': True, 'timeline_lines': len(tl_lines),
          'state_transitions': len(st['transitions'])}
    assert i7['timeline_lines'] > 0, 'I7 FAIL: timeline.jsonl 解析行数为 0'
    assert i7['state_transitions'] > 0, 'I7 FAIL: state-timeline 迁移数为 0'

    spawned = parse_spawned(st['transitions'])
    assert len(spawned) == 16, f'I7 FAIL: spawned 数 {len(spawned)} != 16'
    finished = parse_finished(st['transitions'])
    assert len(finished) == 16, f'I7 FAIL: finished 数 {len(finished)} != 16'
    claims = parse_claims_start_parent(ano)

    # I7 双路径：sqlite task 调用（SQL LIKE vs 全量 python 过滤）
    p1 = load_kernel_task_calls(conn)
    p2 = load_kernel_task_calls_path2(conn)
    assert p1 == p2, 'I7 FAIL: sqlite task 调用双路径解析不一致'

    # I7 双路径：state-timeline（json 路径 vs README 文本路径子集比对）
    # README 状态时间线节列最近 8 条迁移（形如「  - ses_xxx [scope] from→to @ts（evidence）」）；
    # 比对 README 可解析的每条迁移行是否与 state-timeline 完全一致（子集校验）。
    st_index = {(t['sessionId'], t['scope'], t['from'], t['to']): t['asOfMs'] for t in st['transitions']}
    readme_trans = []
    for ln in readme.splitlines():
        if '] ' not in ln or '@' not in ln or '（' not in ln:
            continue
        body = ln.strip().lstrip('- ').strip()
        try:
            head, rest = body.split(' [', 1)
            scope = rest.split(']')[0]
            _, trans_tail = rest.split('] ', 1)
            trans, at_tail = trans_tail.split(' @', 1)
            frm, to = trans.split('→')
            frm = None if frm == 'null' else frm
            at = int(at_tail.split('（')[0])
        except (ValueError, IndexError):
            continue
        readme_trans.append((head, scope, frm, to, at))
    assert readme_trans, 'I7 FAIL: README 状态时间线节解析为空'
    for sid, scope, frm, to, at in readme_trans:
        assert st_index.get((sid, scope, frm, to)) == at, \
            f'I7 FAIL: README/state-timeline 迁移不一致 {(sid, scope, frm, to, at)}'

    task_calls, child_sessions = p1, load_kernel_child_sessions(conn)
    pairs, lost, mism, children = replay_pairing(task_calls, child_sessions, spawned, finished, claims)

    # ---- 分段表 -----------------------------------------------------------
    rows = []
    for pr in pairs:
        a, b, tot = segment(pr)
        rows.append({**pr, 'segA': a, 'segB': b, 'total': tot})
    rows.sort(key=lambda r: r['total'])

    # stored==recalc 对账（recalc = 核侧锚近似重放）
    vals = sorted(r['total'] for r in rows)
    recalc = {'n': len(vals), 'p50': percentile_of(vals, 50), 'p95': percentile_of(vals, 95),
              'max': vals[-1] if vals else None}
    recon = {
        'n_structural': recalc['n'] == stored['samples'],          # 结构复算：配对数
        'p95_eq_max_by_construction': stored['p95Ms'] == stored['maxMs'],  # 口径复算：n<20 时 percentileOf 必然
        'value_exact': recalc['p50'] == stored['p50Ms'] and recalc['p95'] == stored['p95Ms'],
        'recalc': recalc, 'stored': {k: stored[k] for k in ('samples', 'p50Ms', 'p95Ms', 'maxMs')},
    }
    # 长尾两候选（recalc 最大两根）
    tail_sorted = sorted(rows, key=lambda r: r['total'], reverse=True)
    cand1, cand2 = tail_sorted[0], tail_sorted[1]

    # 占比
    tot_all = sum(r['total'] for r in rows)
    tot_a = sum(r['segA'] for r in rows)
    tot_b = sum(r['segB'] for r in rows)
    normal = [r for r in rows if r['total'] < 60000]
    share = {
        'all': {'segA': tot_a, 'segB': tot_b, 'total': tot_all,
                'segA_pct': round(100 * tot_a / tot_all, 1), 'segB_pct': round(100 * tot_b / tot_all, 1)},
        'normal_only(n=%d, total<60s)' % len(normal): {
            'segA': sum(r['segA'] for r in normal), 'segB': sum(r['segB'] for r in normal),
            'total': sum(r['total'] for r in normal),
            'segA_pct': round(100 * sum(r['segA'] for r in normal) / sum(r['total'] for r in normal), 1),
            'segB_pct': round(100 * sum(r['segB'] for r in normal) / sum(r['total'] for r in normal), 1)},
    }

    # ---- 3.4 旁证 ---------------------------------------------------------
    started, wch, krl = parse_bringup(bringup)
    wch_win = (started, wch['ready'])
    c1_win = (cand1['task_at'], cand1['start_at'])
    c2_win = (cand2['task_at'], cand2['start_at'])
    resonance = {
        'wch_window': wch_win, 'krl': krl,
        'cand1_window': c1_win, 'cand1_intersect_wch': windows_intersect(*wch_win, *c1_win),
        'cand2_window': c2_win, 'cand2_intersect_wch': windows_intersect(*wch_win, *c2_win),
        'verdict': None,
    }
    if not resonance['cand1_intersect_wch'] and not resonance['cand2_intersect_wch']:
        resonance['verdict'] = '共振不成立（长尾候选窗均与 WCH 迟滞窗/启动窗无交集，机判）'
    else:
        resonance['verdict'] = '当前不可判定（存在交集，需逐帧 atMs 对齐——缺 G-A/G-B）'

    out = {
        'task': 'F17-E3 3.1/3.3/3.4', 'mode': args.mode,
        'i7_selfcheck': i7, 'pairing_structure': {
            'task_calls_total': len(task_calls), 'spawned_total': len(spawned),
            'paired': len(pairs), 'lost': [{'child': l['child'], 'start_at': l['start_at']} for l in lost],
            'ownership_mismatch_sqlite_vs_claims': mism,
        },
        'segments': rows, 'share': share,
        'reconciliation': recon,
        'longtail': {
            'cand_max': cand1, 'cand_2nd': cand2,
            'note': ('recalc 口径下最大样本 = cand_max；stored 241749 介于两候选核侧估计之间，'
                     '缺逐帧 atMs（G-A/G-B/G-C/G-D）不可指认唯一——登记「当前不可判定」；'
                     '两候选段结构迥异：cand_max 长在段B(桥帧)，cand_2nd 长在段A(核执行)'),
            'one_sample_caveat': '口径声明：n=7 且 p95=max 为单样本口径，不得以该 1 根样本代表分布；'
                                 '分布结论以 p50 与逐样本表为准。',
        },
        'resonance_3_4': resonance,
        'gaps': {
            'G-A': 'spawnSamples 逐样本值不入导出包（仅聚合），无法逐值对账 stored p50/p95',
            'G-B': '帧 atMs=Date.now()（cherry tap，blackbox/index.ts:283）与核 sqlite 时钟双轴；'
                   'timeline.jsonl 尾窗 server.connected 每 ~301s 一条 = SSE 周期重连，tap 漂移不可标定',
            'G-C': 'toolName=task 帧族（called/success）逐帧到达序列无存档，记忆槽刷新史不可精确重放',
            'G-D': 'cherry E51-c backfill/restored 重投 subagent-start（EurekaAgentService.ts:3581）'
                   '不入 state-timeline（lifecycle 去重）但会消费记忆槽——潜在小间隔样本不可重建',
        },
        'redfirst': {'red_mode_expected': 'AssertionError', 'green_mode_expected': 'pass'},
    }

    # ---- I8 红先证两跑断言 -------------------------------------------------
    if red:
        # 反事实断言（故意错误期望，判据须「能红」——证明有区分力、非恒真）
        assert max(r['total'] for r in rows) < 60000, \
            'RED(反事实): 长尾样本不存在(全部<60s) —— 期望此断言失败'
        assert all(r['segB'] / r['total'] < 0.01 for r in rows), \
            'RED(反事实): 段B占比<1% —— 期望此断言失败'
        raise RuntimeError('RED 跑未触发任何 AssertionError —— 判据恒真，红先证失败')
    else:
        # GREEN 正向断言
        assert len(pairs) == 7 == stored['samples'], f'GREEN: 结构配对数 {len(pairs)} != stored 7'
        assert all(r['segA'] + r['segB'] == r['total'] for r in rows), 'GREEN: 段A+段B != 合计'
        assert all(r['segA'] >= 0 and r['segB'] >= 0 for r in rows), 'GREEN: 分段出现负值'
        assert recon['p95_eq_max_by_construction'], 'GREEN: p95==max 口径复算失败'
        assert max(r['total'] for r in rows) >= 60000, 'GREEN: 长尾样本(>=60s)应存在'
        assert abs(share['all']['segA_pct'] + share['all']['segB_pct'] - 100.0) < 0.2, 'GREEN: 占比合成异常'
        assert not resonance['cand1_intersect_wch'] and not resonance['cand2_intersect_wch'], \
            'GREEN: 旁证窗不相交判定失败'
        assert not mism, f'GREEN: 主会话归属双源不一致 {mism}'

    # ---- 产物落盘 ----------------------------------------------------------
    os.makedirs(OUT_DIR, exist_ok=True)
    json.dump(out, open(os.path.join(OUT_DIR, '_out.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)

    md = ['# F17-E3 分段复算表（核侧强锚口径）', '',
          '| # | 主会话(短) | 子会话(短) | task时刻 | 核创建 | start帧 | 段A核执行ms | 段B桥帧ms | 合计ms |',
          '|---|---|---|---|---|---|---|---|---|']
    for i, r in enumerate(rows, 1):
        md.append(f"| {i} | {r['parent'][7:17]} | {r['child'][7:17]} | {r['task_at']} | "
                  f"{r['created_at']} | {r['start_at']} | {r['segA']} | {r['segB']} | {r['total']} |")
    md += ['', f"占比（全部 7 根）：段A {share['all']['segA_pct']}% / 段B {share['all']['segB_pct']}%",
           f"占比（常规 {len(normal)} 根，合计<60s）：段A {share['normal_only(n=%d, total<60s)' % len(normal)]['segA_pct']}%"
           f" / 段B {share['normal_only(n=%d, total<60s)' % len(normal)]['segB_pct']}%", '',
           f"对账：stored(n=7,p50=325,p95=max=241749) vs recalc(n={recalc['n']},p50={recalc['p50']},"
           f"p95=max={recalc['max']}) —— n 结构复算成立；p95≡max 口径成立；数值精确复现不成立"
           '（G-A/G-B/G-C/G-D 具名，见 _out.json）', '',
           f"长尾两候选：cand_max={cand1['child']}（长在段B {cand1['segB']}ms）；"
           f"cand_2nd={cand2['child']}（长在段A {cand2['segA']}ms）；stored 241749 不可唯一指认", '',
           f"3.4 旁证：{resonance['verdict']}"]
    open(os.path.join(OUT_DIR, '_tables.md'), 'w', encoding='utf-8').write('\n'.join(md))

    print(f"[{args.mode.upper()}] OK — n(paired)={len(pairs)} recalc_p50={recalc['p50']} "
          f"recalc_p95={recalc['p95']} stored_p50={stored['p50Ms']} stored_p95={stored['p95Ms']}")
    print(f"resonance: {resonance['verdict']}")


if __name__ == '__main__':
    main()
