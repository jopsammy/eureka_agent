# -*- coding: utf-8 -*-
"""F20 R1 残余轮 —— 渲染层 React 树崩溃（2026-10-05 ~15:27 起，证据 probe_ui_*.json）
下的可执行故障注入：FI-5（纯核 API 树级递归）→ FI-1（id 错配透传，经 preload
window.api IPC，不依赖 React）→ FI-2（桥不可达 → unknown 可重试；杀桥+重启桥）。

被阻塞（当前不可判定，I7 观测动作无法发生）：主场景（多 subagent 并发 + 真实点击
暂停）、FI-3、FI-4、S1/S2 真实点击路径——DOM 锚点不存在（root 未挂载）。

纪律：不改产品代码；opencode/** 只读；红先证两跑制（I8）；核端真值独立采集
（HTTP 200 不算证据）；窗口常量标定依据见各段注释（协调器轮询 10×200ms /
桥内轮询 10×0.2s / 核 cancel 同步生效，采样间隔 2s，8s=4 样本）。
"""
from __future__ import annotations

import asyncio
import glob
import json
import os
import random
import string
import subprocess
import sys
import time
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "f16_live", "pw_probe"))
sys.path.insert(0, os.path.join(HERE, "..", "f16_live"))

from pw_e2lib import cdp_lock, ev, log  # noqa: E402
from pw_lib import pw_connect  # noqa: E402

CORE = "http://127.0.0.1:4096"
BRG = "http://127.0.0.1:8770"
OUT = os.path.join(HERE, "r1")
LOG_DIR = os.path.expandvars(r"%APPDATA%\cherrystudioDev\logs")
BRIDGE_LOG = r"D:\eureka_agent\modules\模块0_核适配层\data\logs\bridge.log"
LEDGER = r"D:\eureka_agent\modules\模块3_控制面闸门\data\submission_events.jsonl"
BRIDGE_SIDECAR = r"D:\eureka_agent\modules\模块0_核适配层\data\logs\bridge_instance.json"
ACTOR_CHERRY_ID = "session_1791188904948_utlb11wqd"  # 新近真实 Cherry id（guard 对未登记 target 跳过求值，actor 仅作形态占位）

# 装置无窗（E1）：spawn 一律带 CREATE_NO_WINDOW（禁可见 console 窗）。
NO_WINDOW = 0x08000000
DETACHED_NO_WINDOW = 0x00000008 | 0x00000200 | 0x08000000

os.makedirs(OUT, exist_ok=True)
REC = {"entry": "F20 R1 残余 FI（渲染层崩溃下可执行部分）", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
       "i7": {}, "phases": {}, "verdicts": {}, "notes": []}


def save(name, obj):
    p = os.path.join(OUT, f"{name}.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, default=str)
    log(f"[evidence] {p}")
    return p


def rnd6():
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=6))


def http_json(method, url, body=None, timeout=15):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        raw = r.read().decode("utf-8", errors="replace")
        return r.status, (json.loads(raw) if raw.strip() else None)
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"_raw": raw[:300]}
    except Exception as e:
        return -1, {"_err": f"{type(e).__name__}: {e}"[:200]}


def core_status():
    code, body = http_json("GET", f"{CORE}/session/status", timeout=10)
    return body if code == 200 and isinstance(body, dict) else {}


def latest_main_log():
    files = glob.glob(os.path.join(LOG_DIR, "app.*.log"))
    return max(files, key=os.path.getmtime) if files else None


def read_delta(path, size):
    if not path or not os.path.exists(path):
        return []
    with open(path, "rb") as f:
        f.seek(size)
        return [l for l in f.read().decode("utf-8", errors="replace").splitlines() if l.strip()]


def main_log_json_lines(path, size):
    lines = read_delta(path, size)
    out = []
    for l in lines:
        try:
            j = json.loads(l)
            if isinstance(j, dict) and j.get("message"):
                out.append(j)
        except Exception:
            continue
    return out


def p_lines(jlines, prefix):
    return [j for j in jlines if str(j.get("message", "")).startswith(prefix)]


def file_size(p):
    return os.path.getsize(p) if p and os.path.exists(p) else 0


def red_first(name, red_fn, green_fn):
    try:
        red_fn()
        red = {"pass": False, "note": "反事实断言未抛 AssertionError —— 判据恒真/无区分力"}
    except AssertionError as e:
        red = {"pass": True, "got": str(e)[:200]}
    except Exception as e:
        red = {"pass": False, "note": f"反事实跑自身异常 {type(e).__name__}: {e}"[:200]}
    try:
        green_fn()
        green = {"pass": True}
    except AssertionError as e:
        green = {"pass": False, "got": str(e)[:200]}
    except Exception as e:
        green = {"pass": False, "note": f"正向跑自身异常 {type(e).__name__}: {e}"[:200]}
    ok = bool(red["pass"] and green["pass"])
    rec = {"name": name, "red": red, "green": green, "criterion_valid": ok}
    REC["i7"].setdefault("red_first", []).append(rec)
    log(f"[I8] {name}: red={'PASS' if red['pass'] else 'FAIL'} green={'PASS' if green['pass'] else 'FAIL'} -> {'判据有效' if ok else '当前不可判定'}")
    return ok


async def fi5():
    """FI-5 树级递归：核 API 建 父P→子C→孙G，prompt 使 C/G busy，abort P，观测 C/G。"""
    fi = {}
    _, p_body = http_json("POST", f"{CORE}/session", {})
    P = (p_body or {}).get("id")
    _, c_body = http_json("POST", f"{CORE}/session", {"parentID": P})
    C = (c_body or {}).get("id")
    _, g_body = http_json("POST", f"{CORE}/session", {"parentID": C})
    G = (g_body or {}).get("id")
    fi["tree"] = {"P": P, "C": C, "G": G,
                  "C_parent": (c_body or {}).get("parentID"), "G_parent": (g_body or {}).get("parentID")}
    mk = rnd6()
    for sid in (C, G):
        code, _ = http_json("POST", f"{CORE}/session/{sid}/prompt_async",
                            {"parts": [{"type": "text", "text":
                                        f"逐行输出从 1 到 3000 的整数，每行一个数字，不得省略不要停；"
                                        f"全部输出后最后一行单独回复 F20R1T-{mk}"}]}, timeout=20)
        fi.setdefault("prompt_async_http", {})[sid] = code
    # 等 C/G 同时 busy（窗口 60s：实测 prompt_async→busy <2s，见 16:2x 预探针，×30 余量）
    t_w = time.monotonic()
    while time.monotonic() - t_w < 60:
        sb = core_status()
        if (sb.get(C) or {}).get("type") == "busy" and (sb.get(G) or {}).get("type") == "busy":
            break
        await asyncio.sleep(2)
    fi["busy_before_abort"] = {x: (core_status().get(x) or {}).get("type") for x in (P, C, G)}
    code_abort, body_abort = http_json("POST", f"{CORE}/session/{P}/abort", {}, timeout=15)
    fi["abort_P"] = {"http": code_abort, "body": body_abort}
    # 停后观测窗 8s（4 采样；核 cancel 同步生效，若存在树级传播应在此窗内可见）
    timeline = []
    t_o = time.monotonic()
    while time.monotonic() - t_o < 8:
        stt = core_status()
        timeline.append({"dt": round(time.monotonic() - t_o, 1),
                         **{x: (stt.get(x) or {}).get("type") for x in (P, C, G)}})
        await asyncio.sleep(2)
    fi["timeline"] = timeline
    fi["busy_after_abort"] = timeline[-1] if timeline else {}

    def _red():
        # 反事实：断言「abort P 后 C/G 均已停（树级递归存在）」——实测仍 busy 时必须抛
        aft = fi["busy_after_abort"]
        if aft.get(C) == "busy" or aft.get(G) == "busy":
            raise AssertionError(f"反事实被推翻：C/G 仍 busy（{aft}）")
    def _green():
        # 正向：场景成立（abort 前 C/G 同时 busy）且注入发生（abort P http 2xx）
        bef = fi["busy_before_abort"]
        if not (bef.get(C) == "busy" and bef.get(G) == "busy"):
            raise AssertionError(f"abort 前 C/G 未同时 busy（场景未成立）：{bef}")
        if code_abort != 200:
            raise AssertionError(f"abort P 未达核（http {code_abort}）")
    fi["i8_valid"] = red_first("FI5-tree-recursion", _red, _green)
    # cleanup：掐断 C/G（探针卫生）
    fi["cleanup"] = {}
    for sid in (C, G):
        c1, _ = http_json("POST", f"{CORE}/session/{sid}/abort", {}, timeout=15)
        fi["cleanup"][sid] = c1
    REC["phases"]["fi5"] = fi
    bef, aft = fi["busy_before_abort"], fi["busy_after_abort"]
    scenario_ok = bef.get(C) == "busy" and bef.get(G) == "busy" and code_abort == 200
    if not scenario_ok:
        REC["verdicts"]["FI-5"] = f"当前不可判定：场景未成立（before={bef} abort_http={code_abort}）"
    elif aft.get(C) == "busy" or aft.get(G) == "busy":
        REC["verdicts"]["FI-5"] = (f"红：abort 父 P（http {code_abort}）后 8s 窗内 子 C={aft.get(C)} 孙 G={aft.get(G)}"
                                   f"——内核单 session abort 无树级递归（P5：宿主补偿或显式登记）"
                                   f"；I8 判据有效={fi['i8_valid']}")
    else:
        REC["verdicts"]["FI-5"] = (f"绿：abort 父后子/孙均非 busy（{aft}）——与 spec 推定不符，需复核"
                                   f"；I8 判据红侧={'成立' if fi['i8_valid'] else '不成立（产品方向与推定相反）'}")


async def fi1(page):
    """FI-1 id 错配透传：未注册 Cherry id 经 window.api IPC 注入（React 死但 preload 活）。"""
    fi = {}
    base = {"main": latest_main_log(), "main_size": file_size(latest_main_log()),
            "bridge_size": file_size(BRIDGE_LOG)}
    fake_id = f"session_f20r1_fake_{rnd6().lower()}"
    fi["fake_id"] = fake_id
    fi["api_surface"] = await ev(page, "Object.keys(window.api && window.api.agentSessionStream || {})")
    res1 = await ev(page,
                    f"window.api.agentSessionStream.interruptGovernanceChild({json.dumps(fake_id)}, {json.dumps(ACTOR_CHERRY_ID)})",
                    timeout_ms=90000)
    await asyncio.sleep(2)
    jl = main_log_json_lines(base["main"], base["main_size"])
    fi["ipc_result"] = res1
    fi["p1_requested"] = [j for j in p_lines(jl, "P1 governance child interrupt IPC requested") if fake_id in json.dumps(j)]
    fi["p1_completed"] = [j for j in p_lines(jl, "P1 governance child interrupt IPC completed") if fake_id in json.dumps(j)]
    fi["unresolved_p0_3_s1"] = [j for j in p_lines(jl, "P0-3-S1") if fake_id in json.dumps(j)]
    fi["p2_invoked"] = [j for j in p_lines(jl, "P2 stopGovernanceChild invoked") if fake_id in json.dumps(j)]
    fi["p3_bridge"] = [j for j in p_lines(jl, "P3 interruptGovernanceChildConfirmed") if fake_id in json.dumps(j)]
    fi["guard_skip"] = [j for j in jl if "§5.5" in str(j.get("message", "")) and fake_id in json.dumps(j)]
    fi["bridge_delta"] = [l for l in read_delta(BRIDGE_LOG, base["bridge_size"]) if fake_id in l or "interrupt" in l][-20:]
    fi["kernel_ghost_status"] = core_status().get(fake_id)

    def _red():
        # 反事实：断言「无透传证据」——实测透传在场时必须抛
        if fi["unresolved_p0_3_s1"] and fi["p2_invoked"]:
            raise AssertionError("反事实被推翻：P0-3-S1 与 P2 透传证据均在场")
    def _green():
        # 正向：注入确实发生（P1 requested 落盘 = IPC 到达主进程）
        if not fi["p1_requested"]:
            raise AssertionError("P1 requested 缺失——注入未达主进程（器械未发生）")
    fi["i8_valid"] = red_first("FI1-id-mismatch-passthrough", _red, _green)
    REC["phases"]["fi1"] = fi
    injection_happened = bool(fi["p1_requested"])
    passthrough = bool(fi["unresolved_p0_3_s1"]) and bool(fi["p2_invoked"]) and \
        fi["p2_invoked"][-1].get("kernelSessionId") == fake_id
    if not injection_happened:
        REC["verdicts"]["FI-1"] = "当前不可判定：注入未达主进程（P1 requested 缺失，器械自检不过）"
    elif passthrough:
        st = (fi["p1_completed"][-1].get("state") if fi["p1_completed"] else None)
        REC["verdicts"]["FI-1"] = ("红：未注册 Cherry id 解析失败仍原样透传（P0-3-S1 落盘 + P2 kernelSessionId==原样）"
                                   f"→ S3 未失败关闭；协调器落 {st}；IPC ok={res1.get('ok') if isinstance(res1, dict) else res1}"
                                   + (f"；核端幽灵 idle 条目={fi['kernel_ghost_status']}" if fi["kernel_ghost_status"] else "")
                                   + f"；I8 判据有效={fi['i8_valid']}")
    else:
        REC["verdicts"]["FI-1"] = ("绿：未注册 id 未透传（无 P0-3-S1/P2 原样证据）——与 spec 推定不符，需复核"
                                   f"；I8 判据红侧={'成立' if fi['i8_valid'] else '不成立（产品方向与推定相反）'}")


async def fi2(page):
    """FI-2 桥不可达 → unknown 可重试（杀桥→两次 interrupt→重启桥→第三次）。"""
    fi = {"pre_healthz": http_json("GET", f"{BRG}/healthz", timeout=6)}
    try:
        sidecar = json.load(open(BRIDGE_SIDECAR, encoding="utf-8"))
    except Exception as e:
        REC["verdicts"]["FI-2"] = f"当前不可判定：sidecar 读取失败 {e}"
        REC["phases"]["fi2"] = fi
        return
    bpid = sidecar.get("pid")
    fi["sidecar_pid"] = bpid
    if not bpid:
        REC["verdicts"]["FI-2"] = "当前不可判定：sidecar 无 pid——不杀桥"
        REC["phases"]["fi2"] = fi
        return
    base = {"main": latest_main_log(), "main_size": file_size(latest_main_log())}
    fake2 = f"session_f20r1_fi2_{rnd6().lower()}"
    fi["fake2"] = fake2
    subprocess.run(["taskkill", "/PID", str(bpid), "/F"], capture_output=True, timeout=20, creationflags=NO_WINDOW)
    t_d = time.monotonic()
    port_down = False
    while time.monotonic() - t_d < 20:
        code_h, _ = http_json("GET", f"{BRG}/healthz", timeout=3)
        if code_h == -1:
            port_down = True
            break
        await asyncio.sleep(1)
    fi["bridge_down"] = port_down
    if not port_down:
        REC["verdicts"]["FI-2"] = "当前不可判定：taskkill 后桥仍可达（注入未发生）"
        REC["phases"]["fi2"] = fi
        return
    r1 = await ev(page, f"window.api.agentSessionStream.interruptGovernanceChild({json.dumps(fake2)}, {json.dumps(ACTOR_CHERRY_ID)})", timeout_ms=90000)
    r2 = await ev(page, f"window.api.agentSessionStream.interruptGovernanceChild({json.dumps(fake2)}, {json.dumps(ACTOR_CHERRY_ID)})", timeout_ms=90000)
    jl = main_log_json_lines(base["main"], base["main_size"])
    fi["r1"] = r1
    fi["r2"] = r2
    fi2_p1r = [j for j in p_lines(jl, "P1 governance child interrupt IPC requested") if fake2 in json.dumps(j)]
    fi2_p1c = [j for j in p_lines(jl, "P1 governance child interrupt IPC completed") if fake2 in json.dumps(j)]
    fi2_p2 = [j for j in p_lines(jl, "P2 stopGovernanceChild invoked") if fake2 in json.dumps(j)]
    fi["p1_requested_n"] = len(fi2_p1r)
    fi["p1_completed_states"] = [j.get("state") for j in fi2_p1c]
    fi["p2_n"] = len(fi2_p2)
    fi["p2_states"] = [j.get("coordinatorState") for j in fi2_p2]

    def _red():
        # 反事实：断言「毒化发生（重试被 isTerminal 短路 或 未落 unknown）」——实测健康时必须抛
        if len(fi2_p1r) >= 2 and "unknown" in fi["p1_completed_states"]:
            raise AssertionError(f"反事实被推翻：requested={len(fi2_p1r)} 且 states 含 unknown（{fi['p1_completed_states']}）")
    def _green():
        # 正向：注入确实发生（桥确不可达 + 第一次 interrupt 达主进程）
        if not fi["bridge_down"]:
            raise AssertionError("桥未不可达（注入未发生）")
        if len(fi2_p1r) < 1:
            raise AssertionError("第一次 interrupt 未达主进程（P1 requested 缺失）")
    fi["i8_valid"] = red_first("FI2-bridge-down-unknown-retriable", _red, _green)

    restart_log = os.path.join(OUT, "bridge_restart.log")
    proc = subprocess.Popen(
        [r"D:\miniconda3\python.exe", "-m", "模块0_核适配层.u0_http_bridge"],
        cwd=r"D:\eureka_agent\modules",
        stdout=open(restart_log, "ab"), stderr=subprocess.STDOUT,
        creationflags=DETACHED_NO_WINDOW)  # DETACHED | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW
    fi["restart_pid"] = proc.pid
    t_r = time.monotonic()
    healthy = False
    while time.monotonic() - t_r < 60:
        code_h, body_h = http_json("GET", f"{BRG}/healthz", timeout=4)
        if code_h == 200:
            healthy = True
            fi["restart_healthz"] = body_h
            break
        await asyncio.sleep(2)
    fi["bridge_restored"] = healthy
    if healthy:
        r3 = await ev(page, f"window.api.agentSessionStream.interruptGovernanceChild({json.dumps(fake2)}, {json.dumps(ACTOR_CHERRY_ID)})", timeout_ms=90000)
        fi["r3"] = r3
        jl3 = main_log_json_lines(base["main"], base["main_size"])
        fi["p1c_states_after_restore"] = [j.get("state") for j in p_lines(jl3, "P1 governance child interrupt IPC completed") if fake2 in json.dumps(j)]
    REC["phases"]["fi2"] = fi
    injection_ok = fi["bridge_down"] and fi["p1_requested_n"] >= 1
    retriable = fi["p1_requested_n"] >= 2 and "unknown" in fi["p1_completed_states"]
    if not injection_ok:
        REC["verdicts"]["FI-2"] = "当前不可判定：注入未成立（桥未断或首次 interrupt 未达主进程）"
    elif not healthy:
        REC["verdicts"]["FI-2"] = ("桥不可达观测完成，但 **桥重启失败**——dev 环境桥缺席，速报主线程"
                                   f"；重试性={retriable}")
    elif retriable:
        REC["verdicts"]["FI-2"] = (f"绿（F-D 毒化不复发）：桥不可达时 interrupt 落 unknown 且可重试"
                                   f"（P1 requested×{fi['p1_requested_n']}，states={fi['p1_completed_states']}，P2 states={fi['p2_states']}）；"
                                   f"桥重启恢复（pid {proc.pid}）；I8 判据有效={fi['i8_valid']}")
    else:
        REC["verdicts"]["FI-2"] = (f"红：桥不可达后重试被毒化或状态异常（requested={fi['p1_requested_n']} "
                                   f"states={fi['p1_completed_states']} P2={fi['p2_states']}）——F-D 复发候选"
                                   f"；I8 判据红侧={'成立' if fi['i8_valid'] else '不成立'}")


async def main():
    t_run = time.time()
    env = {"ports": {}}
    for port, tag in ((5173, "renderer"), (9333, "cdp"), (4096, "core"), (8770, "bridge")):
        out = subprocess.run(
            ["powershell", "-Command",
             f"Get-NetTCPConnection -LocalPort {port} -State Listen -ErrorAction SilentlyContinue | ForEach-Object {{ $_.OwningProcess }} | Sort-Object -Unique"],
            capture_output=True, text=True, timeout=30, creationflags=NO_WINDOW)
        env["ports"][tag] = sorted({int(x) for x in out.stdout.split() if x.strip().isdigit()})
    REC["phases"]["p0_env"] = env
    if not (env["ports"]["core"] and env["ports"]["bridge"] and env["ports"]["cdp"]):
        REC["verdicts"]["R1-residual"] = "当前不可判定：core/bridge/cdp 端口缺席——按纪律不重启，回报主线程"
        save("r1_fi_residual", REC)
        print(json.dumps(REC["verdicts"], ensure_ascii=False))
        return

    async with cdp_lock("f20_r1_fi_residual", expected_seconds=420,
                        note="R1 残余 FI-5/FI-1/FI-2（渲染崩溃下无需 DOM 的三案）"):
        # FI-5：纯核 API，不需要渲染层
        await fi5()
        async with pw_connect() as w:
            page = w.page
            REC["i7"]["react_dead_proof"] = {
                "root_child": await ev(page, "(document.getElementById('root')||{}).childElementCount"),
                "api_type": await ev(page, "typeof window.api"),
                "interrupt_fn": await ev(page, "typeof (window.api && window.api.agentSessionStream && window.api.agentSessionStream.interruptGovernanceChild)"),
            }
            await fi1(page)
            await fi2(page)

    post = {}
    for port, tag in ((4096, "core"), (8770, "bridge")):
        out = subprocess.run(
            ["powershell", "-Command",
             f"Get-NetTCPConnection -LocalPort {port} -State Listen -ErrorAction SilentlyContinue | ForEach-Object {{ $_.OwningProcess }} | Sort-Object -Unique"],
            capture_output=True, text=True, timeout=30, creationflags=NO_WINDOW)
        post[tag] = sorted({int(x) for x in out.stdout.split() if x.strip().isdigit()})
    REC["phases"]["p_final_env"] = post
    REC["elapsed_s"] = round(time.time() - t_run, 1)
    save("r1_fi_residual", REC)
    print(json.dumps(REC["verdicts"], ensure_ascii=False, indent=1))


asyncio.run(main())
