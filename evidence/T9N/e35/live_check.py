# -*- coding: utf-8 -*-
"""E35 I7 活测：真桥独立进程（无核 = 杀核场景等价）下，无效 id 双端点错误语义分支取证。

场景对应：judgment 判据「杀核（或模拟核不可达）→ 探针应判 FAILED / 错误语义分支按
502/200-空正确区分」——本脚本起真桥（u0_http_bridge 8770）而**不起核**（4096 无监听），
即「核不可达 fail-closed」反事实场景：
  - GET  /api/session/e35-errsem-invalid/message    期望 502（KernelConnectionError → 502，D-T9B-1 fail-closed 保持）
  - POST /api/session/e35-errsem-invalid/interrupt  期望 502（interrupt → 核 abort → 不可达 → 502）
若任一端点返回 2xx/200-空 → D-T9B-1 fail-open 复辟 = 红（探针在产品态将判 FAILED——判别力在案）。

I7 器械自检：
  - 进程类：桥 pid + 8770 端口 owner 对账（E34 纪律：pid+端口 owner，禁跨实例误判）；
  - 反事实环境自证：4096（核）全程无监听记录（等价杀核）；
  - HTTP 原始证据：状态码 + 响应体前 200 字符截取。
清场：桥进程 terminate + 端口释放复核 + 零野进程（只允许本脚本拉起的桥子进程）。
"""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

REPO = r"d:\eureka_agent"
BRIDGE_PORT = 8770
KERNEL_PORT = 4096
SENTINEL = "e35-errsem-invalid"
OUT = os.path.join(REPO, "evidence", "T9N", "e35", "live_check.json")
BRIDGE_LOG = os.path.join(REPO, "evidence", "T9N", "e35", "live_bridge_stderr.log")


def port_listening(port: int) -> bool:
    s = socket.socket()
    s.settimeout(0.3)
    try:
        s.connect(("127.0.0.1", port))
        return True
    except Exception:
        return False
    finally:
        s.close()


def http_raw(method: str, url: str, timeout: float = 10.0):
    """原始 HTTP 请求——返回 (status, body_head)；异常返回 (None, err)。"""
    req = urllib.request.Request(url, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(400).decode("utf-8", "replace")
            return r.status, body
    except urllib.error.HTTPError as e:
        body = e.read(400).decode("utf-8", "replace")
        return e.code, body
    except Exception as e:  # noqa: BLE001
        return None, f"{type(e).__name__}: {e}"


def port_owner_pid(port: int):
    """netstat -ano 查端口 owner pid（E34 纪律：pid+端口 owner 对账）。"""
    try:
        r = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True, timeout=10)
        for line in r.stdout.splitlines():
            if f"127.0.0.1:{port} " in line or f"0.0.0.0:{port} " in line or f"[::]:{port} " in line:
                if "LISTENING" in line:
                    return int(line.split()[-1])
    except Exception:
        pass
    return None


def main() -> int:
    result = {
        "scenario": "real bridge standalone, kernel absent (kill-kernel equivalent / fail-closed counterfactual)",
        "kernel_listening_precheck": port_listening(KERNEL_PORT),
        "bridge_port_precheck": port_listening(BRIDGE_PORT),
        "checks": [],
        "i7": {},
        "cleanup": {},
    }
    if result["bridge_port_precheck"]:
        result["abort_reason"] = "8770 already listening (unexpected env) — abort to avoid cross-instance misjudgment"
        json.dump(result, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2
    if result["kernel_listening_precheck"]:
        # 核在场时无效 id 仍应 502（会话未知分支），但本脚本主场景是无核 fail-closed——如实记录并继续
        result["note"] = "kernel 4096 IS listening — invalid-id will exercise 'session unknown' branch instead of 'kernel unreachable'"

    env = dict(os.environ)
    env.setdefault("EUREKA_BRIDGE_HOST", "127.0.0.1")
    env["EUREKA_BRIDGE_PORT"] = str(BRIDGE_PORT)
    logf = open(BRIDGE_LOG, "w", encoding="utf-8")
    bridge = subprocess.Popen(
        [sys.executable, "-m", "模块0_核适配层.u0_http_bridge"],
        cwd=REPO, env=env, stdout=logf, stderr=subprocess.STDOUT,
    )
    try:
        # 就绪等待：/healthz 200（窗口 20s = 桥进程冷启 Python 解释器 + 模块导入实测 <5s ×4 安全系数）
        health = None
        deadline = time.time() + 20
        while time.time() < deadline:
            if bridge.poll() is not None:
                result["abort_reason"] = f"bridge exited early rc={bridge.returncode}"
                break
            health = http_raw("GET", f"http://127.0.0.1:{BRIDGE_PORT}/healthz", timeout=3)
            if health[0] == 200:
                break
            time.sleep(0.4)
        result["i7"]["healthz"] = {"status": health[0], "body_head": (health[1] or "")[:200]}
        result["i7"]["bridge_pid"] = bridge.pid
        result["i7"]["port_owner_pid"] = port_owner_pid(BRIDGE_PORT)
        result["i7"]["owner_pid_match"] = result["i7"]["port_owner_pid"] == bridge.pid
        result["kernel_listening_during"] = port_listening(KERNEL_PORT)

        if health[0] != 200:
            result["abort_reason"] = "bridge /healthz not ready in 20s"
        else:
            probes = [
                ("BRG-HIST-ERRSEM", "GET", f"http://127.0.0.1:{BRIDGE_PORT}/api/session/{SENTINEL}/message"),
                ("BRG-ABORT-ERRSEM", "POST", f"http://127.0.0.1:{BRIDGE_PORT}/api/session/{SENTINEL}/interrupt"),
            ]
            for probe_id, method, url in probes:
                st, body = http_raw(method, url, timeout=30)
                # 期望：502/504 → 探针将判 ACTIVE（分支确证存活）；2xx → FAILED（fail-open 复辟 = 红证据）
                if st in (502, 504):
                    expected_verdict = "ACTIVE (branch confirmed fail-closed)"
                elif st is not None and 200 <= st < 300:
                    expected_verdict = "FAILED (fail-open shape — D-T9B-1 resurrection signal)"
                else:
                    expected_verdict = "UNKNOWN (unexpected status)"
                result["checks"].append({
                    "probe": probe_id, "method": method, "url": url.replace(SENTINEL, "{sentinel}"),
                    "status": st, "body_head": (body or "")[:200],
                    "expectStatus": [502, 504],
                    "verdict_by_contract": expected_verdict,
                })
    finally:
        bridge.terminate()
        try:
            bridge.wait(timeout=10)
        except subprocess.TimeoutExpired:
            bridge.kill()
            bridge.wait(timeout=5)
        logf.close()
        time.sleep(0.5)
        result["cleanup"]["bridge_rc"] = bridge.returncode
        result["cleanup"]["port_released"] = not port_listening(BRIDGE_PORT)
        result["cleanup"]["kernel_untouched"] = port_listening(KERNEL_PORT) == result.get("kernel_listening_precheck")

    ok = (
        result["i7"].get("owner_pid_match") is True
        and all(c["status"] in (502, 504) for c in result["checks"])
        and len(result["checks"]) == 2
        and result["cleanup"]["port_released"]
    )
    result["verdict"] = "PASS" if ok else "FAIL"
    json.dump(result, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
