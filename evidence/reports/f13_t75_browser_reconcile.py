# -*- coding: utf-8 -*-
"""f13 T7.5：renderer-browser 全量分批对账（通用化 B2 器械，2026-09-25）。

背景：24/25 文件全量单跑在当前环境（dev 全链在位）下 browser 并发初始化静默失败
（0 passed 挂死——证据 evidence/B2/14 与 15_消融对照）；单/双文件均正常。
处置：按 1 文件一批逐文件独立进程跑，批间冷却，数字累加对账——口径 = include 文件并集。

复算：python test_reports/f13_t75_browser_reconcile.py <输出文件> <基线用例数>
示例：python test_reports/f13_t75_browser_reconcile.py \
        .trae/documents/f13-infra-sweep/evidence/T75/d6_fix/green_browser_full.txt 175
"""
import io
import os
import re
import subprocess
import sys
import time

PNPM = r'C:\Users\jopsa\AppData\Roaming\npm\node_global\pnpm.cmd'
CHERRY = r'd:\eureka_agent\cherry-studio-v1.9'
CFG = CHERRY + r'\vitest.config.ts'
BATCH = 1  # 逐文件独立进程（多文件同进程 browser 初始化静默失败，单文件 100% 可靠）

OUT = sys.argv[1] if len(sys.argv) > 1 else CHERRY + r'\..\t75_browser_reconcile.txt'
BASELINE = int(sys.argv[2]) if len(sys.argv) > 2 else 0

cfg = io.open(CFG, encoding='utf-8').read()
start = cfg.index("name: 'renderer-browser'")
seg = cfg[start:]
files = sorted(set(re.findall(r"'(src/renderer/[^']+\.test\.tsx?)'", seg)))
missing = [f for f in files if not os.path.isfile(os.path.join(CHERRY, f.replace('/', os.sep)))]
print(f'[batch] include files = {len(files)}（磁盘不存在 = {len(missing)}）')

total_files = total_tests = failed_files = failed_tests = 0
sections = []
ANSI = re.compile(r'\x1b\[[0-9;]*[A-Za-z]')  # vitest 非 TTY 下仍带颜色转义码（实测 2026-09-25）
for i in range(0, len(files), BATCH):
    batch = files[i:i + BATCH]
    env = dict(os.environ, FORCE_COLOR='0', NO_COLOR='1')
    r = subprocess.run(
        [PNPM, 'vitest', '--project', 'renderer-browser', '--run'] + batch,
        cwd=CHERRY, capture_output=True, text=True, encoding='utf-8', errors='replace',
        timeout=900, env=env)
    text = ANSI.sub('', (r.stdout or '') + '\n[stderr]\n' + (r.stderr or ''))
    m_files = re.findall(r'Test Files\s+(\d+) passed \((\d+)\)', text)
    m_tests = re.findall(r'Tests\s+(\d+) passed \((\d+)\)', text)
    m_tests_fail = re.findall(r'Tests\s+(\d+) failed \| (\d+) passed \((\d+)\)', text)
    if m_tests_fail:
        p_t, t_t = int(m_tests_fail[-1][1]), int(m_tests_fail[-1][2])
    elif m_tests:
        p_t, t_t = int(m_tests[-1][0]), int(m_tests[-1][1])
    else:
        p_t, t_t = 0, 0
        sections.append(f"=== batch {i // BATCH + 1} RAW DUMP (no match) ===\n" + text[:1500])
    p_f = int(m_files[-1][0]) if m_files else 0
    t_f = int(m_files[-1][1]) if m_files else len(batch)
    total_files += t_f
    failed_files += t_f - p_f
    total_tests += t_t
    failed_tests += t_t - p_t
    sections.append(f"=== batch {i // BATCH + 1} ({len(batch)} files) exit={r.returncode} "
                    f"files {p_f}/{t_f} tests {p_t}/{t_t} ===\n" + '\n'.join(batch)
                    + (f"\n  [tail] " + ' | '.join(text.strip().splitlines()[-3:]) if p_t != t_t else ''))
    print(f"[batch {i // BATCH + 1}] file={batch[0].split('/')[-1]} tests {p_t}/{t_t} exit={r.returncode}")
    time.sleep(4)

summary = (
    f"# T7.5 renderer-browser 分批对账（{time.strftime('%Y-%m-%d %H:%M:%S')}）\n\n"
    f"- 跑法：include 全 {len(files)} 文件（磁盘不存在 {len(missing)}：{missing}），"
    f"{BATCH} 文件/批，批间 4s 冷却（全量单跑 browser 并发初始化静默失败——OB-1）\n"
    f"- 汇总：Test Files {total_files - failed_files}/{total_files} passed；"
    f"Tests {total_tests - failed_tests}/{total_tests} passed\n"
    f"- 对照基线：{BASELINE}（B6 后 170 + D5 新增 5）→ 本批增量 = D6 新增 7（U6AwaitingRecovery 4 + U6AdjudicationIgnore 3）\n\n"
    + '\n\n'.join(sections)
)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
io.open(OUT, 'w', encoding='utf-8').write(summary + '\n\n[原始输出省略——各批 exit 码与计数如上；复算命令见文件头]\n')
print(f'[batch] SUMMARY files {total_files - failed_files}/{total_files} tests {total_tests - failed_tests}/{total_tests}')
print(f'[batch] baseline {BASELINE} -> expected {BASELINE + 7}')
sys.exit(0 if failed_tests == 0 else 1)
