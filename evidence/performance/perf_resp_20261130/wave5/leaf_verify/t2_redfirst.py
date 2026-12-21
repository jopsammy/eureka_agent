"""Leaf independent red-first recompute (guaranteed restore).

GREEN on current fixed code -> swap in old .bak -> RED on old code -> restore -> GREEN confirm.
Uses the same python->pnpm mechanism as run_v7d_browser.py, but writes logs to leaf_verify.
try/finally guarantees the fixed file is restored even on failure.

Writes ONLY to leaf_verify (+ temporary swap of the target source file, authorized by task).
"""
import subprocess, sys, os, shutil, time, hashlib
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
CHERRY = Path(r"D:\eureka_agent\cherry-studio-v1.9")
TARGET = CHERRY / r"src\renderer\src\pages\home\Messages\Blocks\ThinkingBlock.tsx"
OLDSNAP = HERE.parent / "_snapshot" / "ThinkingBlock.tsx.bak"
MY_BACKUP = HERE / "_fixed_ThinkingBlock.leaf_verify.bak"
DEADLINE = 280  # seconds per run

def md5(p):
    return hashlib.md5(Path(p).read_bytes()).hexdigest()

def contains(p, needle):
    return needle in Path(p).read_text(encoding="utf-8")

def run_vitest(label):
    cmd = ["pnpm.cmd", "exec", "vitest", "run", "--project", "renderer-browser", "ThinkingBlock.nearEmpty"]
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=str(CHERRY), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=DEADLINE)
    dt = time.time() - t0
    log = HERE / f"t2_vitest_{label}.log"
    with log.open("w", encoding="utf-8") as f:
        f.write(f"# label={label} @ {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"# cmd: {' '.join(cmd)}\n# cwd: {CHERRY}\n# exit={proc.returncode} elapsed={dt:.1f}s\n\n")
        f.write(proc.stdout or "")
        if proc.stderr:
            f.write("\n# ---- stderr ----\n" + proc.stderr)
    print(f"[{label}] exit={proc.returncode} elapsed={dt:.1f}s -> {log}")
    # extract failed test names + summary lines
    out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    for line in out.splitlines():
        s = line.strip()
        if any(k in s for k in ("FAIL", "✓", "×", "Tests ", "Test Files", "passed", "failed")):
            if s:
                safe = s.encode("ascii", "replace").decode()
                print("   |", safe[:180])
    return proc.returncode, out

def main():
    if not TARGET.exists():
        print("TARGET missing"); return 2
    if not OLDSNAP.exists():
        print("oldsnap missing"); return 2

    if "&& !isThinking" not in Path(TARGET).read_text(encoding="utf-8"):
        print("PRE: current target does NOT contain '&& !isThinking' -- refusing (not fixed?)"); return 2
    shutil.copy2(TARGET, MY_BACKUP)
    backup_md5 = md5(MY_BACKUP)
    print(f"PRE: backed up fixed target -> {MY_BACKUP} md5={backup_md5}")
    print(f"OLD snap md5={md5(OLDSNAP)}")

    results = {}
    restore_ok = False
    try:
        # 1) GREEN on fixed
        rc_green1, _ = run_vitest("green_fixed")
        results["green_fixed_rc"] = rc_green1

        # 2) swap to OLD
        shutil.copy2(OLDSNAP, TARGET)
        old_md5 = md5(TARGET)
        assert old_md5 == md5(OLDSNAP), "swap md5 mismatch"
        assert "&& !isThinking" not in Path(TARGET).read_text(encoding="utf-8"), "swap did not remove fixed guard"
        print(f"SWAPPED to OLD md5={old_md5} (guard removed)")

        # 3) RED on old
        rc_red, red_out = run_vitest("red_old")
        results["red_old_rc"] = rc_red
        results["red_failed_lines"] = [l.strip() for l in red_out.splitlines()
                                       if ("×" in l or "FAIL" in l) and l.strip()][:20]
    finally:
        # 4) restore fixed (mandatory)
        shutil.copy2(MY_BACKUP, TARGET)
        now_md5 = md5(TARGET)
        restore_ok = (now_md5 == backup_md5) and contains(TARGET, "&& !isThinking")
        print(f"RESTORED fixed target md5={now_md5} (expected {backup_md5}) restore_ok={restore_ok}")

    # 5) GREEN confirm on restored fixed
    if restore_ok:
        rc_green2, _ = run_vitest("green_restored")
        results["green_restored_rc"] = rc_green2
    else:
        results["green_restored_rc"] = None

    print("\n=== RED-FIRST SUMMARY ===")
    for k, v in results.items():
        print(f"  {k}: {v}")
    print("  restore_ok:", restore_ok)
    # success = green rc0 + red rc!=0 + restore_ok + green restored rc0
    ok = (results.get("green_fixed_rc") == 0 and results.get("red_old_rc") != 0
          and restore_ok and results.get("green_restored_rc") == 0)
    print("  VERDICT:", "PASS" if ok else "FAIL/CHECK")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
