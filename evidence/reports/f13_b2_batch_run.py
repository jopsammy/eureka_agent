# -*- coding: utf-8 -*-
"""f13 B2：renderer-browser 分批对账跑（2026-09-23）。

背景：24 文件全量单跑在当前环境（dev 全链在位）下 browser 并发初始化静默失败
（0 passed 挂死——证据 evidence/B2/14 与 15_消融对照）；单/双文件均正常。
处置：按 N 文件一批分批跑，批间冷却，数字累加对账——口径 = include 文件并集全覆盖。

复算：python test_reports/f13_b2_batch_run.py
"""
import io
import json
import re
import subprocess
import sys
import time

PNPM = r'C:\Users\jopsa\AppData\Roaming\npm\node_global\pnpm.cmd'
CHERRY = r'd:\eureka_agent\cherry-studio-v1.9'
CFG = CHERRY + r'\vitest.config.ts'
OUT = r'd:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B2\14_renderer-browser回归对账.txt'
BATCH = 1  # 逐文件独立进程：多文件同进程跑在当前环境 browser 初始化静默失败（0 passed），单文件 100% 可靠

cfg = io.open(CFG, encoding='utf-8').read()
# 抽 renderer-browser include 块内的文件行
start = cfg.index("name: 'renderer-browser'")
seg = cfg[start:]
files = re.findall(r"'(src/renderer/[^']+\.test\.tsx?)'", seg)
files = sorted(set(files))
print(f'[batch] include files = {len(files)}')

total_files = total_tests = failed_files = failed_tests = 0
sections = []
for i in range(0, len(files), BATCH):
    batch = files[i:i + BATCH]
    r = subprocess.run(
        [PNPM, 'vitest', '--project', 'renderer-browser', '--run'] + batch,
        cwd=CHERRY, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=900)
    text = (r.stdout or '') + '\n[stderr]\n' + (r.stderr or '')
    m_files = re.findall(r'Test Files\s+(\d+) passed \((\d+)\)', text)
    m_tests = re.findall(r'Tests\s+(\d+) passed \((\d+)\)', text)
    if not m_files:
        sections.append(f"=== batch {i // BATCH + 1} RAW DUMP (no match) ===\n" + text[:1500])
        print('[raw]', text[:800].replace('\n', ' | '))
    p_f, t_f = (int(m_files[-1][0]), int(m_files[-1][1])) if m_files else (0, len(batch))
    p_t, t_t = (int(m_tests[-1][0]), int(m_tests[-1][1])) if m_tests else (0, 0)
    total_files += t_f
    failed_files += t_f - p_f
    total_tests += t_t
    failed_tests += t_t - p_t
    sections.append(f"=== batch {i // BATCH + 1} ({len(batch)} files) exit={r.returncode} files {p_f}/{t_f} tests {p_t}/{t_t} ===\n" + '\n'.join(batch))
    print(f"[batch {i // BATCH + 1}] files {p_f}/{t_f} tests {p_t}/{t_t} exit={r.returncode}")
    time.sleep(4)

summary = (
    f"# B2 renderer-browser 分批对账（{time.strftime('%Y-%m-%d %H:%M:%S')}）\n\n"
    f"- 跑法：include 全 {len(files)} 文件，{BATCH} 文件/批，批间 4s 冷却（全量单跑在当前环境 browser 并发初始化静默失败，见 15_消融对照）\n"
    f"- 汇总：Test Files {total_files - failed_files}/{total_files} passed；Tests {total_tests - failed_tests}/{total_tests} passed\n"
    f"- 对照 B0 基线：155 用例 → 预期 155 + 9(PinnedTodoPanel) + 5(ToolDispatch) = {155 + 9 + 5}\n\n"
    + '\n\n'.join(sections)
)
io.open(OUT, 'w', encoding='utf-8').write(summary + '\n\n[原始输出省略——各批 exit 码与计数如上；复算命令见文件头]\n')
print(f'[batch] SUMMARY files {total_files - failed_files}/{total_files} tests {total_tests - failed_tests}/{total_tests}')
print(f'[batch] B0 baseline 155 -> expected {155 + 9 + 5}')
sys.exit(0 if failed_files == 0 and total_tests == 155 + 9 + 5 else 1)
