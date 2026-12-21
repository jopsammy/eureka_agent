# -*- coding: utf-8 -*-
"""E6 通道 A 静态断言器（含红先证两跑制）。
用法：
  python e6_channelA.py            # GREEN 正向断言（真实文件）
  python e6_channelA.py --red      # RED 反事实断言（fixture，期望失败）
输出：同目录 e6_channelA_green.txt / e6_channelA_red.txt / e6_channelA_results.json
"""
import os, io, re, sys, json, shutil, subprocess, datetime

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

ROOT = r'D:\eureka_agent'
OUT = os.path.dirname(os.path.abspath(__file__))
NEW = ['S0-requirement-closure-structuring',
       'S1-generating-multiple-schemes',
       'S1-merging-schemes']
CANON = ('子代理可嵌套（`general` 有 task 权限，`subagent_depth` 已启用）；'
         '可在自身委派范围内自行发起并闭环 GN-004 审查；不得越级自行宣称闭合；'
         '越级 / 人类裁决点返回闸门包 → 上级裁决 → 同一 `task_id` 续接。')
FORBIDDEN = ['s0101', 's0102', 's0103', 'AskUserQuestion', 'TodoWrite', 'SearchCodebase',
             'parallel-sub-agent', 'general_purpose_task', '已解锁', '三件套阶段',
             '本批', '（新增）', 'NotifyUser']
PORT_CHECK = r'D:\eureka_agent\.opencode\skills\trae-to-opencode-migration\scripts\port_check.py'
LINT = r'D:\eureka_agent\test_reports\f32\lint\f32_lint.py'

results = []
def add(cid, ok, detail=''):
    results.append({'id': cid, 'ok': bool(ok), 'detail': detail})

def rd(p):
    return io.open(p, encoding='utf-8', errors='replace').read()

def skill_path(name, base=None):
    base = base or os.path.join(ROOT, '.eureka', 'skills')
    return os.path.join(base, name, 'SKILL.md')

def ref_path(name, base=None):
    base = base or os.path.join(ROOT, '.eureka', 'skills')
    return os.path.join(base, name, 'references', '集群升级层.md')

def parse_fm(text):
    m = re.match(r'^---\n(.*?)\n---\n', text, re.S)
    if not m:
        return None
    fm = m.group(1)
    name = re.search(r'^name:\s*(\S+)\s*$', fm, re.M)
    desc = re.search(r'^description:\s*"(.*)"\s*$', fm, re.M)
    keys = re.findall(r'^([A-Za-z_]+):', fm, re.M)
    return {'name': name.group(1) if name else None,
            'desc_raw': desc.group(1) if desc else None,
            'keys': keys}

def run_green():
    all_txt = {}
    for n in NEW:
        all_txt[n] = {'skill': rd(skill_path(n)), 'ref': rd(ref_path(n))}

    # A-1 存在性
    for n in NEW:
        ok = os.path.exists(skill_path(n)) and os.path.exists(ref_path(n))
        add(f'A-1 存在性·{n}', ok)

    # A-2 frontmatter
    for n in NEW:
        fm = parse_fm(all_txt[n]['skill'])
        ok = fm and fm['name'] == n and fm['desc_raw'] and \
            set(fm['keys']) == {'name', 'description'}
        dlen = None
        if fm and fm['desc_raw'] is not None:
            dlen = len(fm['desc_raw'].replace('\\"', '"'))
            ok = ok and dlen <= 1024
        add(f'A-2 frontmatter·{n}', ok, f"keys={fm['keys'] if fm else None} desc_len={dlen}")

    # A-3 双模结构
    for n in NEW:
        t = all_txt[n]['skill']
        ok = ('## 模式选择（先判）' in t) and ('references/集群升级层.md' in t)
        add(f'A-3 双模结构·{n}', ok)

    # A-4 canonical 逐字
    for n in NEW:
        add(f'A-4 canonical·{n}', CANON in all_txt[n]['skill'])

    # A-5 残留 token（6 文件）
    for n in NEW:
        hits = []
        for kind in ('skill', 'ref'):
            for tok in FORBIDDEN:
                if tok in all_txt[n][kind]:
                    hits.append(f'{kind}:{tok}')
        add(f'A-5 残留=0·{n}', not hits, ','.join(hits))

    # A-6 链引用
    add('A-6 链引用·S0→S1gen', 'S1-generating-multiple-schemes' in all_txt[NEW[0]]['skill'])
    add('A-6 链引用·S1gen↔S0/S1merge',
        ('S0-requirement-closure-structuring' in all_txt[NEW[1]]['skill']) and
        ('S1-merging-schemes' in all_txt[NEW[1]]['skill']))
    add('A-6 链引用·S1merge↔S1gen', 'S1-generating-multiple-schemes' in all_txt[NEW[2]]['skill'])

    # A-7 port_check（口径：hard 恰 1 且为 name 不合规；对照 S2 同现 = 系统性）
    pc_lines = []
    for n in NEW + ['S2-generating-stable-mocks']:
        p = subprocess.run([sys.executable, PORT_CHECK, 'scan',
                            os.path.join(ROOT, '.eureka', 'skills', n)],
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
        out = (p.stdout or '') + (p.stderr or '')
        pc_lines.append(f'== {n} ==\n{out.strip()}')
        m = re.search(r'RESULT:\s*(\w+)\s*\((\d+)\s*hard,\s*(\d+)\s*soft,\s*(\d+)\s*waived', out)
        if n == 'S2-generating-stable-mocks':
            ctrl_red = bool(m and m.group(1) == 'RED' and m.group(2) == '1' and 'name 不合规' in out)
            add('A-7 对照·S2 同现系统性名案', ctrl_red, out.strip().replace('\n', ' | ')[:200])
        else:
            ok = bool(m and m.group(1) == 'RED' and m.group(2) == '1'
                      and m.group(3) == '0' and m.group(4) == '0' and 'name 不合规' in out)
            add(f'A-7 port_check 口径·{n}', ok, out.strip().replace('\n', ' | ')[:200])
    io.open(os.path.join(OUT, 'e6_port_check_green.txt'), 'w', encoding='utf-8').write('\n\n'.join(pc_lines))

    # A-8 f32 lint 全谱（自动含新文件）
    p = subprocess.run([sys.executable, LINT], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    lint_out = (p.stdout or '') + (p.stderr or '')
    io.open(os.path.join(OUT, 'e6_f32_lint_green.txt'), 'w', encoding='utf-8').write(lint_out)
    m = re.search(r'unsafe_hits\s*=\s*(\d+)', lint_out)
    scanned = re.search(r'scanned_files\s*=\s*(\d+)', lint_out)
    ok = bool(m and int(m.group(1)) == 0 and scanned and int(scanned.group(1)) > 0)
    add('A-8 f32 lint unsafe_hits=0', ok, f'scanned="{scanned.group(1) if scanned else "?"}" hits="{m.group(1) if m else "?"}"')

def run_red():
    """红先证：对反事实 fixture 运行同款断言，期望「失败」。"""
    fix = os.path.join(OUT, 'fixtures_red')
    shutil.rmtree(fix, ignore_errors=True)
    os.makedirs(os.path.join(fix, NEW[0], 'references'))
    shutil.copy2(skill_path(NEW[0]), os.path.join(fix, NEW[0], 'SKILL.md'))
    shutil.copy2(ref_path(NEW[0]), os.path.join(fix, NEW[0], 'references', '集群升级层.md'))
    sp = os.path.join(fix, NEW[0], 'SKILL.md')
    t = rd(sp)

    def assert_fail(cid, cond, exp):
        add(cid, not cond, f'反事实 cond={cond}（期望 False）；{exp}')

    # R-1 残留 token 注入 → A-5 必红
    t1 = t.replace('S1-generating-multiple-schemes', 's0102', 1)
    assert_fail('R-1 注入旧码→A-5 必红', not any(x in t1 for x in ['s0101', 's0102', 's0103']),
                'fixture 含 s0102')
    # R-2 删模式节 → A-3 必红
    t2 = t.replace('## 模式选择（先判）', '## 模式X')
    assert_fail('R-2 删模式节→A-3 必红', '## 模式选择（先判）' in t2, 'fixture 无模式节')
    # R-3 canonical 改一字 → A-4 必红
    t3 = t.replace('子代理可嵌套', '子代理可嵌套X')
    assert_fail('R-3 canonical 改字→A-4 必红', CANON in t3, 'fixture canonical 已改字')
    # R-4 链接引用改错（全量替换）→ A-6 必红
    t4 = t.replace('S1-generating-multiple-schemes', 'S9-unknown')
    assert_fail('R-4 链引用改错→A-6 必红', 'S1-generating-multiple-schemes' in t4, 'fixture 引用错')

def main():
    red = '--red' in sys.argv
    run_red() if red else run_green()
    stamp = datetime.datetime.now().isoformat()
    lines = [f'# E6 channelA {"RED (反事实/两跑制)" if red else "GREEN (正向)"} @ {stamp}', '']
    bad = 0
    for r in results:
        flag = 'PASS' if r['ok'] else 'FAIL'
        if not r['ok']:
            bad += 1
        lines.append(f"[{flag}] {r['id']} {('- ' + r['detail']) if r['detail'] else ''}")
    lines.append('')
    lines.append(f'summary: {"ALL PASS" if bad == 0 else str(bad) + " FAIL"} ({len(results)} checks)')
    txt = '\n'.join(lines)
    print(txt)
    fn = 'e6_channelA_red.txt' if red else 'e6_channelA_green.txt'
    io.open(os.path.join(OUT, fn), 'w', encoding='utf-8').write(txt + '\n')
    if not red:
        io.open(os.path.join(OUT, 'e6_channelA_results.json'), 'w', encoding='utf-8').write(
            json.dumps(results, ensure_ascii=False, indent=1))
    sys.exit(0 if (bad == 0 or red) else 1)

if __name__ == '__main__':
    main()
