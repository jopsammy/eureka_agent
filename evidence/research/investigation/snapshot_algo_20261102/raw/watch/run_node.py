"""Generic no-window node launcher (node must be invoked via Python subprocess on this host).

Usage: python run_node.py <script.js> [args...]
Env: NODE_DEADLINE_S (default 300), NODE_EXE (default node)
Writes child stdout/stderr to stdout, exit code propagated.
"""
import os
import subprocess
import sys

CREATE_NO_WINDOW = 0x08000000


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: run_node.py <script.js> [args...]", file=sys.stderr)
        return 2
    script = sys.argv[1]
    args = sys.argv[2:]
    node = os.environ.get("NODE_EXE", "node")
    deadline = float(os.environ.get("NODE_DEADLINE_S", "300"))
    cmd = [node, script] + args
    p = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        creationflags=CREATE_NO_WINDOW,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    try:
        out, err = p.communicate(timeout=deadline)
    except subprocess.TimeoutExpired:
        p.kill()
        out, err = p.communicate()
        sys.stdout.write(out or "")
        sys.stderr.write(err or "")
        print(f"[run_node] DEADLINE exceeded {deadline}s, child killed", file=sys.stderr)
        return 124
    sys.stdout.write(out or "")
    sys.stderr.write(err or "")
    return p.returncode if p.returncode is not None else 1


if __name__ == "__main__":
    sys.exit(main())
