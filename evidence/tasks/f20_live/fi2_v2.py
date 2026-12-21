# -*- coding: utf-8 -*-
"""F20 R1 FI-2 v2 微测：真 ses_ id 走桥中断路径 + 桥不可达 unknown-可重试语义。
v3 教训：fake id 在 S3 解析层即被拦（fail-close，FI-1 已另判），根本不达桥——
本测用真实核 id（ses_ 前缀直通解析）专测 S3→S5 桥路径的不可达语义。
判据（红先证两跑）：
  RED  = 反事实「桥死时 ok==true」——期望 AssertionError（实际应 ok=false）
  GREEN= 复桥后同 id interrupt ok==true（未被毒化/短路）——期望通过
产物：test_reports/f20_live/r1/fi2_v2.json
"""
import asyncio, json, os, subprocess, sys, time
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "f16_live", "pw_probe"))
sys.path.insert(0, os.path.join(HERE, "..", "f16_live"))
from pw_e2lib import ev, log, prepare  # noqa: E402
from pw_lib import pw_connect  # noqa: E402
import urllib.request

CORE = "http://127.0.0.1:4096"
BRG = "http://127.0.0.1:8770"
BRIDGE_SIDECAR = r"D:\eureka_agent\modules\模块0_核适配层\data\logs\bridge_instance.json"
OUT = os.path.join(HERE, "r1")
# 装置无窗（E1）：spawn 一律带 CREATE_NO_WINDOW（禁可见 console 窗）。
NO_WINDOW = 0x08000000
DETACHED_NO_WINDOW = 0x00000008 | 0x00000200 | 0x08000000
REC = {"entry": "FI-2 v2 真id桥路径", "ts": time.strftime("%Y-%m-%d %H:%M:%S")}

def http_json(method, url, body=None, timeout=8):
    import urllib.error
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        raw = r.read().decode("utf-8", errors="replace")
        return r.status, (json.loads(raw) if raw.strip() else None)
    except Exception as e:
        return -1, {"_err": f"{type(e).__name__}: {e}"[:150]}

def save():
    p = os.path.join(OUT, "fi2_v2.json")
    json.dump(REC, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    log(f"[evidence] {p}")

async def main():
    # 目标 id：v3 主会话（真实存在；已 abort→idle，interrupt 应 200 收口）
    target = "ses_ef3d0a6a1ffewXBa7Y4eSuWBrD"
    parent = "session_1791205786247_zug2cxon8"
    REC["target"] = target
    code, _ = http_json("GET", f"{CORE}/session", timeout=8)
    REC["core_ok"] = code == 200

    sidecar = json.load(open(BRIDGE_SIDECAR, encoding="utf-8"))
    bpid = sidecar.get("pid")
    REC["sidecar"] = sidecar
    if not bpid:
        REC["verdict"] = "当前不可判定：sidecar 无 pid"
        save(); return

    async with pw_connect() as w:
        page = w.page
        st = await prepare(page, require_target_session=False)
        REC["prepare_ok"] = st.get("ok")
        if not st.get("ok"):
            REC["verdict"] = f"当前不可判定：前置失败 {st.get('reason')}"
            save(); return
        # 环境探针：页面可执行 IPC
        REC["probe_api"] = await ev(page, "typeof window.api?.agentSessionStream?.interruptGovernanceChild", timeout_ms=15000)

        # ---- 注入：杀桥 ----
        subprocess.run(["taskkill", "/PID", str(bpid), "/F"], capture_output=True, timeout=20, creationflags=NO_WINDOW)
        t_d = time.monotonic()
        down = False
        while time.monotonic() - t_d < 15:
            c, _ = http_json("GET", f"{BRG}/healthz", timeout=3)
            if c == -1:
                down = True
                break
            await asyncio.sleep(1)
        REC["bridge_down"] = down
        if not down:
            REC["verdict"] = "当前不可判定：杀桥未生效"
            save(); return

        r1 = await ev(page, f"window.api.agentSessionStream.interruptGovernanceChild({json.dumps(target)}, {json.dumps(parent)})", timeout_ms=60000)
        r2 = await ev(page, f"window.api.agentSessionStream.interruptGovernanceChild({json.dumps(target)}, {json.dumps(parent)})", timeout_ms=60000)
        REC["bridge_down_r1"] = r1
        REC["bridge_down_r2"] = r2

        # ---- 复桥（分离式，日志落 r1 目录） ----
        restart_log = os.path.join(OUT, "fi2v2_bridge_restart.log")
        proc = subprocess.Popen(
            [r"D:\miniconda3\python.exe", "-m", "模块0_核适配层.u0_http_bridge"],
            cwd=r"D:\eureka_agent\modules", env={**os.environ, "PYTHONPATH": r"D:\eureka_agent\modules"},
            stdout=open(restart_log, "ab"), stderr=subprocess.STDOUT,
            creationflags=DETACHED_NO_WINDOW)  # DETACHED | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW
        t_r = time.monotonic()
        healthy = False
        while time.monotonic() - t_r < 45:
            c, body = http_json("GET", f"{BRG}/healthz", timeout=4)
            if c == 200:
                healthy = True
                REC["restart_healthz"] = body
                break
            await asyncio.sleep(2)
        REC["bridge_restored"] = healthy
        if healthy:
            r3 = await ev(page, f"window.api.agentSessionStream.interruptGovernanceChild({json.dumps(target)}, {json.dumps(parent)})", timeout_ms=60000)
            REC["restored_r3"] = r3
        else:
            r3 = None

        # ---- I8 两跑 ----
        try:
            if r1 and r1.get("ok") is True:
                pass  # 反事实未触发
                raise AssertionError("counterfactual-not-firing")
            red = {"pass": True, "note": f"桥死时 ok={r1.get('ok') if r1 else None}（反事实 ok==true 被证伪 → 判据有区分力）"}
        except AssertionError:
            red = {"pass": False, "note": "桥死时 ok==true —— 反事实未触发，判据无区分力"}
        if healthy and r3 and r3.get("ok") is True:
            green = {"pass": True, "note": "复桥后同 id interrupt ok=true —— 未被毒化/短路（unknown 可重试语义成立）"}
        else:
            green = {"pass": False, "note": f"复桥后 r3={r3} —— 可重试语义不成立或桥未复"}
        REC["i8"] = {"red": red, "green": green, "criterion_valid": red["pass"] and green["pass"]}
        if REC["i8"]["criterion_valid"]:
            REC["verdict"] = (f"绿：桥不可达时 interrupt ok=false（不假成功），复桥后同 id 重发 ok=true"
                              f"（无 isTerminal 毒化；r1={json.dumps(r1)} r3={json.dumps(r3)}）")
        else:
            REC["verdict"] = f"当前不可判定：I8 不过 red={red} green={green}"
        save()

asyncio.run(main())
