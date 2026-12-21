# -*- coding: utf-8 -*-
"""scan_applog.py——F7 G-7a 第 4 子项：cherry app.log 全时段 ≥1000ms durationMs 尖刺扫描断言。

口径（F7 立项档 H1 红锚）：
- 证据源 = `%APPDATA%/cherrystudioDev/logs/app.YYYY-MM-DD.log`（cherry 主进程结构化日志）。
- 尖刺 = 任一 `{"message":"API request completed", "durationMs": N}` 行 N ≥ 1000（F7 红锚为 5463/17307）。
- 断言：F7 修复后时段该文件不得出现尖刺。
- **诚实登记**：本扫描为「日志客观扫描」，其有效性取决于被扫时段内 IDE 面板是否真实开启
  （F7 红锚的触发条件是面板开启 → watcher 监视整工程根）。无面板开启的时段即便无尖刺，
  也不构成对 F7 场景的验证——权威扫描窗口 = G-7b 联合活测（人类开面板）。

用法：python scan_applog.py [日志目录]
"""
import json
import os
import re
import sys

LOGS_DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    os.environ.get('APPDATA', ''), 'cherrystudioDev', 'logs')
THRESHOLD_MS = 1000


def scan_file(path):
    spikes, total, dur_lines = [], 0, 0
    with open(path, encoding='utf-8', errors='replace') as f:
        for i, line in enumerate(f, 1):
            if 'durationMs' not in line:
                continue
            dur_lines += 1
            total += 1
            m = re.search(r'"durationMs"\s*:\s*(\d+)', line)
            if m and int(m.group(1)) >= THRESHOLD_MS:
                ts = re.search(r'"timestamp"\s*:\s*"([^"]+)"', line)
                spikes.append({'line': i, 'durationMs': int(m.group(1)),
                               'timestamp': ts.group(1) if ts else None,
                               'file': os.path.basename(path)})
    return total, spikes


def main():
    files = sorted(f for f in os.listdir(LOGS_DIR)
                   if re.match(r'^app\.\d{4}-\d{2}-\d{2}\.log$', f))
    report = {'logs_dir': LOGS_DIR, 'threshold_ms': THRESHOLD_MS, 'files': []}
    for name in files:
        path = os.path.join(LOGS_DIR, name)
        total, spikes = scan_file(path)
        entry = {'file': name, 'durationMs_lines': total,
                 'spike_count': len(spikes), 'spikes': spikes}
        report['files'].append(entry)
        flag = 'SPIKE' if spikes else 'clean'
        print(f'{name}: durationMs 行 {total}, ≥{THRESHOLD_MS}ms 尖刺 {len(spikes)} -> {flag}')
        for s in spikes:
            print(f'    L{s["line"]} {s["timestamp"]} durationMs={s["durationMs"]}')

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'applog_scan.json')
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f'\n[scan] written: {out}')
    total_spikes = sum(e['spike_count'] for e in report['files'])
    print(f'[scan] TOTAL spikes across {len(files)} app.log files: {total_spikes}')


if __name__ == '__main__':
    main()
