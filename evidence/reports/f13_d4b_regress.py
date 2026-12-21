# -*- coding: utf-8 -*-
"""D-B4-B 修复回归对账（2026-09-23）：u6 族 + AgentChat + store 族零劣化。

口径：renderer-browser 逐文件独立进程（OB-1 环境约束）+ 4s 批间冷却；
store 族走 renderer(jsdom) 项目。复算：python test_reports/f13_d4b_regress.py
"""
import re
import subprocess
import time

PNPM = r'C:\Users\jopsa\AppData\Roaming\npm\node_global\pnpm.cmd'
CHERRY = r'd:\eureka_agent\cherry-studio-v1.9'
OUT = r'd:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B4\d4b_fix\regression_suite.txt'

BROWSER_FILES = [
    'src/renderer/src/pages/agents/components/u6/__tests__/U6AdjudicationCenter.test.tsx',
    'src/renderer/src/pages/agents/components/u6/__tests__/U6QuestionCardList.test.tsx',
    'src/renderer/src/pages/agents/components/u6/__tests__/U6QuestionCard.test.tsx',
    'src/renderer/src/pages/agents/components/u6/__tests__/GovernanceVisualLanguage.test.tsx',
    'src/renderer/src/pages/agents/components/u6/__tests__/GovernanceVisualSeparation.test.tsx',
    'src/renderer/src/pages/agents/components/u6/__tests__/AwaitingElsewhereBanner.test.tsx',
    'src/renderer/src/pages/agents/components/u6/__tests__/U6SignalPresenter.test.tsx',
    'src/renderer/src/pages/agents/__tests__/AgentChat.test.tsx',
    'src/renderer/src/pages/agents/__tests__/DelegationDrilldownE2E.test.tsx',
    'src/renderer/src/pages/agents/components/__tests__/AgentSessionMessages.snapshotLoop.test.tsx',
]
RENDERER_FILES = [
    'src/renderer/src/store/__tests__/u6Adjudication.test.ts',
    'src/renderer/src/store/__tests__/u6Adjudication.reconcile.test.ts',
    'src/renderer/src/store/__tests__/u6Signal.test.ts',
    'src/renderer/src/pages/agents/components/u6/__tests__/useU6GovernanceLedgerReconcile.test.tsx',
]


def run(project, files):
    total = passed = 0
    sections = []
    for f in files:
        r = subprocess.run([PNPM, 'vitest', '--project', project, '--run', f],
                           cwd=CHERRY, capture_output=True, text=True,
                           encoding='utf-8', errors='replace', timeout=900)
        text = (r.stdout or '') + '\n[stderr]\n' + (r.stderr or '')
        clean = re.sub(r'\x1b\[[0-9;]*m', '', text)
        m_f = re.findall(r'Test Files\s+(\d+) passed \((\d+)\)', clean)
        m_t = re.findall(r'Tests\s+(\d+) passed \((\d+)\)', clean)
        if not m_t:
            # 失败形态：Tests 行带 failed 计数——抓全量计数行兜底
            m_t = re.findall(r'Tests?\s+(\d+) passed \| (\d+) failed \((\d+)\)', clean)
            if m_t:
                p_t, _fail, t_t = (int(m_t[-1][0]), int(m_t[-1][1]), int(m_t[-1][2]))
                m_f = [[str(1 if _fail == 0 else 0), '1']]
            else:
                p_t, t_t = 0, 0
        else:
            p_t, t_t = int(m_t[-1][0]), int(m_t[-1][1])
        p_f, t_f = (int(m_f[-1][0]), int(m_f[-1][1])) if m_f else (0, 1 if t_t else 0)
        total += t_t
        passed += p_t
        line = f"[{project}] {f} -> files {p_f}/{t_f} tests {p_t}/{t_t} exit={r.returncode}"
        print(line)
        sections.append(line + ('\n' + clean[-1800:] if p_t != t_t else ''))
        time.sleep(4)
    return passed, total, sections


all_sections = []
p1, t1, s1 = run('renderer-browser', BROWSER_FILES)
p2, t2, s2 = run('renderer', RENDERER_FILES)
summary = (f"# D-B4-B 回归对账 {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
           f"- renderer-browser（逐文件独立进程，OB-1 口径）：{p1}/{t1} passed\n"
           f"- renderer(jsdom)：{p2}/{t2} passed\n"
           f"- 合计：{p1 + p2}/{t1 + t2} passed\n\n" + '\n\n'.join(s1 + s2))
open(OUT, 'w', encoding='utf-8').write(summary)
print(f"SUMMARY browser {p1}/{t1} renderer {p2}/{t2} -> {OUT}")
