# -*- coding: utf-8 -*-
"""runElectronProbes.py——G-6a 批次2 Electron 探针编排器（6a-5 asar 投毒族 + OV-1）。

职责（P-A2 安全层合规：electron.exe 经 Python subprocess 拉起，同 launcher.py 模式）：
- 构造投毒树（foo.asar 目录 + bogus.asar 非法归档文件，F7 现场同形；
  20260906_模块0_IDE面板watcher卡死主进程级联死亡.md RC-2）与 OV-1 干净合成树；
- 顺序跑 red → green → e2e 三模式，原文 tee 落盘 test_reports/f7_stress_20260912/asar/；
- green 模式marker 驱动注入：观测到 'SUB_ACTIVE'（订阅真实生效）后，由 Python
  侧改写 .asar 段路径（Python 无 asar 补丁——Electron 父进程写 .asar 段路径会被
  asar 化 fs 拦截，注入只能走无补丁侧）；
- 逐模式退出码对账，汇总打印 ORCHESTRATOR_SUMMARY。

用法（模块9 目录下）：
  python scripts/runElectronProbes.py            # 三模式全跑
  python scripts/runElectronProbes.py red        # 单跑某模式
"""
import os
import shutil
import signal
import subprocess
import sys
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
PROBE_MAIN = os.path.join(HERE, 'electron', 'probeMain.cjs')
EVIDENCE_DIR = os.path.join(REPO_ROOT, 'evidence', 'tasks', 'f7_stress_20260912', 'asar')
TREES_DIR = os.path.join(EVIDENCE_DIR, 'trees')
POISON_TREE = os.path.join(TREES_DIR, 'poison')
E2E_TREE = os.path.join(TREES_DIR, 'e2e_clean')

MODE_TIMEOUT_S = 200  # probeMain 全局兜底 180s + 进程收割余量

sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def build_poison_tree():
    """F7 现场同形投毒树：foo.asar 目录（vscode fixture 形态）+ bogus.asar 非法归档文件。"""
    shutil.rmtree(POISON_TREE, ignore_errors=True)
    os.makedirs(os.path.join(POISON_TREE, 'normal'), exist_ok=True)
    os.makedirs(os.path.join(POISON_TREE, 'foo.asar'), exist_ok=True)  # F7 现场 = 目录形态
    with open(os.path.join(POISON_TREE, 'foo.asar', 'inner.txt'), 'w', encoding='utf-8') as f:
        f.write('inside-asar-dir-v1')
    with open(os.path.join(POISON_TREE, 'bogus.asar'), 'w', encoding='utf-8') as f:
        f.write('not-a-valid-asar-archive')
    with open(os.path.join(POISON_TREE, 'normal', 'seed.txt'), 'w', encoding='utf-8') as f:
        f.write('seed')
    # 正向控制文件预创建（v1）——E2.1 电平触发：探针 seed 基线后改写 v2 才出帧
    for i in range(5):
        with open(os.path.join(POISON_TREE, 'normal', f'green_live_{i}.txt'), 'w', encoding='utf-8') as f:
            f.write(f'live-v1-{i}')
    print(f'[ORCH] 投毒树就位 {POISON_TREE}（foo.asar/ 目录 + bogus.asar 文件 + normal/×6）', flush=True)


def build_e2e_tree():
    shutil.rmtree(E2E_TREE, ignore_errors=True)
    os.makedirs(E2E_TREE, exist_ok=True)
    # 预创建 v1（探针 seed 基线后改写 v2 / 删除，E2.1 电平触发口径）
    with open(os.path.join(E2E_TREE, 'e2e_a.txt'), 'w', encoding='utf-8') as f:
        f.write('e2e-v1-a')
    with open(os.path.join(E2E_TREE, 'e2e_b.txt'), 'w', encoding='utf-8') as f:
        f.write('e2e-v1-b')
    print(f'[ORCH] OV-1 干净合成树就位 {E2E_TREE}', flush=True)


def inject_asar_churn():
    """green 模式运行期注入：改写 .asar 段路径（制造真实 .asar 事件流冲击防护面）。"""
    with open(os.path.join(POISON_TREE, 'foo.asar', 'inner.txt'), 'w', encoding='utf-8') as f:
        f.write('inside-asar-dir-v2-runtime-injected')
    with open(os.path.join(POISON_TREE, 'bogus.asar'), 'w', encoding='utf-8') as f:
        f.write('bogus-v2-runtime-injected')
    with open(os.path.join(POISON_TREE, 'foo.asar', 'inner_new.txt'), 'w', encoding='utf-8') as f:
        f.write('new-file-inside-asar-dir')
    print('[ORCH] .asar 段运行期注入完成（foo.asar/inner.txt 改写 + bogus.asar 改写 + foo.asar/inner_new.txt 新建）', flush=True)


def run_mode(mode, tree, log_name, on_marker=None):
    """拉起 electron 跑指定模式，tee 落盘；on_marker=(marker文本, 回调) 命中即触发一次。"""
    log_path = os.path.join(EVIDENCE_DIR, log_name)
    env = dict(os.environ)
    env.pop('ELECTRON_RUN_AS_NODE', None)  # 必须以 Electron 主进程形态跑（禁 as-node）
    cmd = [ELECTRON, PROBE_MAIN, f'--mode={mode}', f'--tree={tree}']
    print(f'[ORCH] RUN mode={mode} cmd={cmd[0]} ... --mode={mode}', flush=True)
    t0 = time.time()
    proc = subprocess.Popen(
        cmd, cwd=MODULE9, env=env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding='utf-8', errors='replace', bufsize=1,
        creationflags=(0x08000000 if os.name == "nt" else 0),
        start_new_session=(os.name != "nt"))
    marker_fired = False
    with open(log_path, 'w', encoding='utf-8') as tee:
        tee.write(f'# mode={mode} cmd={cmd}\n# start={time.strftime("%Y-%m-%d %H:%M:%S")}\n')
        while True:
            line = proc.stdout.readline()
            if line:
                sys.stdout.write(line)
                sys.stdout.flush()
                tee.write(line)
                tee.flush()
                if on_marker and not marker_fired and on_marker[0] in line:
                    marker_fired = True
                    on_marker[1]()
            if proc.poll() is not None and not line:
                break
            if time.time() - t0 > MODE_TIMEOUT_S:
                print(f'[ORCH][ERROR] mode={mode} 超 {MODE_TIMEOUT_S}s 未退出，终止进程树', flush=True)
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
    elapsed = round(time.time() - t0, 1)
    print(f'[ORCH] DONE mode={mode} exitCode={code} elapsed={elapsed}s log={log_path}', flush=True)
    return code


def main():
    modes = sys.argv[1:] or ['red', 'green', 'e2e']
    if not os.path.isfile(ELECTRON):
        print(f'[ORCH][FATAL] electron 不存在：{ELECTRON}')
        return 127
    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    build_poison_tree()
    build_e2e_tree()

    results = {}
    for mode in modes:
        if mode == 'red':
            results['red'] = run_mode('red', POISON_TREE, 'red_electron.log')
        elif mode == 'green':
            results['green'] = run_mode(
                'green', POISON_TREE, 'green_electron.log',
                on_marker=('SUB_ACTIVE', inject_asar_churn)
            )
        elif mode == 'e2e':
            results['e2e'] = run_mode('e2e', E2E_TREE, 'e2e_electron.log')
        else:
            print(f'[ORCH][ERROR] 未知模式 {mode}')
            results[mode] = 2
    print(f'[ORCH] ORCHESTRATOR_SUMMARY {results}', flush=True)
    return 0 if all(c == 0 for c in results.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
