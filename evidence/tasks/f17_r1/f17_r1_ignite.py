# -*- coding: utf-8 -*-
"""F17 R1 detached 点火器：LLM 会话死了批跑照跑（中断韧性核心）。

用法：python f17_r1_ignite.py [--rounds N] [--log NAME] A1 A2 B1 ...
- DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP：与本会话进程组脱钩，会话中断不波及。
- stdout/stderr → seq_<log>.log；pid → seq_<log>.pid；进度唯一接口 = STATUS.md（seq 锁追加）。
- --rounds N：经 E51B_ROUNDS 透传 run_arm（pilot 快验 = 1；正式批跑缺省 8）。
"""
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(r"d:\eureka_agent\test_reports\f17_r1")
STATUS_FILE = HERE / "STATUS.md"


def main():
    args = sys.argv[1:]
    rounds = None
    log_name = "batch"
    if args and args[0] == "--rounds":
        rounds = args[1]
        args = args[2:]
    if args and args[0] == "--log":
        log_name = args[1]
        args = args[2:]
    tags = args
    if not tags:
        print("usage: python f17_r1_ignite.py [--rounds N] [--log NAME] A1 A2 B1 ...")
        return 2
    env = dict(os.environ)
    if rounds:
        env["E51B_ROUNDS"] = str(rounds)
    logf = open(HERE / f"seq_{log_name}.log", "wb")
    p = subprocess.Popen(
        [sys.executable, str(HERE / "f17_r1_seq.py")] + tags,
        cwd=str(HERE), env=env, stdout=logf, stderr=subprocess.STDOUT,
        creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
        close_fds=True)
    (HERE / f"seq_{log_name}.pid").write_text(str(p.pid), encoding="utf-8")
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(STATUS_FILE, "a", encoding="utf-8") as f:
        f.write(f"- {ts} [ignite] detached 点火 pid={p.pid} tags={' '.join(tags)} "
                f"rounds={rounds or 8} log=seq_{log_name}.log\n")
    print(f"ignited pid={p.pid} tags={tags} rounds={rounds or 8} log=seq_{log_name}.log")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
