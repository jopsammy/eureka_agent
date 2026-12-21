# -*- coding: utf-8 -*-
"""已迁移（2026-11-20）：唯一正本 = .opencode/skills/mdlt-machinery/scripts/mdlt_runner.py。

本文件仅作**转发壳**，不承载逻辑；保留此路径只为既有证据（test_reports/f41/adoption/**）
可原样复跑。任何行为变更请改 skills 侧正本。
"""
import os
import runpy
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
_TARGET = os.path.join(_ROOT, ".opencode", "skills", "mdlt-machinery", "scripts", "mdlt_runner.py")

if not os.path.isfile(_TARGET):
    sys.stderr.write("BLOCKED(runner_canonical_missing): %s\n" % _TARGET)
    sys.exit(3)

runpy.run_path(_TARGET, run_name="__main__")
