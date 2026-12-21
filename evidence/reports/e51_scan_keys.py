# -*- coding: utf-8 -*-
"""E51-b 勘察：扫描 f13_sa_repro2.json 中 longTask 相关键与数值分布（只读）。"""
import io
import json
import re
import statistics
from pathlib import Path

SRC = Path(r'd:\eureka_agent\.trae\documents\f14-session-abstraction\evidence\SA0_recon\f13_sa_repro2.json')
OUT = Path(r'd:\eureka_agent\.trae\documents\f14-session-abstraction\evidence\SB7+\e51\e51b_longtask_keyscan.json')

raw = SRC.read_text(encoding='utf-8')
keys = sorted(set(re.findall(r'"(\w*[Ll]ong\w*)"\s*:', raw)))
print('long-ish keys:', keys)

d = json.loads(raw)
print('top type:', type(d).__name__, 'len:', len(d))

# 尝试抽取所有 longTask 数值型字段样本
samples = []

def walk(node, path=''):
    if isinstance(node, dict):
        for k, v in node.items():
            p = f'{path}.{k}' if path else k
            if re.search(r'long', k, re.I) and isinstance(v, (int, float, bool)) and not isinstance(v, bool):
                samples.append((p, v))
            walk(v, p)
    elif isinstance(node, list):
        for i, v in enumerate(node[:400]):
            walk(v, f'{path}[{i}]')

walk(d)
print('numeric long* samples:', len(samples))
by_key = {}
for p, v in samples:
    by_key.setdefault(p.split('.')[-1], []).append(v)
summary = {}
for k, vs in by_key.items():
    summary[k] = {
        'n': len(vs),
        'first': vs[0] if vs else None,
        'last': vs[-1] if vs else None,
        'max': max(vs) if vs else None,
        'min': min(vs) if vs else None,
    }
    print(k, summary[k])

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps({'keys': keys, 'summary': summary},
                          ensure_ascii=False, indent=2), encoding='utf-8')
print('written:', OUT)
