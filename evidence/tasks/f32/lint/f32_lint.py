import os, io, re, sys, json

ROOT = r'D:\eureka_agent'
TARGETS = [
    r'.opencode/rules',
    r'.opencode/skills',
    r'.eureka/rules',
    r'.eureka/skills',
    r'.eureka/agents',
]
EXTRA = [r'AGENTS.md']

# Unsafe capability claims. A hit is allowed only if the same line contains
# one of the qualification markers (these are the "forbidden phrase" mentions
# in the canonical section / incident warning).
UNSAFE = [
    r'无\s*`?Task`?\s*工具',
    r'无法直接拉起\s*GN-004',
    r'不能嵌套',
    r'无法嵌套',
    r'不能向人类提问',
    r'不具备.*(?:Task|task|嵌套)',
]
ALLOW_CONTEXT = [
    '禁止', '不得再以', '不得在旧名上', '误读', '纠正口径', '反例', '旧结论', '不能据此推断',
    'f32 canonical', '一级事故警示',
]

def iter_files():
    for rel in TARGETS:
        base = os.path.join(ROOT, rel)
        if not os.path.isdir(base):
            continue
        for dp, dns, fns in os.walk(base):
            dns[:] = [d for d in dns if d not in ('node_modules', '__pycache__', '.git')]
            for fn in fns:
                if fn.endswith(('.md', '.ts', '.js', '.json', '.txt')):
                    yield os.path.join(dp, fn)
    for rel in EXTRA:
        p = os.path.join(ROOT, rel)
        if os.path.exists(p):
            yield p

def scan_file(p):
    hits = []
    lines = io.open(p, encoding='utf-8', errors='replace').read().splitlines()
    for i, line in enumerate(lines):
        for pat in UNSAFE:
            if re.search(pat, line):
                if any(m in line for m in ALLOW_CONTEXT):
                    continue
                hits.append((i + 1, pat, line.strip()[:220]))
                break
    return hits

def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--fixture':
        p = sys.argv[2]
        hits = scan_file(p)
        out = os.path.join(ROOT, 'test_reports', 'f32', 'lint', 'fixture_result.txt')
        io.open(out, 'w', encoding='utf-8').write(
            'fixture=%s\nhits=%d\n' % (p, len(hits)) +
            '\n'.join('%d %s %s' % h for h in hits)
        )
        print('fixture_hits=%d' % len(hits))
        return 1 if hits else 0

    files = list(iter_files())
    all_hits = []
    for p in files:
        for h in scan_file(p):
            all_hits.append((os.path.relpath(p, ROOT).replace('\\', '/'),) + h)
    out = os.path.join(ROOT, 'test_reports', 'f32', 'lint', 'lint_result.txt')
    with io.open(out, 'w', encoding='utf-8') as f:
        f.write('scanned_files=%d\n' % len(files))
        f.write('unsafe_hits=%d\n' % len(all_hits))
        for h in all_hits:
            f.write('%s:%d %s | %s\n' % h)
    print('scanned_files=%d' % len(files))
    print('unsafe_hits=%d' % len(all_hits))
    print('result=' + out)
    return 1 if all_hits else 0

if __name__ == '__main__':
    sys.exit(main())
