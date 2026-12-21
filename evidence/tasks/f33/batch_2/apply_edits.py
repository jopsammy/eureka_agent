# -*- coding: utf-8 -*-
"""f33 batch_2 G3/G4/G5 edits (assert-once, UTF-8/LF preserved).
usage: python apply_edits.py g3|g4|g5
"""
import json
import sys
from pathlib import Path

C = Path(r'D:\eureka_agent\cherry-studio-v1.9')
fails = []


def rd(p):
    return p.read_text(encoding='utf-8')


def wr(p, t):
    with open(p, 'w', encoding='utf-8', newline='') as f:
        f.write(t)


def rep(text, old, new, label):
    n = text.count(old)
    if n != 1:
        fails.append('%s: expected 1, found %d' % (label, n))
        return text
    print('  [ok] %s' % label)
    return text.replace(old, new)


def g3():
    p = C / 'package.json'
    t = rd(p)
    t = rep(t,
            '    "skills:sync": "tsx scripts/skills-sync.ts",\n    "skills:check": "tsx scripts/skills-check.ts",\n',
            '',
            'pkg: remove skills:sync/check entries')
    t = rep(t,
            ' && pnpm skills:check',
            '',
            'pkg: remove skills:check from ci:basic-check')
    if fails:
        return
    wr(p, t)
    json.loads(rd(p))  # JSON validity check
    print('  [ok] package.json valid JSON')


def g4():
    p = C / '.github/workflows/ci.yml'
    t = rd(p)
    t = rep(t,
            '      - name: Skills Check\n        run: pnpm skills:check\n\n',
            '',
            'ci.yml: remove Skills Check step')
    if not fails:
        wr(p, t)

    p = C / 'CLAUDE.md'
    t = rd(p)
    t = rep(t,
            'If the skill is unavailable, directly read `.agents/skills/gh-create-pr/SKILL.md` and follow it manually.',
            "If the skill is unavailable, follow the repository's PR workflow manually.",
            'CLAUDE.md: PR fallback sentence')
    t = rep(t,
            'If the skill is unavailable, directly read `.agents/skills/gh-create-issue/SKILL.md` and follow it manually.',
            "If the skill is unavailable, follow the repository's issue workflow manually.",
            'CLAUDE.md: issue fallback sentence')
    if not fails:
        wr(p, t)

    p = C / '.github/workflows/prepare-release.yml'
    t = rd(p)
    t = rep(t,
            '            Read the skill instructions from .agents/skills/prepare-release/SKILL.md and follow them exactly.\n\n',
            '',
            'prepare-release.yml: remove dead skill path line')
    if not fails:
        wr(p, t)

    p = C / '.github/pull_request_template.md'
    t = rd(p)
    t = rep(t,
            '- [ ] Self-review: I have reviewed my own code (e.g., via [`/gh-pr-review`](/.claude/skills/gh-pr-review/SKILL.md), `gh pr diff`, or GitHub UI) before requesting review from others',
            '- [ ] Self-review: I have reviewed my own code (e.g., via the `code-review` skill, `gh pr diff`, or GitHub UI) before requesting review from others',
            'PR template: replace dead skill link')
    if not fails:
        wr(p, t)


def g5():
    p = C / '.gitignore'
    t = rd(p)
    t = rep(t,
            '!.claude/skills/\n!.claude/skills/**\n',
            '',
            'gitignore: remove .claude/skills whitelist')
    if not fails:
        wr(p, t)


if __name__ == '__main__':
    which = sys.argv[1] if len(sys.argv) > 1 else ''
    {"g3": g3, "g4": g4, "g5": g5}.get(which, lambda: fails.append('bad group'))()
    if fails:
        print('FAIL:', fails)
        raise SystemExit(1)
    print('GROUP %s OK' % which.upper())
