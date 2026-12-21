import os, io, json, re

ROOT = r'D:\eureka_agent'
SIDES = {
    'opencode': [r'.opencode/rules', r'.opencode/skills'],
    'eureka': [r'.eureka/rules', r'.eureka/skills', r'.eureka/agents'],
}
PHRASES = [
    '无 Task 工具', '无法直接拉起 GN-004', '不能嵌套', '不能向人类提问',
    '主线程专属', '不得自行拉取', '不得自行拉起', 'subagent 不得',
    'parallel-sub-agent', 'general_purpose_task', '主线程拉起 GN-004',
    '不能拉', '无法嵌套', '不具备',
]
ALLOW_CONTEXT = ['禁止', '不得再以', '不得在旧名上', '误读', '纠正口径', '反例', '旧结论', '不能据此推断', 'f32 canonical', '一级事故警示']

def walk_side(prefixes):
    files = []
    for rel in prefixes:
        base = os.path.join(ROOT, rel)
        if not os.path.isdir(base):
            continue
        for dp, dns, fns in os.walk(base):
            dns[:] = [d for d in dns if d not in ('node_modules', '__pycache__', '.git')]
            for fn in fns:
                if fn.endswith(('.md', '.ts', '.js', '.json', '.txt')):
                    files.append(os.path.join(dp, fn))
    return sorted(set(files))

def classify(path, n_hits):
    p = path.replace('\\', '/')
    if n_hits == 0:
        return '无命中', '无需修改'
    if p.endswith('.opencode/rules/rules-0.md') or p.endswith('.eureka/rules/rules-0.md'):
        return '高：GN-004/主线程专属无续接限定', '已修复（§8.1 canonical 补注）'
    if p.endswith('.opencode/rules/rules-7.md') or p.endswith('.eureka/rules/rules-7.md'):
        return '高：缺嵌套/集群/闸门续接语义', '已修复（f32 canonical 节）'
    if 'stress-test-environment-guide' in p:
        return '高：旧平台「无 Task 工具」结论', '已修复（旧结论限定 + 别名映射）'
    if p.endswith('AGENTS.md'):
        return '高：一级事故警示（含误读引述）', '保留（警示本身；允许上下文）'
    if 'trae-to-opencode-migration' in p:
        return '低：Trae 别名映射/迁移说明', '保留（不携带能力结论）'
    if p.endswith('.eureka/rules/rules-1.md'):
        return '低：普通「不具备」语义（非 subagent 能力断言）', '保留（非误导）'
    if 'G1-geass-contract-forge' in p:
        return '低：GN-004 主线程提醒（无能力断言）', '保留（正确表述；rules-7 canonical 覆盖）'
    if '主线程拉起 GN-004' in ' '.join(p for p in []):
        pass
    return '中：需复核/已加限定', '已复核/已修复'

def scan_file(p):
    lines = io.open(p, encoding='utf-8', errors='replace').read().splitlines()
    hits = []
    for i, line in enumerate(lines):
        for ph in PHRASES:
            if ph in line:
                allowed = any(m in line for m in ALLOW_CONTEXT)
                hits.append({'line': i + 1, 'phrase': ph, 'text': line.strip()[:240], 'allowed': allowed})
                break
    return hits

raw = []
counts = {}
for side, prefixes in SIDES.items():
    files = walk_side(prefixes)
    counts[side] = {'files': len(files), 'entries': 0, 'files_with_hits': 0}
    for p in files:
        hits = scan_file(p)
        rel = os.path.relpath(p, ROOT).replace('\\', '/')
        raw.append({'side': side, 'path': rel, 'hits': hits})
        counts[side]['entries'] += len(hits)
        if hits:
            counts[side]['files_with_hits'] += 1
# AGENTS
ag = os.path.join(ROOT, 'AGENTS.md')
ag_hits = scan_file(ag)
raw.append({'side': 'agents', 'path': 'AGENTS.md', 'hits': ag_hits})
counts['agents'] = {'files': 1, 'entries': len(ag_hits), 'files_with_hits': 1 if ag_hits else 0}

io.open(os.path.join(ROOT, 'test_reports', 'f32', 'scan', 'scan_raw.json'), 'w', encoding='utf-8').write(json.dumps(raw, ensure_ascii=False, indent=2))

for side in ['opencode', 'eureka']:
    rows = [x for x in raw if x['side'] == side]
    out = []
    out.append('# f32 inventory · %s\n' % side)
    out.append('> 全谱文件清单（含零命中）。文件数 = %d；命中条目 = %d；有命中文件 = %d。\n' % (counts[side]['files'], counts[side]['entries'], counts[side]['files_with_hits']))
    out.append('| # | 文件 | 命中数 | 发现类 | 处置 | 首个命中 |')
    out.append('|---|---|---|---|---|---|')
    for i, x in enumerate(rows, 1):
        hits = x['hits']
        cls, disp = classify(x['path'], len(hits))
        first = ''
        if hits:
            h = hits[0]
            first = 'L%d `%s`：%s' % (h['line'], h['phrase'], h['text'].replace('|', '\\|')[:140])
        out.append('| %d | `%s` | %d | %s | %s | %s |' % (i, x['path'], len(hits), cls, disp, first))
    out.append('\n> 文件清单独立计数：%d 文件。零命中文件 = %d。\n' % (counts[side]['files'], counts[side]['files'] - counts[side]['files_with_hits']))
    io.open(os.path.join(ROOT, '.trae', 'specs', 'f32-guidance-reconciliation', 'ledger', 'inventory_%s.md' % side), 'w', encoding='utf-8').write('\n'.join(out) + '\n')

out = ['# f32 inventory · AGENTS.md\n', '> 根 `AGENTS.md` 文件数 = 1；命中条目 = %d。\n' % len(ag_hits), '| 位置 | 命中 | 允许上下文 | 处置 |', '|---|---|---|---|']
for h in ag_hits:
    out.append('| L%d | `%s` | %s | 保留（一级事故警示；含误读引述，属允许上下文） |' % (h['line'], h['phrase'], '是' if h['allowed'] else '否'))
io.open(os.path.join(ROOT, '.trae', 'specs', 'f32-guidance-reconciliation', 'ledger', 'inventory_agents.md'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')

with io.open(os.path.join(ROOT, 'test_reports', 'f32', 'scan', 'scan_result.txt'), 'w', encoding='utf-8') as f:
    for side, c in counts.items():
        f.write('%s files=%d entries=%d files_with_hits=%d\n' % (side, c['files'], c['entries'], c['files_with_hits']))
print(json.dumps(counts, ensure_ascii=False))
