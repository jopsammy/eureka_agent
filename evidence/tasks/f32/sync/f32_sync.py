import os, io, sys

ROOT = r'D:\eureka_agent'
OPENCODE = os.path.join(ROOT, '.opencode', 'rules', 'rules-7.md')
EUREKA = os.path.join(ROOT, '.eureka', 'rules', 'rules-7.md')
OC0 = os.path.join(ROOT, '.opencode', 'rules', 'rules-0.md')
EU0 = os.path.join(ROOT, '.eureka', 'rules', 'rules-0.md')
AGENTS = os.path.join(ROOT, 'AGENTS.md')

MARKS = ['K1 委派形态', 'K2 general 能力', 'K3 GN-004', 'K4 人类信号',
         'K5 嵌套台账', 'K6 平台别名', 'K7 闸门协议', 'K8 三面职责',
         'K9 加载面', 'K10 误读判定']
PHRASES = ['嵌套与横向并行是常规形态', '不得直接调用',
           '同一 `task_id` 续接', '链式登记', 'parallel-sub-agent', 'general_purpose_task']
DYNAMIC = ['组级语义层正类', '每轮拓扑复核', '渐进明细', '不得删除语义层', '中层自主再分拆']

def read(p):
    return io.open(p, encoding='utf-8', errors='replace').read()

def check_text(name, text, marks=True):
    missing = []
    if marks:
        missing += ['MARK:' + m for m in MARKS if m not in text]
    missing += ['PHRASE:' + p for p in PHRASES if p not in text]
    return missing


def skill_checks():
    roots = [os.path.join(ROOT, '.opencode', 'skills'), os.path.join(ROOT, '.eureka', 'skills')]
    expected = 0
    missing = []
    for base in roots:
        for dp, dns, fns in os.walk(base):
            dns[:] = [d for d in dns if d not in ('node_modules', '__pycache__', '.git')]
            for fn in fns:
                if not fn.endswith('.md'):
                    continue
                p = os.path.join(dp, fn)
                t = read(p)
                if ('所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004' in t
                        or '所有 GN-004 审查动作由主线程拉起' in t):
                    expected += 1
                    if 'f32 canonical 补注' not in t:
                        missing.append(os.path.relpath(p, ROOT).replace('\\', '/'))
    return expected, missing

def agent_count():
    base = os.path.join(ROOT, '.eureka', 'agents')
    n = 0
    for dp, dns, fns in os.walk(base):
        for fn in fns:
            if fn.endswith('.md'):
                p = os.path.join(dp, fn)
                if 'GN-004' in read(p) or '主线程拉起' in read(p):
                    n += 1
    return n

def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--fixture':
        p = sys.argv[2]
        miss = check_text('fixture', read(p), marks=True)
        print('fixture_missing=%d' % len(miss))
        for m in miss:
            print(m)
        return 1 if miss else 0

    oc = read(OPENCODE)
    eu = read(EUREKA)
    oc0 = read(OC0)
    eu0 = read(EU0)
    ag = read(AGENTS)
    problems = []
    skill_expected, skill_missing = skill_checks()
    problems += ['skill missing qualifier: ' + m for m in skill_missing]
    agents_n = agent_count()
    problems += ['opencode/rules-7 ' + m for m in check_text('opencode', oc)]
    problems += ['eureka/rules-7 ' + m for m in check_text('eureka', eu)]
    problems += ['opencode/rules-7 DYNAMIC:' + d for d in DYNAMIC if d not in oc]
    problems += ['eureka/rules-7 DYNAMIC:' + d for d in DYNAMIC if d not in eu]
    def _sec11(t):
        i = t.find('## 十一、拓扑与委派动态优化')
        return t[i:] if i >= 0 else ''
    if _sec11(oc) != _sec11(eu):
        problems.append('rules-7 §十一 NOT_EQUAL')
    for label, text in [('opencode/rules-0', oc0), ('eureka/rules-0', eu0)]:
        if 'f32 canonical 补注' not in text:
            problems.append(label + ' MISSING:f32 canonical 补注')
    for label, needle in [('AGENTS', '一级事故警示'), ('AGENTS', '嵌套委派默认可用'),
                          ('AGENTS', '同一 `task_id` 续接')]:
        if needle not in ag:
            problems.append(label + ' MISSING:' + needle)

    out = os.path.join(ROOT, 'test_reports', 'f32', 'sync', 'sync_result.md')
    with io.open(out, 'w', encoding='utf-8') as f:
        f.write('# f32 sync result\n\n')
        f.write('- opencode/rules-7 marks: %s\n' % ('PASS' if not check_text('oc', oc) else 'FAIL'))
        f.write('- eureka/rules-7 marks: %s\n' % ('PASS' if not check_text('eu', eu) else 'FAIL'))
        f.write('- rules-0 f32 canonical 补注: %s\n' % ('PASS' if ('f32 canonical 补注' in oc0 and 'f32 canonical 补注' in eu0) else 'FAIL'))
        f.write('- AGENTS 一级事故警示: %s\n' % ('PASS' if ('一级事故警示' in ag and '嵌套委派默认可用' in ag) else 'FAIL'))
        f.write('- skills with standard GN-004 line: %d; missing qualifier: %d\n' % (skill_expected, len(skill_missing)))
        f.write('- .eureka/agents with GN-004/主线程 refs: %d (governance agents; qualifier not required)\n' % agents_n)
        f.write('\n## problems (%d)\n\n' % len(problems))
        for p in problems:
            f.write('- %s\n' % p)
    print('sync_problems=%d' % len(problems))
    print('result=' + out)
    return 1 if problems else 0

if __name__ == '__main__':
    sys.exit(main())
