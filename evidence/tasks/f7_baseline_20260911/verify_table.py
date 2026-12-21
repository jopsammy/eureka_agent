# -*- coding: utf-8 -*-
"""F7 B-1 基线对照总表复算脚本（G-1a 汇总对账）。

功能：
  1. 解析 data/ 下全部有效 JSONL，从原始记录重算每个 (config, tree) 运行格的关键指标
     （挂载 / 初扫 loop / 稳态 / 帧延迟 / 风暴 / 终态标记）。
  2. --emit  ：把重算结果以 JSON 打印到 stdout（供汇总者抄数）。
  3. 默认检查模式：若 baseline_table.json 存在，逐格比对表内数值与 JSONL 重算值，
     全部一致则 PASS，任一不符 FAIL 并以非零码退出。

分位数口径：线性插值（numpy percentile 默认 method='linear'，type-7）。
数据来源唯一：data/*.jsonl（POLLUTED 件显式跳过，仅登记）。
"""
import json
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')
TABLE_JSON = os.path.join(HERE, 'baseline_table.json')

SKIP_FILES = {'C1_real_POLLUTED_invalid.jsonl'}  # 作废件：与 C0_real_retry 并发污染


def percentile(sorted_vals, p):
    """type-7 线性插值分位数。sorted_vals 必须已升序。"""
    n = len(sorted_vals)
    if n == 0:
        return None
    if n == 1:
        return sorted_vals[0]
    rank = (p / 100.0) * (n - 1)
    lo = int(math.floor(rank))
    hi = int(math.ceil(rank))
    if lo == hi:
        return sorted_vals[lo]
    frac = rank - lo
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * frac


def r2(x):
    return None if x is None else round(x, 2)


def parse_file(fname):
    """解析单个 JSONL，返回该运行格的重算指标 dict。"""
    recs = []
    with open(os.path.join(DATA, fname), 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                recs.append(json.loads(line))
    out = {'source_file': fname, 'records': len(recs)}
    env = next((r for r in recs if r.get('type') == 'env'), None)
    if env:
        out['env_ts'] = env['ts']
        out['freememMB'] = env.get('freememMB')
    m = next((r for r in recs if r.get('type') == 'mount'), None)
    if m:
        out['mount_ms'] = m['mountMs']
        out['mount_watchedKeys'] = m.get('watchedKeys')
        out['mount_rssDeltaMB'] = m.get('rssDeltaMB')
        out['mount_semantics'] = m.get('semantics')
    prog = [r for r in recs if r.get('type') == 'mount_progress']
    if prog:
        last = prog[-1]
        out['mountprog_last_elapsedMs'] = last['elapsedMs']
        out['mountprog_last_watchedKeys'] = last['watchedKeys']
        out['mountprog_last_rssMB'] = last['rssMB']
        out['mountprog_loop_maxMs'] = max(r['maxMs'] for r in prog)
    sl = next((r for r in recs if r.get('type') == 'scan_loop'), None)
    if sl:
        out['scan_loop_p99ms'] = sl['p99ms']
        out['scan_loop_maxMs'] = sl['maxMs']
    ss = next((r for r in recs if r.get('type') == 'steady_summary'), None)
    samples = [r for r in recs if r.get('type') == 'steady_sample']
    if ss:
        out['steady_windowSec'] = ss['windowSec']
        out['steady_totalEvents'] = ss['totalEvents']
        out['steady_rssStartMB'] = ss['rssStartMB']
        out['steady_rssEndMB'] = ss['rssEndMB']
    if samples:
        cpus = [s['cpuPercent'] for s in samples]
        out['steady_cpu_mean_pct'] = round(sum(cpus) / len(cpus), 3)
        out['steady_cpu_max_pct'] = max(cpus)
    frames = [r for r in recs if r.get('type') == 'frame']
    if frames:
        lat = sorted(fr['latencyMs'] for fr in frames)
        out['frame_n'] = len(lat)
        out['frame_p50ms'] = r2(percentile(lat, 50))
        out['frame_p95ms'] = r2(percentile(lat, 95))
        out['frame_p99ms'] = r2(percentile(lat, 99))
        out['frame_maxms'] = r2(lat[-1])
    fs_ = next((r for r in recs if r.get('type') == 'frame_summary'), None)
    if fs_:
        out['frame_writes'] = fs_['writes']
        out['frame_writesMs'] = fs_['writesMs']
        out['frame_matched'] = fs_['matched']
        out['frame_unmatched'] = fs_['unmatched']
    storm = next((r for r in recs if r.get('type') == 'storm_summary'), None)
    if storm:
        out['storm_writeCount'] = storm['writeCount']
        out['storm_uniqFiles'] = storm['uniqFiles']
        out['storm_injectMs'] = storm['injectMs']
        out['storm_digestMs'] = storm['digestMs']
        out['storm_eventsJs'] = storm['eventsJs']
        out['storm_noiseEventsJs'] = storm['noiseEventsJs']
        out['storm_digestIncomplete'] = storm['digestIncomplete']
        out['storm_loop_p99ms'] = storm['loopDuring']['p99ms']
        out['storm_loop_maxMs'] = storm['loopDuring']['maxMs']
    if any(r.get('type') == 'run_end' for r in recs):
        out['terminal'] = 'run_end'
        out['run_totalEvents'] = next(r for r in recs if r.get('type') == 'run_end')['totalEvents']
    elif any(r.get('type') == 'run_abort' for r in recs):
        out['terminal'] = 'run_abort'
        out['abort_error'] = next(r for r in recs if r.get('type') == 'run_abort')['error'].split('\n')[0]
    else:
        out['terminal'] = 'killed_no_marker'  # 进程被外部 kill，无终态记录
    return out


def parse_stat100():
    recs = []
    with open(os.path.join(DATA, 'stat100.jsonl'), 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                recs.append(json.loads(line))
    rounds = [r for r in recs if r.get('round', -1) >= 0]
    return {
        'source_file': 'stat100.jsonl',
        'rounds': [
            {'round': r['round'], 'seqStatMs': r['seqStatMs'], 'parStatMs': r['parStatMs'],
             'seqLstatMs': r['seqLstatMs'], 'perPathSeqMs': r['perPathSeqMs']}
            for r in rounds
        ],
        'seqStatMs_values': [r['seqStatMs'] for r in rounds],
        'parStatMs_values': [r['parStatMs'] for r in rounds],
    }


def collect_all():
    runs = {}
    for fname in sorted(os.listdir(DATA)):
        if not fname.endswith('.jsonl') or fname in SKIP_FILES or fname == 'stat100.jsonl':
            continue
        runs[fname[:-len('.jsonl')]] = parse_file(fname)
    return runs, parse_stat100()


# baseline_table.json 中数值字段 -> 重算字段 的映射（逐格校验）
FIELD_MAP = {
    'mount_ms': 'mount_ms',
    'mount_watchedKeys': 'mount_watchedKeys',
    'mount_rssDeltaMB': 'mount_rssDeltaMB',
    'scan_loop_p99ms': 'scan_loop_p99ms',
    'steady_totalEvents': 'steady_totalEvents',
    'steady_cpu_mean_pct': 'steady_cpu_mean_pct',
    'steady_rssEndMB': 'steady_rssEndMB',
    'frame_p50ms': 'frame_p50ms',
    'frame_p99ms': 'frame_p99ms',
    'frame_matched': 'frame_matched',
    'storm_injectMs': 'storm_injectMs',
    'storm_digestMs': 'storm_digestMs',
    'storm_eventsJs': 'storm_eventsJs',
    'storm_noiseEventsJs': 'storm_noiseEventsJs',
    'storm_loop_p99ms': 'storm_loop_p99ms',
    'terminal': 'terminal',
}


def check(runs, stat100):
    with open(TABLE_JSON, 'r', encoding='utf-8') as f:
        table = json.load(f)
    fails = []
    checks = 0
    for cell_key, cell in table['cells'].items():
        run_key = cell.get('run_key', cell_key)
        if run_key not in runs:
            if cell.get('status') in ('缺测', '作废'):
                continue
            fails.append(f'{cell_key}: 表内有格但 data/ 无对应 JSONL (run_key={run_key})')
            continue
        computed = runs[run_key]
        for tfield, cfield in FIELD_MAP.items():
            if tfield in cell.get('values', {}):
                checks += 1
                expect = cell['values'][tfield]
                actual = computed.get(cfield)
                if expect != actual:
                    fails.append(f'{cell_key}.{tfield}: 表={expect!r} != JSONL重算={actual!r}')
        # 来源文件一致性
        checks += 1
        if cell.get('source_file') != computed['source_file']:
            fails.append(f'{cell_key}.source_file: 表={cell.get("source_file")} != {computed["source_file"]}')
    # stat100 校验
    for i, rv in enumerate(table.get('stat100', {}).get('seqStatMs_values', [])):
        checks += 1
        if rv != stat100['seqStatMs_values'][i]:
            fails.append(f'stat100 round{i}: 表={rv} != 重算={stat100["seqStatMs_values"][i]}')
    print(f'[VERIFY] 比对 {checks} 项，失败 {len(fails)} 项')
    for x in fails:
        print('[FAIL]', x)
    return len(fails) == 0


def main():
    runs, stat100 = collect_all()
    if '--emit' in sys.argv:
        print(json.dumps({'runs': runs, 'stat100': stat100}, ensure_ascii=False, indent=2))
        return 0
    if os.path.exists(TABLE_JSON):
        ok = check(runs, stat100)
        print('[VERIFY]', 'PASS' if ok else 'FAIL')
        return 0 if ok else 1
    print('[VERIFY] baseline_table.json 不存在，仅打印重算摘要（用 --emit 取 JSON）')
    for k, v in runs.items():
        print(f"  {k}: terminal={v.get('terminal')} mount_ms={v.get('mount_ms')} "
              f"frame_p99={v.get('frame_p99ms')} storm_eventsJs={v.get('storm_eventsJs')}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
