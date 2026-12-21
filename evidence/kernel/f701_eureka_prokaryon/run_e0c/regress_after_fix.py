"""E0c 修复后回归入口（F40 适配器可调用）：pytest 子集，代码级墙。"""
import os, subprocess, sys, time, threading
MOD = r"D:\eureka_agent\modules\模块i_EurekaProkaryon"
args = [sys.executable, "-m", "pytest", os.path.join(MOD,"session"), os.path.join(MOD,"aep"),
        os.path.join(MOD,"event"), os.path.join(MOD,"readmodel"), os.path.join(MOD,"compat"),
        "-q"]
t0 = time.monotonic()
def _kill():
    print("WALL_HIT", flush=True); os._exit(97)
timer = threading.Timer(170.0, _kill); timer.daemon=True; timer.start()
try:
    p = subprocess.run(args, cwd=r"D:\eureka_agent", timeout=160, capture_output=True, text=True)
    print(p.stdout[-4000:]); print(p.stderr[-2000:], file=sys.stderr)
    print("ELAPSED_S", round(time.monotonic()-t0,2))
    sys.exit(p.returncode)
except subprocess.TimeoutExpired:
    print("TIMEOUT", flush=True); os._exit(98)

