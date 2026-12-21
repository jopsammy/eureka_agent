# -*- coding: utf-8 -*-
"""Tier-1 ablation: Bun(TS host proxy) vs Rust  ->  idle RSS / cold start / ship size.
Isolated temp dir; no project assets touched. No external crates (offline-safe)."""
import os, sys, time, json, shutil, subprocess, statistics, ctypes

BASE = r"C:\Users\jopsa\AppData\Local\Temp\opencode\tui_ablation"
RUST = os.path.join(BASE, "rust_idle")
os.makedirs(os.path.join(RUST, "src"), exist_ok=True)

IDLE_JS = 'console.log("READY");\nsetTimeout(()=>{console.log("DONE");process.exit(0);},3000);\n'
MAIN_RS = ('use std::time::Duration;\nfn main(){\n'
           '    println!("READY");\n'
           '    std::thread::sleep(Duration::from_millis(3000));\n'
           '    println!("DONE");\n}\n')
CARGO = ('[package]\nname="rust_idle"\nversion="0.1.0"\nedition="2021"\n\n'
         '[profile.release]\nopt-level="s"\nstrip=true\npanic="abort"\n')

open(os.path.join(BASE, "idle.js"), "w", encoding="utf-8").write(IDLE_JS)
open(os.path.join(RUST, "src", "main.rs"), "w", encoding="utf-8").write(MAIN_RS)
open(os.path.join(RUST, "Cargo.toml"), "w", encoding="utf-8").write(CARGO)

NO_WIN = 0x08000000

def run(cmd, cwd=None, timeout=240):
    try:
        r = subprocess.run(cmd, cwd=cwd, timeout=timeout, capture_output=True,
                           encoding="utf-8", errors="replace", creationflags=NO_WIN)
        return r.returncode, (r.stdout or "")[-400:], (r.stderr or "")[-400:]
    except Exception as e:
        return -1, "", "%s: %s" % (type(e).__name__, e)

# ---- build rust (release, no deps) ----
rc, out, err = run(["cargo", "build", "--release"], cwd=RUST, timeout=240)
rustbin = os.path.join(RUST, "target", "release", "rust_idle.exe")
build_info = {"cargo_rc": rc, "cargo_err": err if rc != 0 else "", "rust_bin": rustbin, "rust_ok": os.path.exists(rustbin)}

# ---- bun compile (single-file artifact) ----
bunc = os.path.join(BASE, "bun_idle.exe")
rc2, o2, e2 = run(["bun", "build", "--compile", os.path.join(BASE, "idle.js"), "--outfile", bunc], cwd=BASE, timeout=180)
build_info.update({"bun_build_rc": rc2, "bun_build_err": e2 if rc2 != 0 else "", "bun_compiled": bunc, "bun_compiled_ok": os.path.exists(bunc)})

# ---- RSS via psapi ----
class PMC(ctypes.Structure):
    _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong),
                ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
_psapi = ctypes.WinDLL("psapi.dll"); _k32 = ctypes.WinDLL("kernel32.dll")
def rss_mb(pid):
    h = _k32.OpenProcess(0x0400 | 0x0010, False, pid)
    if not h: return None
    pmc = PMC(); pmc.cb = ctypes.sizeof(pmc)
    ok = _psapi.GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb)
    _k32.CloseHandle(h)
    return pmc.WorkingSetSize / 1048576.0 if ok else None

def bench(name, cmd, n=5, ready_to=20):
    rts, rsss = [], []
    for _ in range(n):
        t0 = time.perf_counter()
        try:
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 encoding="utf-8", errors="replace", creationflags=NO_WIN)
        except Exception:
            return {"name": name, "error": "spawn_failed"}
        ready = None
        while time.perf_counter() - t0 < ready_to:
            line = p.stdout.readline()
            if not line: break
            if line.strip() == "READY":
                ready = time.perf_counter() - t0; break
        time.sleep(1.2)
        r = rss_mb(p.pid)
        try: p.wait(timeout=15)
        except Exception: p.kill()
        if ready is not None: rts.append(ready)
        if r is not None: rsss.append(r)
        time.sleep(0.15)
    return {"name": name,
            "ready_ms_med": round(statistics.median(rts) * 1000, 1) if rts else None,
            "rss_mb_med": round(statistics.median(rsss), 1) if rsss else None,
            "n": len(rts)}

bun_exe = shutil.which("bun"); node_exe = shutil.which("node")
res = []
if bun_exe: res.append(bench("bun-run", [bun_exe, os.path.join(BASE, "idle.js")]))
if node_exe: res.append(bench("node-run", [node_exe, os.path.join(BASE, "idle.js")]))
if build_info["rust_ok"]: res.append(bench("rust-bin", [rustbin]))
if build_info.get("bun_compiled_ok"): res.append(bench("bun-compiled", [bunc]))

def size_mb(p): return round(os.path.getsize(p) / 1048576.0, 1) if os.path.exists(p) else None
report = {
    "machine": {"cpu": os.cpu_count()},
    "build": build_info,
    "sizes_mb": {"rust_exe": size_mb(rustbin) if build_info["rust_ok"] else None,
                 "bun_compiled_exe": size_mb(bunc) if build_info.get("bun_compiled_ok") else None},
    "bench": res,
}
print(json.dumps(report, ensure_ascii=False, indent=2))
