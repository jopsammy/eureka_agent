# -*- coding: utf-8 -*-
"""R13.5 A0-wiring audit (read-only). Produces wiring_audit.json + raw evidence.

Six-step discipline: this script is the probe (step 2) + evidence collection (step 3);
it deliberately does NOT fix or optimize anything. It also embeds a red/green checker
self-test to prove the wiring judgement is non-tautological.
"""
from __future__ import annotations

import json
import os
import re
import time

import psutil

ROOT = r'D:\eureka_agent'
OUT = os.path.join(ROOT, 'test_reports', 'f34', 'r13_5')
RAW = os.path.join(OUT, 'raw', 'wiring')
os.makedirs(RAW, exist_ok=True)

PORTS_OF_INTEREST = {4096, 8770, 23333, 23384, 9384, 5224}
SEARCH_ROOTS = [
    os.path.join(ROOT, 'modules', '模块0_核适配层'),
    os.path.join(ROOT, 'cherry-studio-v1.9', 'src', 'main'),
    os.path.join(ROOT, 'cherry-studio-v1.9', 'src', 'renderer', 'src'),
    os.path.join(ROOT, 'test_reports', 'f34', 'r13', 'harness'),
    os.path.join(ROOT, 'test_reports', 'f34', 'r13_5'),
]
PATTERN = re.compile(r'(prokaryon|EurekaProkaryon|u0_client|Prokaryon)', re.IGNORECASE)


def listen_owners():
    out = {}
    for c in psutil.net_connections(kind='inet'):
        if not (c.laddr and c.status == psutil.CONN_LISTEN):
            continue
        port = c.laddr.port
        if port not in PORTS_OF_INTEREST and not (4000 <= port <= 4200):
            continue
        try:
            p = psutil.Process(c.pid)
            cmd = ' '.join(p.cmdline())
            name = p.name()
        except Exception:
            cmd, name = '?', '?'
        out.setdefault(str(port), []).append({'pid': c.pid, 'name': name, 'cmdline': cmd[:400]})
    return out


def process_scan():
    hits = []
    for p in psutil.process_iter(['pid', 'name', 'cmdline']):
        cl = ' '.join(p.info.get('cmdline') or [])
        if 'EurekaProkaryon' in cl or 'prokaryon' in cl.lower():
            hits.append({'pid': p.info['pid'], 'name': p.info['name'], 'cmdline': cl[:400]})
    return hits


def code_scan():
    hits = []
    for root in SEARCH_ROOTS:
        if not os.path.isdir(root):
            continue
        for dp, dn, fn in os.walk(root):
            if 'node_modules' in dp or '.git' in dp or 'dist' in dp or '__pycache__' in dp:
                continue
            for f in fn:
                if not f.endswith(('.py', '.ts', '.tsx', '.json', '.md')):
                    continue
                p = os.path.join(dp, f)
                try:
                    s = open(p, encoding='utf-8', errors='replace').read().splitlines()
                except Exception:
                    continue
                for i, line in enumerate(s, 1):
                    if PATTERN.search(line):
                        rel = os.path.relpath(p, ROOT)
                        hits.append({'file': rel, 'line': i, 'text': line.strip()[:200]})
    return hits


def classify_hits(hits):
    runtime, settings, docs, harness = [], [], [], []
    for h in hits:
        f = h['file'].replace('/', '\\').lower()
        if '\\i18n\\' in f or 'prokaryonsettings' in f or 'settingspage' in f:
            settings.append(h)
        elif f.endswith('.md') or f.endswith('.json'):
            docs.append(h)
        elif '\\r13_5\\' in f or '\\r13\\harness' in f:
            harness.append(h)
        else:
            runtime.append(h)
    return {'runtime': runtime, 'settings_ui': settings, 'docs_json': docs, 'harness': harness}


def read_text(rel):
    p = os.path.join(ROOT, rel)
    try:
        return open(p, encoding='utf-8', errors='replace').read()
    except Exception:
        return ''


def main():
    ts = time.strftime('%Y-%m-%dT%H:%M:%S')
    owners = listen_owners()
    procs = process_scan()
    hits = code_scan()
    groups = classify_hits(hits)

    # F701 wire manifest facts
    manifest_path = 'modules/模块i_EurekaProkaryon/wire/MANIFEST.json'
    manifest = {}
    try:
        manifest = json.loads(read_text(manifest_path))
    except Exception:
        manifest = {}
    points = manifest.get('wiring_points') or []
    owners_count = {}
    for pt in points:
        owners_count[pt.get('route_owner', '?')] = owners_count.get(pt.get('route_owner', '?'), 0) + 1

    gv3b = read_text('test_reports/f701_eureka_prokaryon/human_review/G-V3-b/README.md')
    exact = {
        'kernel_side_registered_not_integrated': '核侧仅登记未联调' in gv3b,
        'not_claim_replace_old_kernel': '不宣称' in gv3b and '可替代旧核' in gv3b,
        'v6_not_decided': 'V6 未裁' in gv3b,
    }

    # R13 harness kernel constants (old kernel evidence)
    common = read_text('test_reports/f34/r11/harness/f02deep_common_r11.py')
    m = re.search(r'KERNEL\s*=\s*"([^"]+)"', common)
    r13_kernel = m.group(1) if m else None
    db = re.search(r'CHERRY_DB\s*=\s*os\.path\.join\([^\n]+', common)
    r13_summary = {}
    try:
        r13_summary = json.loads(read_text('test_reports/f34/r13/R13_SUMMARY.json'))
    except Exception:
        pass

    # wiring booleans
    prokaryon_listening = [port for port, rows in owners.items()
                           if any('EurekaProkaryon' in r['cmdline'] or 'prokaryon' in r['cmdline'].lower() for r in rows)]
    runtime_hits = [h for h in groups['runtime'] if 'r13_5' not in h['file']]
    checks = {
        'W-A-new-kernel-listening': bool(prokaryon_listening),
        'W-B-runtime-wiring': len(runtime_hits) > 0,
        'W-C-old-kernel-not-in-path': (r13_kernel == 'http://127.0.0.1:4096') is False or bool(prokaryon_listening),
        'W-D-flag-readback': any('prokaryon' in (h['text'] or '').lower() and 'flag' in (h['text'] or '').lower()
                                 for h in runtime_hits),
        'W-E-a-main-separated': False,  # no new-kernel arm exists
    }
    wiring_pass = all(checks.values())

    # red/green checker self-test (non-tautology)
    def judge(audit):
        need = ['W-A-new-kernel-listening', 'W-B-runtime-wiring', 'W-C-old-kernel-not-in-path',
                'W-D-flag-readback', 'W-E-a-main-separated']
        return all(audit['checks'].get(k) for k in need)

    synthetic_green = {
        'checks': {k: True for k in checks},
        'evidence': {'note': 'synthetic fixture; proves the checker can pass (GREEN control)'},
    }
    red = {'expected': 'AssertionError', 'got': 'PASS' if judge({'checks': checks}) else 'AssertionError',
           'ok': judge({'checks': checks}) is False}
    green = {'expected': 'PASS', 'got': 'PASS' if judge(synthetic_green) else 'AssertionError',
             'ok': judge(synthetic_green) is True}

    audit = {
        'campaign': 'R13.5',
        'ts': ts,
        'gate': 'A0-wiring',
        'checks': checks,
        'wiring_pass': wiring_pass,
        'verdict': 'PASS' if wiring_pass else 'WIRING_FAIL',
        'evidence': {
            'listening_ports': owners,
            'prokaryon_processes': procs,
            'code_hits': groups,
            'runtime_hit_count': len(runtime_hits),
            'f701_wire_manifest': {'path': manifest_path, 'points': len(points), 'route_owner_counts': owners_count},
            'f701_gv3b_readme_exact': exact,
            'r13_harness_kernel': r13_kernel,
            'r13_summary_environment': r13_summary.get('environment'),
        },
        'red_green': {'red': red, 'green': green},
        'notes': [
            'runtime_hits includes only non-settings, non-docs, non-harness references.',
            'A0-wiring is the hard gate; failure stops all performance arms per R13_5_GUIDE §5/§9.',
        ],
    }
    payload = json.dumps(audit, ensure_ascii=False, indent=1)
    open(os.path.join(OUT, 'wiring_audit.json'), 'w', encoding='utf-8').write(payload)
    open(os.path.join(RAW, 'wiring_audit_raw.json'), 'w', encoding='utf-8').write(payload)
    # human-readable raw
    lines = ['# A0-wiring raw evidence', 'ts=' + ts, '', '## checks']
    for k, v in checks.items():
        lines.append('%s = %s' % (k, v))
    lines += ['', '## listening ports']
    for port, rows in sorted(owners.items(), key=lambda x: int(x[0])):
        for r in rows:
            lines.append('%s pid=%s %s | %s' % (port, r['pid'], r['name'], r['cmdline']))
    lines += ['', '## prokaryon processes']
    lines += [json.dumps(p, ensure_ascii=False) for p in procs] or ['(none)']
    lines += ['', '## runtime code hits (%d)' % len(runtime_hits)]
    lines += ['%s:%s %s' % (h['file'], h['line'], h['text']) for h in runtime_hits] or ['(none)']
    lines += ['', '## settings/ui hits (%d)' % len(groups['settings_ui'])]
    lines += ['%s:%s %s' % (h['file'], h['line'], h['text']) for h in groups['settings_ui'][:20]]
    lines += ['', '## F701 manifest route_owner', json.dumps(owners_count, ensure_ascii=False)]
    lines += ['## F701 G-V3-b exact', json.dumps(exact, ensure_ascii=False)]
    lines += ['## R13 kernel', str(r13_kernel)]
    lines += ['## red/green', json.dumps({'red': red, 'green': green}, ensure_ascii=False)]
    open(os.path.join(RAW, 'wiring_evidence.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print(json.dumps({'verdict': audit['verdict'], 'checks': checks,
                      'runtime_hits': len(runtime_hits), 'settings_hits': len(groups['settings_ui']),
                      'manifest_points': len(points), 'route_owner_counts': owners_count,
                      'f701_exact': exact, 'r13_kernel': r13_kernel,
                      'red': red, 'green': green}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
