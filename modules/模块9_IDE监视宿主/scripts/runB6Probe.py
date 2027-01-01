# -*- coding: utf-8 -*-
"""runB6Probe.py——G-6b Task 6b B6 探针编排器（「同一探针重跑」的 Electron 侧拉起器）。

职责（P-A2 安全层合规：electron.exe 经 Python subprocess 拉起，同 runElectronProbes.py）：
- 建/清测量树（B-1 probe.js 同形工作树）：real = sandbox/f7_baseline_probe/workdir_real；
  synth = sandbox/f7_baseline_probe/synth_tree/{gentle_area,storm_area,node_modules/pkg-a}；
- 顺序跑 real → synth 两档，原文 tee 落盘 test_reports/f7_b6_<ts>/；
- 逐档退出码对账 + 关键 marker 摘要打印。

用法（模块9 目录下）：
  python scripts/runB6Probe.py                 # real + synth 全跑
  python scripts/runB6Probe.py real            # 单跑
  python scripts/runB6Probe.py synth
"""
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE9 = os.path.dirname(HERE)
REPO_ROOT = os.path.dirname(os.path.dirname(MODULE9))
def _electron_bin():
    dist = os.path.join(REPO_ROOT, 'cherry-studio-v1.9', 'node_modules', 'electron', 'dist')
    if sys.platform == 'darwin':
        return os.path.join(dist, 'Electron.app', 'Contents', 'MacOS', 'Electron')
    return os.path.join(dist, 'electron.exe' if os.name == 'nt' else 'electron')


ELECTRON = _electron_bin()
PROBE_MAIN = os.path.join(HERE, 'electron', 'b6ProbeMain.cjs')
SANDBOX = os.path.join(REPO_ROOT, 'sandbox', 'f7_baseline_probe')
SYNTH_ROOT = os.path.join(SANDBOX, 'synth_tree')
GENTLE_REAL = os.path.join(SANDBOX, 'workdir_real')
GENTLE_SYNTH = os.path.join(SYNTH_ROOT, 'gentle_area')
STORM_DIR = os.path.join(SYNTH_ROOT, 'storm_area')
NOISE_DIR = os.path.join(SYNTH_ROOT, 'node_modules', 'pkg-a')
EVIDENCE_DIR = os.path.join(REPO_ROOT, 'evidence', 'tasks', 'f7_b6_20260912')

GENTLE_COUNT = 100
REAL_TIMEOUT_S = 900   # 稳态 300s + 挂载/温和帧/门控 + 余量
SYNTH_TIMEOUT_S = 900  # 风暴注入 ~40s + 消化 + 门控 + 余量

sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def reset_tree():
    """B-1 probe.js measureGentle/measureStorm 同形：温和树 100 文件预置、风暴区清空、噪声区预置。"""
    for d in (GENTLE_REAL, GENTLE_SYNTH):
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d, exist_ok=True)
        for i in range(GENTLE_COUNT):
            with open(os.path.join(d, f'g_{i}.txt'), 'w', encoding='utf-8') as f:
                f.write(f'init {i}')
    shutil.rmtree(STORM_DIR, ignore_errors=True)
    os.makedirs(STORM_DIR, exist_ok=True)
    shutil.rmtree(os.path.join(SYNTH_ROOT, 'node_modules'), ignore_errors=True)
    os.makedirs(NOISE_DIR, exist_ok=True)
    print(f'[B6-ORCH] 测量树就位：{GENTLE_REAL} / {GENTLE_SYNTH}（各 {GENTLE_COUNT} 文件）+ 风暴区已清空', flush=True)


def run_tree(tree, extra):
    out_jsonl = os.path.join(EVIDENCE_DIR, f'B6_{tree}.jsonl')
    log_path = os.path.join(EVIDENCE_DIR, f'B6_{tree}.console.log')
    # real 档被监视树 = 仓库根 d:\eureka_agent，而证据目录在其内——探针自身写 JSONL
    # 会变成「被监视树内的写入」，污染 M2/M3/M4（自注入）。故 real 档写树外临时路径，
    # 跑完回拷；synth 档被监视树 = synth_tree（在仓库内）而证据目录在仓库，同样在
    # synth_tree 之外 → 无自注入，直接写证据目录。
    probe_out = os.path.join(tempfile.gettempdir(), 'B6_real.jsonl') if tree == 'real' else out_jsonl
    for p in (probe_out, out_jsonl, log_path):  # 每档重跑先清空（JSONL 为追加写，防跨轮混杂）
        if os.path.exists(p):
            os.remove(p)
    env = dict(os.environ)
    env.pop('ELECTRON_RUN_AS_NODE', None)  # 必须以 Electron 主进程形态跑
    args = [ELECTRON, PROBE_MAIN, f'--tree={tree}', f'--out={probe_out}', f'--label=b6-{tree}']
    if tree == 'real':
        args.append('--steady=300')
    args.extend(extra)
    timeout = REAL_TIMEOUT_S if tree == 'real' else SYNTH_TIMEOUT_S
    print(f'[B6-ORCH] RUN tree={tree} out={out_jsonl}', flush=True)
    t0 = time.time()
    proc = subprocess.Popen(args, cwd=MODULE9, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding='utf-8', errors='replace', bufsize=1, creationflags=(0x08000000 if os.name == "nt" else 0),
                            start_new_session=(os.name != "nt"))
    with open(log_path, 'w', encoding='utf-8') as tee:
        tee.write(f'# tree={tree} args={args}\n# start={time.strftime("%Y-%m-%d %H:%M:%S")}\n')
        while True:
            line = proc.stdout.readline()
            if line:
                sys.stdout.write(line)
                sys.stdout.flush()
                tee.write(line)
                tee.flush()
            if proc.poll() is not None and not line:
                break
            if time.time() - t0 > timeout:
                print(f'[B6-ORCH][ERROR] tree={tree} 超 {timeout}s，终止进程树', flush=True)
                if os.name == 'nt':
                    subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True, creationflags=0x08000000)
                else:
                    # POSIX：start_new_session 建独立进程组 → 整组 SIGTERM → SIGKILL
                    try:
                        os.killpg(proc.pid, signal.SIGTERM)
                    except OSError:
                        proc.terminate()
                    try:
                        proc.wait(timeout=3)
                    except Exception:
                        try:
                            os.killpg(proc.pid, signal.SIGKILL)
                        except OSError:
                            proc.kill()
                        try:
                            proc.wait(timeout=3)
                        except Exception:
                            pass
                break
    code = proc.wait()
    if probe_out != out_jsonl and os.path.exists(probe_out):  # 树外产物回拷证据目录
        shutil.copyfile(probe_out, out_jsonl)
    print(f'[B6-ORCH] DONE tree={tree} exitCode={code} elapsed={round(time.time() - t0, 1)}s log={log_path}', flush=True)
    return code


def main():
    argv = sys.argv[1:]
    trees = [a for a in argv if not a.startswith('--')] or ['real', 'synth']
    extra = [a for a in argv if a.startswith('--')]  # 规模透传（冒烟/复跑用：--total= --uniq= --noise= --gentle=）
    if not os.path.isfile(ELECTRON):
        print(f'[B6-ORCH][FATAL] electron 不存在：{ELECTRON}')
        return 127
    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    reset_tree()
    results = {}
    for tree in trees:
        results[tree] = run_tree(tree, extra)
    print(f'[B6-ORCH] SUMMARY {results}', flush=True)
    return 0 if all(c == 0 for c in results.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
