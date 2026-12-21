# -*- coding: utf-8 -*-
"""runB6GateEarly.py——M7 深挖：同一次 B6 运行内「挂载后即刻 vs 运行尾部」门控臂对照。

背景（人类裁决「先深挖为什么慢」）：m7_probe 的段分解已证伪 H1 冷连接 / H3 Electron 环境
（同代码在 Node 与 Electron 主进程下 52 并发均为 p50 24ms / p95 30ms；逐字复制 B6 门控臂
在干净进程里 p50 15.87ms / p95 21.71ms）。因此 B6 观察到的 50-77ms 只能来自**运行上下文**。
本运行器用 `--gateEarly=1` 让 B6 探针在「挂载退潮后即刻」与「运行尾部」各跑一次**同一门控臂**
（同进程、同代码、同桥参数），两次读数的差即上下文/进程状态的贡献。

不改动官方 B6 证据：产物落 m7_probe/（JSONL 先写树外临时路径再回拷，避免自注入 real 树）。
用法：python runB6GateEarly.py [--steady=300]
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
MODULE9 = os.path.join(REPO_ROOT, 'modules', '模块9_IDE监视宿主')
ELECTRON = os.path.join(REPO_ROOT, 'cherry-studio-v1.9', 'node_modules', 'electron', 'dist', 'electron.exe')
PROBE_MAIN = os.path.join(MODULE9, 'scripts', 'electron', 'b6ProbeMain.cjs')
OUT_JSONL = os.path.join(HERE, 'B6_real_gateearly.jsonl')
LOG = os.path.join(HERE, 'B6_real_gateearly.console.log')
PROBE_OUT = os.path.join(tempfile.gettempdir(), 'B6_real_ge.jsonl')

TIMEOUT_S = 900
sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def main():
    extra = [a for a in sys.argv[1:] if a.startswith('--')]
    if not os.path.isfile(ELECTRON):
        print(f'[M7-GE][FATAL] electron 不存在：{ELECTRON}')
        return 127
    for p in (OUT_JSONL, LOG, PROBE_OUT):
        if os.path.exists(p):
            os.remove(p)
    env = dict(os.environ)
    env.pop('ELECTRON_RUN_AS_NODE', None)
    args = [ELECTRON, PROBE_MAIN, '--tree=real', f'--out={PROBE_OUT}', '--label=b6-real-ge',
            '--steady=300', '--gateEarly=1'] + extra
    print(f'[M7-GE] RUN {" ".join(args)}', flush=True)
    t0 = time.time()
    proc = subprocess.Popen(args, cwd=MODULE9, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding='utf-8', errors='replace', bufsize=1)
    with open(LOG, 'w', encoding='utf-8') as tee:
        tee.write(f'# args={args}\n# start={time.strftime("%Y-%m-%d %H:%M:%S")}\n')
        while True:
            line = proc.stdout.readline()
            if line:
                sys.stdout.write(line)
                sys.stdout.flush()
                tee.write(line)
                tee.flush()
            if proc.poll() is not None and not line:
                break
            if time.time() - t0 > TIMEOUT_S:
                print(f'[M7-GE][ERROR] 超 {TIMEOUT_S}s，taskkill /T /F', flush=True)
                subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)
                break
    code = proc.wait()
    if os.path.exists(PROBE_OUT):
        shutil.copyfile(PROBE_OUT, OUT_JSONL)
    print(f'[M7-GE] DONE exitCode={code} elapsed={round(time.time() - t0, 1)}s jsonl={OUT_JSONL}', flush=True)
    return code


if __name__ == '__main__':
    sys.exit(main())
