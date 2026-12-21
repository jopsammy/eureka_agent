# -*- coding: utf-8 -*-
"""f13 T7.5 / D9 回归：renderer-browser 逐文件独立进程对账（OB-1 口径）。
母本 = test_reports/f13_b2_batch_run.py（逻辑不变，仅改输出路径与预期总数）。
预期口径：B0 基线 155 → +9(PinnedTodoPanel)+5(ToolDispatch)=169 → D6 批 +13 = 182
（note/00 §一「browser 全量 182/182 零劣化」为最新权威口径）。
复算：python test_reports/f13_t75_d9_browser_batch.py
"""
import io
import re
import subprocess
import time

PNPM = r'C:\Users\jopsa\AppData\Roaming\npm\node_global\pnpm.cmd'
CHERRY = r'd:\eureka_agent\cherry-studio-v1.9'
CFG = CHERRY + r'\vitest.config.ts'
OUT = r'd:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T75\d9_fix\regress_renderer_browser.txt'
EXPECTED = 182  # D6 批后口径（169 + 13）
BATCH = 1

cfg = io.open(CFG, encoding='utf-8').read()
start = cfg.index("name: 'renderer-browser'")
seg = cfg[start:]
files = sorted(set(re.findall(r"'(src/renderer/[^']+\.test\.tsx?)'", seg)))
print(f'[batch] include files = {len(files)}')

total_files = total_tests = failed_files = failed_tests = 0
sections = []
for i in range(0, len(files), BATCH):
    batch = files[i:i + BATCH]
    r = subprocess.run(
        [PNPM, 'vitest', '--project', 'renderer-browser', '--run'] + batch,
        cwd=CHERRY, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=900)
    text = re.sub(r'\x1b\[[0-9;]*m', '', (r.stdout or '') + '\n[stderr]\n' + (r.stderr or ''))
    m_files = re.findall(r'Test Files\s+(\d+) passed \((\d+)\)', text)
    m_tests = re.findall(r'Tests\s+(\d+) passed(?:\s*\|\s*\d+ skipped)? \((\d+)\)', text)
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
    f"# f13 T7.5/D9 renderer-browser 逐文件对账（{time.strftime('%Y-%m-%d %H:%M:%S')}）\n\n"
    f"- 跑法：include 全 {len(files)} 文件，{BATCH} 文件/批，批间 4s 冷却（OB-1 口径）\n"
    f"- 汇总：Test Files {total_files - failed_files}/{total_files} passed；Tests {total_tests - failed_tests}/{total_tests} passed\n"
    f"- 对照基线：D6 批后口径 {EXPECTED}（B0 155 + 9 + 5 = 169 → D6 +13 = 182）\n\n"
    + '\n\n'.join(sections)
)
io.open(OUT, 'w', encoding='utf-8').write(summary + '\n')
print(f'[batch] SUMMARY files {total_files - failed_files}/{total_files} tests {total_tests - failed_tests}/{total_tests} (expected {EXPECTED})')
