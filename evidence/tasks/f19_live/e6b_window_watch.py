# -*- coding: utf-8 -*-
"""e6b · B5 窗口守望——等 F17 实例替换（9333 owner 变更）→ 页面就绪 → 立即发射主探针。"""
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
import urllib.request


def owner_9333():
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "(Get-NetTCPConnection -State Listen -LocalPort 9333 -ErrorAction SilentlyContinue "
                        "| Select-Object -ExpandProperty OwningProcess -Unique) -join ','"],
                       capture_output=True, timeout=15)
    return (r.stdout or b"").decode("gbk", "replace").strip()


def page_textarea_ready():
    try:
        import json as _j
        with urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=4) as r:
            pages = _j.loads(r.read())
        tgt = next((p for p in pages if "5173" in (p.get("url") or "")), None)
        return bool(tgt)
    except Exception:  # noqa: BLE001
        return False


base = owner_9333()
print(f"[watch] baseline 9333 owner = {base!r} @ {time.strftime('%H:%M:%S')}", flush=True)
t0 = time.time()
seen_gap = False
while time.time() - t0 < 900:
    cur = owner_9333()
    if cur != base:
        print(f"[watch] owner changed {base!r} -> {cur!r} @ {time.strftime('%H:%M:%S')}", flush=True)
        seen_gap = True
        break
    time.sleep(4)

if not seen_gap:
    print("[watch] TIMEOUT no instance swap in 900s", flush=True)
    raise SystemExit(2)

# 等页面目标可达（boot 完成粗判：/json 里有 5173 页 + 再给 app 8s）
t1 = time.time()
while time.time() - t1 < 120:
    if page_textarea_ready():
        break
    time.sleep(3)
time.sleep(8)
print(f"[watch] page target ready @ {time.strftime('%H:%M:%S')}；launching main probe", flush=True)
p = subprocess.run([sys.executable, "-X", "utf8", "e6b_b5_live_rounds.py"],
                   cwd=sys.path[0] if sys.path[0] else ".", timeout=780)
print(f"[watch] probe exit={p.returncode} @ {time.strftime('%H:%M:%S')}", flush=True)
