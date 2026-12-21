"""调试：生成 prewarm-only 事件文件 -> 启动 startup_ui 窗口 -> 枚举可见窗口(标题/类) -> 关闭。"""
import ctypes
import glob
import json
import os
import subprocess
import sys
import time
from ctypes import wintypes

ROOT = r"D:\eureka_agent"
RUN = os.path.join(ROOT, "test_reports", "f43", "p5b", "runs", "p5b-ui5", "runtime")
out = os.path.join(ROOT, "test_reports", "f43", "p5b", "debug_windows.txt")
NO_WINDOW = 0x08000000

# 1) 造 prewarm-only 文件（seq<=9）
src = None
for p in glob.glob(os.path.join(RUN, "*.jsonl")):
    lines = [l for l in open(p, encoding="utf-8", errors="replace") if l.strip()]
    if any('"prewarm_started"' in l for l in lines):
        src = (p, lines)
        break
if not src:
    print("no main runtime file")
    sys.exit(2)
kept = []
for l in src[1]:
    try:
        e = json.loads(l)
    except Exception:
        continue
    if isinstance(e.get("seq"), int) and e["seq"] <= 9:
        kept.append(l if l.endswith("\n") else l + "\n")
prewarm_only = os.path.join(RUN, "prewarm_only.jsonl")
open(prewarm_only, "w", encoding="utf-8").writelines(kept)

# 2) 启动 startup_ui
run_py = os.path.join(ROOT, "modules", "模块0_核适配层", "startup_ui", "run.py")
pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
exe = pyw if os.path.exists(pyw) else sys.executable
p = subprocess.Popen([exe, run_py, "--tag", "p5b-debug", "--events", prewarm_only,
                      "--always-on-top", "--no-single-instance"], cwd=ROOT, creationflags=NO_WINDOW)
time.sleep(3.0)

# 3) 枚举
user32 = ctypes.windll.user32


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long), ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


hits = []


@ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
def _enum(hwnd, _lp):
    if not user32.IsWindowVisible(hwnd):
        return True
    cbuf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, cbuf, 256)
    n = user32.GetWindowTextLengthW(hwnd)
    tbuf = ctypes.create_unicode_buffer(n + 1) if n else None
    title = ""
    if tbuf is not None:
        user32.GetWindowTextW(hwnd, tbuf, n + 1)
        title = tbuf.value
    if title:
        rc = RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rc))
        hits.append({"class": cbuf.value, "title": title, "rect": [rc.left, rc.top, rc.right, rc.bottom], "pid": p.pid})
    return True


user32.EnumWindows(_enum, 0)
with open(out, "w", encoding="utf-8") as fh:
    fh.write("pid=%s\n" % p.pid)
    for h in hits:
        fh.write(json.dumps(h, ensure_ascii=False) + "\n")
print("wrote", out, "windows", len(hits))

try:
    subprocess.run(["taskkill", "/F", "/PID", str(p.pid)], capture_output=True, creationflags=NO_WINDOW)
except Exception:
    pass
