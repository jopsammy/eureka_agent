# -*- coding: utf-8 -*-
"""f13 D-B5-1 步骤5：受影响套件零劣化验证（renderer-browser 委派呈现全族 + AgentChat + U6 族）。

OB-1 纪律：逐文件独立进程。产品码零改动——本跑为「渲染链绿」结论的独立测试资产印证 + 零劣化数字。
复算：python test_reports/f13_b5_d_b5_1_suite_check.py
"""
import io
import json
import re
import subprocess
import time

PNPM = r'C:\Users\jopsa\AppData\Roaming\npm\node_global\pnpm.cmd'
CHERRY = r'd:\eureka_agent\cherry-studio-v1.9'
OUT = (r'd:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B5\d_b5_1_fix'
       r'\suite_zero_regression.txt')

# 受影响面：委派呈现全族（f8 资产）+ AgentChat（AgentSessionMessages 宿主）+ U6 族（治理卡，gov-block 同视觉语言）
FILES = [
    r'src/renderer/src/pages/home/Messages/Blocks/__tests__/SubagentBlock.test.tsx',
    r'src/renderer/src/pages/home/Messages/Blocks/__tests__/ExecutionGroupSubagentVisibility.test.tsx',
    r'src/renderer/src/pages/home/Messages/Blocks/__tests__/DelegationNxMAdversarial.test.tsx',
    r'src/renderer/src/pages/agents/__tests__/DelegationDrilldownE2E.test.tsx',
    r'src/renderer/src/pages/agents/__tests__/AgentChat.test.tsx',
    r'src/renderer/src/pages/agents/components/u6/__tests__/GovernanceVisualLanguage.test.tsx',
    r'src/renderer/src/pages/agents/components/u6/__tests__/GovernanceVisualSeparation.test.tsx',
    r'src/renderer/src/services/messageStreaming/callbacks/__tests__/SubagentBlockPersistIdempotency.test.ts',
    r'src/renderer/src/services/messageStreaming/callbacks/__tests__/SubagentOwnershipKeys.test.ts',
]

total_files = total_tests = failed_files = failed_tests = 0
sections = []
for i, f in enumerate(FILES):
    r = subprocess.run(
        [PNPM, 'vitest', '--project', 'renderer-browser', '--run', f],
        cwd=CHERRY, capture_output=True, text=True, encoding='utf-8', errors='replace',
        timeout=900, shell=True)
    text = (r.stdout or '') + '\n[stderr]\n' + (r.stderr or '')
    text = re.sub(r'\x1b\[[0-9;]*m', '', text)  # 剥 ANSI 转义（Test Files 行与数字间有色彩码）
    m_files = re.findall(r'Test Files\s+(\d+) passed \((\d+)\)', text)
    m_tests = re.findall(r'Tests\s+(\d+) passed \((\d+)\)', text)
    p_f, t_f = (int(m_files[-1][0]), int(m_files[-1][1])) if m_files else (0, 1)
    p_t, t_t = (int(m_tests[-1][0]), int(m_tests[-1][1])) if m_tests else (0, 0)
    total_files += t_f
    failed_files += t_f - p_f
    total_tests += t_t
    failed_tests += t_t - p_t
    ok = p_f == t_f and p_t == t_t and t_t > 0
    sections.append(f"=== [{i+1}/{len(FILES)}] {f}\nexit={r.returncode}  files {p_f}/{t_f}  tests {p_t}/{t_t}"
                    + ('' if ok else f"\nRAW(head 800):\n{text[:800]}"))
    print(f"[{i+1}/{len(FILES)}] {'OK ' if ok else 'FAIL'} files {p_f}/{t_f} tests {p_t}/{t_t}  {f.split('/')[-1]}")
    time.sleep(3)

summary = (
    f"# D-B5-1 受影响套件零劣化验证（{time.strftime('%Y-%m-%d %H:%M:%S')}）\n\n"
    f"- 跑法：renderer-browser 逐文件独立进程（OB-1 口径），批间 3s\n"
    f"- 范围：委派呈现全族 4 + AgentChat 1 + U6 视觉族 2 + SUBAGENT 持久化/归属键 2 = {len(FILES)} 文件\n"
    f"- 产品码零改动（本修复仅 test_reports 器械），套件应全绿 = 渲染链绿结论的独立测试资产印证\n"
    f"- 汇总：Test Files {total_files - failed_files}/{total_files} passed；Tests {total_tests - failed_tests}/{total_tests} passed\n\n"
    + '\n'.join(sections)
)
with io.open(OUT, 'w', encoding='utf-8') as fh:
    fh.write(summary)
print(f"\nSUMMARY: files {total_files - failed_files}/{total_files}  tests {total_tests - failed_tests}/{total_tests}")
print("written:", OUT)
