# -*- coding: utf-8 -*-
"""b6a_case50_run.sh 生成 + 案50 杀核恢复注入脚本本体（由 f13_b6a_case50.py 调）。"""
import sys

RUN_SH = r"""#!/usr/bin/env bash
# B6A 案50：~20s 分步回合（每 2s 一 marker 追加 follow 文件）
F=d:/eureka_agent/sandbox/b6a_case50_follow.txt
: > "$F"
for i in $(seq 1 10); do
  echo "marker-$i $(date +%H:%M:%S)" >> "$F"
  sleep 2
done
echo "CASE50-RUN-ALL-STEPS-DONE" >> "$F"
"""


def main():
    with open(r"d:\eureka_agent\sandbox\b6a_case50_run.sh", "w", encoding="utf-8", newline="\n") as f:
        f.write(RUN_SH)
    print("written: sandbox/b6a_case50_run.sh")


if __name__ == "__main__":
    main()
