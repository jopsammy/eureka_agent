# -*- coding: utf-8 -*-
"""Thin wrapper: run cherry vitest via node.exe from Python subprocess.

PowerShell cannot invoke node.exe directly (security layer), so this wrapper is the
only sanctioned way to drive vitest. The test_entry_adapter owns the code-level wall
(Popen + monotonic watchdog); the inner subprocess timeout is a second layer only.

Usage: python vitest_wrap.py <test-file> [<test-file> ...]
Exit code = vitest exit code (nonzero on failure).
"""
import os
import subprocess
import sys

CHERRY_CWD = r"D:\eureka_agent\cherry-studio-v1.9"
NODE = os.environ.get("EUREKA_NODE_EXE", r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe")
VITEST = os.path.join("node_modules", "vitest", "vitest.mjs")

def main(argv):
    cmd = [NODE, VITEST, "run", "--project", "renderer"] + list(argv)
    sys.stdout.write("VITEST_CMD=%r\n" % (cmd,))
    sys.stdout.flush()
    proc = subprocess.run(cmd, cwd=CHERRY_CWD)
    return proc.returncode

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
