# -*- coding: utf-8 -*-
"""T9-M / OB-24 typecheck:node 取证 runner（规避 PowerShell Out-File 吞多行错误块的假基线形态）。

用法:
  python f13_t9m_runner.py red      -> 修复前红基线三通道落盘 test_reports/f13_t9m_node_red.txt
  python f13_t9m_runner.py green    -> 修复后绿验证三通道落盘 test_reports/f13_t9m_node_green.txt
  python f13_t9m_runner.py cross tsc|tsgo -> 单通道交叉取证落盘 test_reports/f13_t9m_node_cross_<ch>.txt
"""
import os
import subprocess
import sys
import time

ROOT = r"d:\eureka_agent\cherry-studio-v1.9"
OUT_DIR = r"d:\eureka_agent\test_reports"


def _pnpm():
    for cand in ("pnpm.cmd", "pnpm"):
        from shutil import which
        p = which(cand)
        if p:
            return p
    raise SystemExit("pnpm not found on PATH")


def run_channel(name, args, fh):
    t0 = time.time()
    p = subprocess.run(
        [_pnpm()] + args,
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    dt = time.time() - t0
    out = p.stdout or ""
    err = p.stderr or ""
    n_err = sum(
        1
        for ln in out.splitlines()
        if ": error TS" in ln
    )
    fh.write(f"===== channel: {name} =====\n")
    fh.write(f"cmd: pnpm {' '.join(args)}\n")
    fh.write(f"exit: {p.returncode}\n")
    fh.write(f"elapsed: {dt:.1f}s\n")
    fh.write(f"error_line_count: {n_err}\n")
    fh.write("--- stdout ---\n")
    fh.write(out)
    if not out.endswith("\n"):
        fh.write("\n")
    fh.write("--- stderr ---\n")
    fh.write(err)
    if not err.endswith("\n"):
        fh.write("\n")
    fh.write("\n")
    fh.flush()
    return p.returncode, n_err


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "red"
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    if mode == "cross":
        ch = sys.argv[2]
        out_path = os.path.join(OUT_DIR, f"f13_t9m_node_cross_{ch}.txt")
        channels = [
            (ch, ["exec", ch, "--noEmit", "-p", "tsconfig.node.json",
                  "--composite", "false", "--incremental", "false", "--pretty", "false"]),
        ]
    elif mode == "green":
        out_path = os.path.join(OUT_DIR, "f13_t9m_node_green.txt")
        channels = [
            ("tsgo-full", ["exec", "tsgo", "--noEmit", "-p", "tsconfig.node.json",
                           "--composite", "false", "--incremental", "false", "--pretty", "false"]),
            ("tsc-full", ["exec", "tsc", "--noEmit", "-p", "tsconfig.node.json",
                          "--composite", "false", "--incremental", "false", "--pretty", "false"]),
            ("pnpm-script", ["run", "typecheck:node"]),
        ]
    else:
        out_path = os.path.join(OUT_DIR, "f13_t9m_node_red.txt")
        channels = [
            ("tsgo-full", ["exec", "tsgo", "--noEmit", "-p", "tsconfig.node.json",
                           "--composite", "false", "--incremental", "false", "--pretty", "false"]),
            ("tsc-full", ["exec", "tsc", "--noEmit", "-p", "tsconfig.node.json",
                          "--composite", "false", "--incremental", "false", "--pretty", "false"]),
            ("pnpm-script", ["run", "typecheck:node"]),
        ]
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(f"# T9-M typecheck:node {mode} baseline @ {stamp}\n")
        fh.write(f"# runner: {os.path.abspath(__file__)}\n\n")
        summary = []
        for name, args in channels:
            rc, n = run_channel(name, args, fh)
            summary.append((name, rc, n))
        fh.write("===== summary =====\n")
        for name, rc, n in summary:
            fh.write(f"{name}: exit={rc} errors={n}\n")
    for name, rc, n in summary:
        print(f"[{mode}] {name}: exit={rc} errors={n}")
    print(f"evidence: {out_path}")


if __name__ == "__main__":
    main()
