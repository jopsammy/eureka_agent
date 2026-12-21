# -*- coding: utf-8 -*-
"""E6b 通道 A 静态断言器（含红先证两跑制）。
用法：
  python e6b_channelA.py            # GREEN 正向断言（真实文件）
  python e6b_channelA.py --red      # RED 反事实断言（fixture，期望「失败」）
输出：同目录 e6b_channelA_green.txt / e6b_channelA_red.txt / e6b_channelA_results.json
"""
import os, io, re, sys, json, shutil, subprocess, datetime

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

ROOT = r'D:\eureka_agent'
OUT = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(ROOT, '.eureka', 'skills')
S0, G, M = 'S0-requirement-closure-structuring', 'S1-generating-multiple-schemes', 'S1-merging-schemes'
M4 = 'M4-tenstoneheartslaws'
README = os.path.join(ROOT, '.eureka', 'README.md')
CANON = ('子代理可嵌套（`general` 有 task 权限，`subagent_depth` 已启用）；'
         '可在自身委派范围内自行发起并闭环 GN-004 审查；不得越级自行宣称闭合；'
         '越级 / 人类裁决点返回闸门包 → 上级裁决 → 同一 `task_id` 续接。')
FORBIDDEN = ['s0101', 's0102', 's0103', 'AskUserQuestion', 'TodoWrite', 'SearchCodebase',
             'parallel-sub-agent', 'general_purpose_task', '已解锁', '三件套阶段',
             '本批', '（新增）', 'NotifyUser']
LINT = r'D:\eureka_agent\test_reports\f32\lint\f32_lint.py'

results = []
def add(cid, ok, detail=''):
    results.append({'id': cid, 'ok': bool(ok), 'detail': detail})

def rd(p):
    return io.open(p, encoding='utf-8', errors='replace').read()

def sp(name, base=None):
    base = base or SK
    return os.path.join(base, name, 'SKILL.md')

def rp(name, base=None):
    base = base or SK
    return os.path.join(base, name, 'references', '集群升级层.md')

def parse_fm(text):
    m = re.match(r'^---\n(.*?)\n---\n', text, re.S)
    if not m:
        return None
    fm = m.group(1)
    name = re.search(r'^name:\s*(\S+)\s*$', fm, re.M)
    desc = re.search(r'^description:\s*"(.*)"\s*$', fm, re.M)
    return {'name': name.group(1) if name else None,
            'desc': desc.group(1).replace('\\"', '"') if desc else None}

def check_core(name, t_skill, t_ref, base=None):
    """B-1~B-4 核心断言；返回 list[(cid, ok, detail)]。base 仅用于 fixtures 场景的替换源。"""
    rs = []
    if name == S0:
        need = ['结构对齐检查', '缺口', '漂移', '冲突', '锚点', 'M4-tenstoneheartslaws', '回程对齐', '人类式非结构化']
        miss = [x for x in need if x not in t_ref]
        rs.append(('B-1 S0-ref 对齐款', not miss, ','.join(miss)))
        rs.append(('B-1b S0-skill desc 含对齐检查',
                   '结构对齐检查' in (parse_fm(t_skill) or {}).get('desc', ''), ''))
    if name == G:
        need = ['顶层', '中层语义级', '工程落地级', '自主决策分叉维度', '语义对齐委派', '维度框架']
        miss = [x for x in need if x not in t_ref]
        rs.append(('B-2 G-ref 分层判据', not miss, ','.join(miss)))
        rs.append(('B-2b G-ref 旧统一门已移除',
                   '分叉维度未获人类认可不得拉起子代理' not in t_ref, ''))
    if name == M:
        need = ['TSL', 'M4-tenstoneheartslaws', '显式逐条共识', '未确认不算收束', '分层回抛', '顶层维度取舍', '冻结-协商-解冻']
        miss = [x for x in need if x not in t_ref]
        rs.append(('B-3 M-ref TSL 合流款', not miss, ','.join(miss)))
    if name == M4:
        desc = (parse_fm(t_skill) or {}).get('desc', '')
        rs.append(('B-4 M4 desc 缩写补明', ('TSL' in desc) and ('协同纪律' in desc) and ('缩写' in desc), ''))
        rs.append(('B-4b M4 名称行补明', '缩写 TSL，即「协同纪律」的缩写' in t_skill, ''))
    return rs

def run_green():
    t = {}
    for n in (S0, G, M):
        t[n] = {'skill': rd(sp(n)), 'ref': rd(rp(n))}
    t[M4] = {'skill': rd(sp(M4)), 'ref': ''}
    for n in (S0, G, M):
        for cid, ok, det in check_core(n, t[n]['skill'], t[n]['ref']):
            add(cid, ok, det)
    for cid, ok, det in check_core(M4, t[M4]['skill'], t[M4]['ref']):
        add(cid, ok, det)

    # B-5 canonical 逐字仍在
    for n in (S0, G, M):
        add(f'B-5 canonical·{n}', CANON in t[n]['skill'])

    # B-6 描述长度 ≤1024（三件 + M4）
    for n in (S0, G, M, M4):
        fm = parse_fm(t[n]['skill']) or {}
        d = fm.get('desc') or ''
        add(f'B-6 desc≤1024·{n}', 0 < len(d) <= 1024, f'len={len(d)}')

    # B-7 残留 token = 0（六文件）
    hits = []
    for n in (S0, G, M):
        for kind in ('skill', 'ref'):
            for tok in FORBIDDEN:
                if tok in t[n][kind]:
                    hits.append(f'{n}/{kind}:{tok}')
    add('B-7 残留 token=0', not hits, ','.join(hits))

    # B-8 README 补明
    rm = rd(README)
    add('B-8 README TSL 补明', '缩写 TSL，即「协同纪律」的缩写' in rm)

    # B-9 f32 lint 全谱
    p = subprocess.run([sys.executable, LINT], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    lint_out = (p.stdout or '') + (p.stderr or '')
    io.open(os.path.join(OUT, 'e6b_f32_lint_green.txt'), 'w', encoding='utf-8').write(lint_out)
    m = re.search(r'unsafe_hits\s*=\s*(\d+)', lint_out)
    scanned = re.search(r'scanned_files\s*=\s*(\d+)', lint_out)
    ok = bool(m and int(m.group(1)) == 0 and scanned and int(scanned.group(1)) > 0)
    add('B-9 f32 lint unsafe_hits=0', ok, f'scanned="{scanned.group(1) if scanned else "?"}" hits="{m.group(1) if m else "?"}"')

def run_red():
    """红先证：反事实 fixture 上运行同款断言，期望「失败」（判据有区分力）。"""
    fix = os.path.join(OUT, 'fixtures_red')
    shutil.rmtree(fix, ignore_errors=True)
    # 复制四件编码
    for n in (S0, G, M, M4):
        os.makedirs(os.path.join(fix, n, 'references'), exist_ok=True)
        shutil.copy2(sp(n), os.path.join(fix, n, 'SKILL.md'))
        if os.path.exists(rp(n)):
            shutil.copy2(rp(n), os.path.join(fix, n, 'references', '集群升级层.md'))

    def assert_fail(cid, cond, exp):
        add(cid, not cond, f'反事实断言升级为 True（期望 False）=' + str(cond) + f'；{exp}')

    # R-1 S0-ref 去掉「漂移」→ B-1 必红
    p = os.path.join(fix, S0, 'references', '集群升级层.md')
    s0r = rd(p).replace('漂移', 'X移')
    need = ['结构对齐检查', '缺口', '漂移', '冲突', '锚点', 'M4-tenstoneheartslaws', '回程对齐', '人类式非结构化']
    assert_fail('R-1 S0 去漂移→B-1 必红', all(x in s0r for x in need), 'fixture 无「漂移」')
    # R-2 G-ref 改中层语义级 → B-2 必红
    p = os.path.join(fix, G, 'references', '集群升级层.md')
    g1 = rd(p).replace('中层语义级', 'X层')
    need_g = ['顶层', '中层语义级', '工程落地级', '自主决策分叉维度', '语义对齐委派', '维度框架']
    assert_fail('R-2 G 改中层→B-2 必红', all(x in g1 for x in need_g), 'fixture 无「中层语义级」')
    # R-3 M-ref 去 TSL → B-3 必红
    p = os.path.join(fix, M, 'references', '集群升级层.md')
    m1 = rd(p).replace('TSL', 'X')
    need_m = ['TSL', 'M4-tenstoneheartslaws', '显式逐条共识', '未确认不算收束', '分层回抛', '顶层维度取舍', '冻结-协商-解冻']
    assert_fail('R-3 M 去 TSL→B-3 必红', all(x in m1 for x in need_m), 'fixture 无「TSL」')
    # R-4 M4 desc 缩写句移除 → B-4 必红
    p = os.path.join(fix, M4, 'SKILL.md')
    m4 = rd(p).replace('（TSL＝协同纪律的缩写）', '（X）')
    desc = (re.search(r'^description:\s*"(.*)"\s*$', read_fm_zone(m4), re.M) or [None, ''])
    d = desc.group(1) if hasattr(desc, 'group') else ''
    assert_fail('R-4 M4 去缩写句→B-4 必红', ('协同纪律' in d) and ('缩写' in d), 'fixture 无缩写句')

def read_fm_zone(text):
    m = re.match(r'^---\n(.*?)\n---\n', text, re.S)
    return m.group(1) if m else ''

def main():
    red = '--red' in sys.argv
    run_red() if red else run_green()
    stamp = datetime.datetime.now().isoformat()
    lines = [f'# E6b channelA {"RED (反事实/两跑制)" if red else "GREEN (正向)"} @ {stamp}', '']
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
    fn = 'e6b_channelA_red.txt' if red else 'e6b_channelA_green.txt'
    io.open(os.path.join(OUT, fn), 'w', encoding='utf-8').write(txt + '\n')
    if not red:
        io.open(os.path.join(OUT, 'e6b_channelA_results.json'), 'w', encoding='utf-8').write(
            json.dumps(results, ensure_ascii=False, indent=1))
    sys.exit(0 if (bad == 0 or red) else 1)

if __name__ == '__main__':
    main()
