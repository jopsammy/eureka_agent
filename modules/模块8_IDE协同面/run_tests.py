# -*- coding: utf-8 -*-
"""模块8 测试统一跑批入口（F21 收口整备批落地，2026-10-06）。

结构性修复：Windows 盘符大小写护栏。

背景（根因，详见 .trae/documents/20261006_模块8_组件测试基建修复.md）：
- Windows 文件系统盘符大小写不敏感，但 Node 模块缓存 key 大小写敏感；
- 若以小写盘符 cwd（d:\\eureka_agent\\...）启动 vitest，测试文件模块 URL
  （import.meta.url）继承小写，runner 加载的 react 与 react-dom 原生 require
  的 realpath 大写份分裂为两实例 → ReactCurrentDispatcher 分叉 →
  全部组件渲染测试炸 `Cannot read properties of null (reading 'useState')`；
- 大写盘符 cwd（D:\\eureka_agent\\...，Windows 真实形态）一切正常。

本入口的职责：无论调用方从何种大小写形态的路径进入，一律先 realpath
归一到文件系统真实形态再启动 vitest（结构性护栏，不依赖人工记忆）。
用法：python run_tests.py [vitest 额外参数...]（如 run / run -- <file>）
"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REAL = os.path.realpath(HERE)

if HERE != REAL:
    print(f"[run_tests] WARN: cwd 大小写未归一，已自动切换\n  in : {HERE}\n  out: {REAL}", file=sys.stderr)

NODE = shutil.which("node") or ("node.exe" if os.name == "nt" else "node")
VITEST = os.path.join(REAL, "node_modules", "vitest", "vitest.mjs")
ARGS = [NODE, VITEST] + (sys.argv[1:] if len(sys.argv) > 1 else ["run"])

r = subprocess.run(ARGS, cwd=REAL, creationflags=(0x08000000 if os.name == "nt" else 0))
sys.exit(r.returncode)
