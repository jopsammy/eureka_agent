#!/usr/bin/env python3
"""Compile EurekaBetaCleanup.exe with the system .NET Framework 4.x csc.exe (no network, no extra deps)."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CSC = r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
OUT = os.path.join(HERE, "EurekaBetaCleanup.exe")
SOURCES = [
    "Models.cs",
    "PathUtil.cs",
    "DeleteUtil.cs",
    "ShortcutUtil.cs",
    "RegistryUtil.cs",
    "ProcessUtil.cs",
    "Discovery.cs",
    "Program.cs",
]


def main():
    if not os.path.exists(CSC):
        print("csc.exe not found:", CSC, file=sys.stderr)
        return 2
    cmd = [CSC, "/nologo", "/codepage:65001", "/optimize+", "/target:exe", "/out:" + OUT]
    cmd += [os.path.join(HERE, s) for s in SOURCES]
    print("RUN:", subprocess.list2cmdline(cmd))
    rc = subprocess.call(cmd)
    if rc != 0:
        return rc
    size = os.path.getsize(OUT)
    with open(OUT, "rb") as f:
        magic = f.read(2)
    print("OUT:", OUT, "bytes=", size, "magic=", magic.hex())
    return 0 if magic == b"MZ" else 3


if __name__ == "__main__":
    raise SystemExit(main())
