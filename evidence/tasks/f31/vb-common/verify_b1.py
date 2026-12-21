#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""f31 L1 收口复核脚本（B1 审计主体批）：复算 + 器械自检 + 红先证 mini 两跑。

用法：
  python verify_b1.py make-fixture   # 生成变异 fixture（含禁用词组合与域标题行；物理留痕）
  python verify_b1.py fixture        # RED：对 fixture 的扫描断言必须失败（期望 AssertionError）
  python verify_b1.py real           # GREEN：对真实 ledger 的全量断言必须通过
退出码：0=通过；1=断言失败（RED 模式下属预期）；其他=运行错误。
"""

import json
import os
import re
import sys

ROOT = r'D:/eureka_agent'
LED = os.path.join(ROOT, '.trae/specs/f31-architecture-audit/ledger')
VB = os.path.join(ROOT, 'test_reports/f31/vb-common')
FIX = os.path.join(VB, 'fixture_ledger')

BAN = ['\u672a' + '\u5f52\u56e0', '\u5f85' + '\u5b9a']
DOM = '\u57df'

EXPECTED = [
    'loc_audit_base.md', 'baseline_snapshot_T0.md', 'debt_intake.md',
    'loc_A01_kernel.md', 'loc_A02_presentation.md', 'loc_A03_modules.md',
    'loc_A04_public.md', 'loc_A05_spec_rule.md', 'loc_A06_root.md',
    'debt_B01_redundant.md', 'debt_B02_stale.md',
]


def scan_dir(d):
    hits = 0
    dom = 0
    files = []
    for name in sorted(os.listdir(d)):
        if not name.endswith('.md'):
            continue
        files.append(name)
        t = open(os.path.join(d, name), encoding='utf-8', errors='replace').read()
        for b in BAN:
            hits += t.count(b)
        if name.startswith('loc_'):
            dom += len(re.findall(r'(?m)^## ' + DOM, t))
    return files, hits, dom


def out_write(name, text):
    os.makedirs(VB, exist_ok=True)
    p = os.path.join(VB, name)
    open(p, 'w', encoding='utf-8').write(text)
    print('wrote: %s' % p)


def check_invariants(d):
    files, hits, dom = scan_dir(d)
    viol = []
    if hits != 0:
        viol.append('banned_hits=%d' % hits)
    if dom != 6:
        viol.append('domain_headings=%d' % dom)
    missing = [f for f in EXPECTED if f not in files]
    if missing:
        viol.append('missing=%d:%s' % (len(missing), missing[:5]))
    return files, hits, dom, viol


def mode_make():
    os.makedirs(FIX, exist_ok=True)
    for f in os.listdir(FIX):
        fp = os.path.join(FIX, f)
        if os.path.isfile(fp):
            os.remove(fp)
    p = os.path.join(FIX, 'loc_fixture_bad.md')
    bad = ('RED fixture line1: ' + BAN[0] + '\n'
           'RED fixture line2: ' + BAN[1] + '\n'
           '## ' + DOM + '7 fake-heading\n')
    open(p, 'w', encoding='utf-8').write(bad)
    print('fixture created: %s' % p)
    return 0


def mode_fixture():
    lines = []
    files, hits, dom, viol = check_invariants(FIX)
    lines.append('FIXTURE_DIR=%s' % FIX)
    lines.append('fixture files=%d banned_hits=%d domain_headings=%d'
                 % (len(files), hits, dom))
    lines.append('violations on fixture=%d -> %s' % (len(viol), viol))
    txt = '\n'.join(lines) + '\n'
    print(txt)
    out_write('red.txt', txt)
    assert not viol, ('RED (fail as expected): %d violations: %s'
                      % (len(viol), viol))
    print('UNEXPECTED PASS: fixture produced no violations (instrument cannot red)')
    return 2


def cntf(p):
    return len([e for e in os.scandir(p) if e.is_file()])


def cntd(p):
    return len([e for e in os.scandir(p) if e.is_dir()])


def mode_real():
    lines = []
    files, hits, dom, viol = check_invariants(LED)
    lines.append('LEDGER_DIR=%s' % LED)
    lines.append('ledger_files=%d' % len(files))
    lines.append('banned_hits=%d (expect 0)' % hits)
    lines.append('domain_headings(loc_*.md)=%d (expect 6)' % dom)
    missing = [f for f in EXPECTED if f not in files]
    lines.append('missing=%s' % missing)
    ev_missing = []
    for wp in ['a01', 'a02', 'a03', 'a04', 'a05', 'a06']:
        d = os.path.join(ROOT, 'test_reports/f31/vb-a', wp)
        rs = [f for f in os.listdir(d) if 'red' in f.lower()] if os.path.isdir(d) else []
        gs = [f for f in os.listdir(d) if 'green' in f.lower()] if os.path.isdir(d) else []
        if not rs or not gs:
            ev_missing.append('vb-a/%s(red=%d,green=%d)' % (wp, len(rs), len(gs)))
    for wp in ['b01', 'b02']:
        d = os.path.join(ROOT, 'test_reports/f31', wp)
        rs = [f for f in os.listdir(d) if 'red' in f.lower()] if os.path.isdir(d) else []
        gs = [f for f in os.listdir(d) if 'green' in f.lower()] if os.path.isdir(d) else []
        if not rs or not gs:
            ev_missing.append('%s(red=%d,green=%d)' % (wp, len(rs), len(gs)))
    lines.append('evidence_red_green_missing=%s' % ev_missing)
    module_named = len([e for e in os.scandir(os.path.join(ROOT, 'modules'))
                        if e.is_dir() and e.name.startswith('\u6a21\u5757')])
    counts = {
        'modules_dirs': cntd(os.path.join(ROOT, 'modules')),
        'modules_named': module_named,
        'trae_rules_files': cntf(os.path.join(ROOT, '.trae/rules')),
        'opencode_rules_files': cntf(os.path.join(ROOT, '.opencode/rules')),
        'root_files': cntf(ROOT),
        'root_dirs': cntd(ROOT),
        'opencode_top': cntf(os.path.join(ROOT, 'opencode')) + cntd(os.path.join(ROOT, 'opencode')),
        'opencode_packages_dirs': cntd(os.path.join(ROOT, 'opencode/packages')),
        'cherry_v19_top': cntf(os.path.join(ROOT, 'cherry-studio-v1.9')) + cntd(os.path.join(ROOT, 'cherry-studio-v1.9')),
    }
    lines.append('counts=%s' % json.dumps(counts, ensure_ascii=False))
    txt = '\n'.join(lines) + '\n'
    print(txt)
    out_write('green.txt', txt)
    problems = list(viol)
    if ev_missing:
        problems.append('evidence_red_green_missing=%s' % ev_missing)
    if module_named != 12:
        problems.append('modules_named=%d' % module_named)
    if counts['trae_rules_files'] != 9 or counts['opencode_rules_files'] != 9:
        problems.append('rules counts=%d/%d' % (counts['trae_rules_files'], counts['opencode_rules_files']))
    assert not problems, 'GREEN FAIL: %s' % problems
    print('VERIFY B1 GREEN PASS')
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'real'
    if mode == 'make-fixture':
        return mode_make()
    if mode == 'fixture':
        return mode_fixture()
    return mode_real()


if __name__ == '__main__':
    sys.exit(main())
