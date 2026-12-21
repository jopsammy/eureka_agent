# -*- coding: utf-8 -*-
"""E33 EXP-A/D：真桥真核三客户端对照（同一桥实例 / 同一事件源 / 同一时段并排）。

腿（独立源并排）：
  L1 requests（OB-23 现场同款：timeout=(5,5)+iter_content(64)）——经 TCP tap(18770)→8770
     【tap = socket 级原始字节观测：requests 请求原文 + 桥响应字节到达时刻】
  L2 curl -N 直连 8770（基线参照通道）
  L3 裸 socket 直连 8770（g2b v2.1 同款，recv 循环）
  L4 requests 核直连 4096 /event（复核核侧对 requests 健康——g2b 双通道对照复刻）
  L5 GES（dev 主进程在跑）：dev 日志 connected/disconnected 行 + 注入后 agents.db 镜像行

注入（事件源）：POST http://127.0.0.1:4096/session（顶层会话 → 核无条件广播 session.created）。
判据（窗口 10s，标定见变更档 §2.1）：订阅建立（200+首帧在案）后 10s 内 ≥2 帧 = PASS；
首帧后静默/超时 = FAIL。GES 面判据 = 注入后 15s 内 agents.db 出现镜像行（g2b 口径 0.3-0.5s）。
"""
import json
import socket
import sqlite3
import subprocess
import threading
import time
from pathlib import Path

import requests

OUT = Path(r"d:/eureka_agent/evidence/T9N/e33/e33_matrix_result.json")
KERNEL = "http://127.0.0.1:4096"
BRIDGE = "http://127.0.0.1:8770"
DB = r"C:\Users\jopsa\AppData\Roaming\cherryStudioDev\Data\agents.db"
WINDOW_S = 10.0
res = {"legs": {}, "injection": {}, "verdicts": {}}


class TapProxy:
    def __init__(self, listen_port, target_port):
        self.events = []
        self._target = ("127.0.0.1", target_port)
        self._srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._srv.bind(("127.0.0.1", listen_port))
        self._srv.listen(4)
        threading.Thread(target=self._accept_loop, daemon=True).start()

    def _accept_loop(self):
        while True:
            try:
                cs, _ = self._srv.accept()
            except OSError:
                return
            ts = socket.create_connection(self._target, timeout=5)
            threading.Thread(target=self._pipe, args=(cs, ts, "c2s"), daemon=True).start()
            threading.Thread(target=self._pipe, args=(ts, cs, "s2c"), daemon=True).start()

    def _pipe(self, src, dst, direction):
        try:
            while True:
                data = src.recv(4096)
                if not data:
                    break
                self.events.append({"t": round(time.time(), 3), "dir": direction, "n": len(data),
                                    "head": data[:80].decode("utf-8", "replace")})
                dst.sendall(data)
        except OSError:
            pass
        finally:
            try:
                dst.shutdown(socket.SHUT_WR)
            except OSError:
                pass


def leg_requests_via_tap(url, t0, key):
    frames, err, head_s = [], None, None
    buf = ""
    try:
        r = requests.get(url, stream=True, timeout=(5, 5))
        head_s = round(time.time() - t0, 3)
        with r:
            for chunk in r.iter_content(chunk_size=64, decode_unicode=True):
                if time.time() - t0 > 30:
                    break
                buf += chunk
                while "\n\n" in buf:
                    fr, buf = buf.split("\n\n", 1)
                    for line in fr.splitlines():
                        if line.startswith("data:"):
                            try:
                                ev = json.loads(line[5:].strip())
                                frames.append({"dt": round(time.time() - t0, 3), "type": ev.get("type")})
                            except ValueError:
                                pass
    except Exception as exc:  # noqa: BLE001
        err = f"{type(exc).__name__}: {exc}"
    res["legs"][key] = {"frames": frames, "err": err, "head_s": head_s}


def leg_curl(url, t0, key):
    frames, err = [], None
    try:
        proc = subprocess.Popen(
            ["curl.exe", "-s", "-N", "--max-time", "28", url],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
        )
        for line in proc.stdout:
            if time.time() - t0 > 30:
                proc.kill()
                break
            line = line.strip()
            if line.startswith("data:"):
                try:
                    ev = json.loads(line[5:].strip())
                    frames.append({"dt": round(time.time() - t0, 3), "type": ev.get("type")})
                except ValueError:
                    pass
        proc.wait(timeout=5)
    except Exception as exc:  # noqa: BLE001
        err = f"{type(exc).__name__}: {exc}"
    res["legs"][key] = {"frames": frames, "err": err}


def leg_rawsock(url, port, t0, key):
    frames, err = [], None
    try:
        s = socket.create_connection(("127.0.0.1", port), timeout=5)
        s.sendall(f"GET /api/event HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nAccept: text/event-stream\r\n\r\n".encode())
        buf = b""
        s.settimeout(30)
        while time.time() - t0 < 30:
            data = s.recv(4096)
            if not data:
                break
            buf += data
            while b"\n\n" in buf:
                fr, buf = buf.split(b"\n\n", 1)
                for line in fr.decode("utf-8", "replace").splitlines():
                    if line.startswith("data:"):
                        try:
                            ev = json.loads(line[5:].strip())
                            frames.append({"dt": round(time.time() - t0, 3), "type": ev.get("type")})
                        except ValueError:
                            pass
        s.close()
    except Exception as exc:  # noqa: BLE001
        err = f"{type(exc).__name__}: {exc}"
    res["legs"][key] = {"frames": frames, "err": err}


def leg_kernel_direct(t0, key):
    """requests 直连核 4096 /event（g2b 双通道复刻：隔离核侧对 requests 的健康性）。"""
    frames, err, head_s = [], None, None
    buf = ""
    try:
        r = requests.get(KERNEL + "/event", stream=True, timeout=(5, 5))
        head_s = round(time.time() - t0, 3)
        with r:
            for chunk in r.iter_content(chunk_size=64, decode_unicode=True):
                if time.time() - t0 > 30:
                    break
                buf += chunk
                while "\n\n" in buf:
                    fr, buf = buf.split("\n\n", 1)
                    for line in fr.splitlines():
                        if line.startswith("data:"):
                            try:
                                ev = json.loads(line[5:].strip())
                                frames.append({"dt": round(time.time() - t0, 3), "type": ev.get("type")})
                            except ValueError:
                                pass
    except Exception as exc:  # noqa: BLE001
        err = f"{type(exc).__name__}: {exc}"
    res["legs"][key] = {"frames": frames, "err": err, "head_s": head_s}


def verdict(frames, err):
    if not frames:
        return "FAIL_NO_FIRST_FRAME" if err is None else f"FAIL_BEFORE_FIRST({err.split(':')[0]})"
    first = frames[0]["dt"]
    within = [f for f in frames if f["dt"] - first <= WINDOW_S]
    return "PASS" if len(within) >= 2 else (
        "FAIL_SILENT_AFTER_FIRST" if err is None else f"FAIL_TIMEOUT_AFTER_FIRST({err.split(':')[0]})")


def main():
    tap = TapProxy(18770, 8770)
    time.sleep(0.2)
    t0 = time.time()
    threads = [
        threading.Thread(target=leg_requests_via_tap, args=("http://127.0.0.1:18770/api/event", t0, "L1_requests_via_tap"), daemon=True),
        threading.Thread(target=leg_curl, args=(BRIDGE + "/api/event", t0, "L2_curl_direct"), daemon=True),
        threading.Thread(target=leg_rawsock, args=(BRIDGE + "/api/event", 8770, t0, "L3_rawsock_direct"), daemon=True),
        threading.Thread(target=leg_kernel_direct, args=(t0, "L4_requests_kernel_direct"), daemon=True),
    ]
    for th in threads:
        th.start()
    time.sleep(3.0)  # 四路订阅建立余量（g2b 同款 3s；今日核头即时）
    t_post = time.time()
    try:
        rp = requests.post(KERNEL + "/session", json={"agent": "Homura"}, timeout=10)
        res["injection"] = {"post_dt": round(t_post - t0, 3), "http": rp.status_code,
                            "child": rp.json().get("id") if rp.status_code == 200 else None}
    except Exception as exc:  # noqa: BLE001
        res["injection"] = {"post_dt": round(t_post - t0, 3), "err": str(exc)}
    # 等四腿窗口走完
    for th in threads:
        th.join(timeout=32)
    time.sleep(0.5)
    res["tap_events"] = tap.events

    # L5 GES：dev 日志 + 注入会话镜像行
    child = res["injection"].get("child")
    mirror = None
    if child:
        deadline = time.time() + 15
        while time.time() < deadline:
            try:
                db = sqlite3.connect(DB)
                row = db.execute("SELECT id,created_at FROM sessions WHERE agent_session_id=?", (child,)).fetchone()
                db.close()
                if row:
                    mirror = {"cherry_id": row[0], "created_at": row[1],
                              "latency_s": round(time.time() - t_post, 3)}
                    break
            except sqlite3.Error:
                pass
            time.sleep(0.3)
    res["legs"]["L5_GES_dev"] = {"mirror": mirror}
    res["verdicts"] = {
        "L1_requests_via_tap": verdict(res["legs"]["L1_requests_via_tap"]["frames"], res["legs"]["L1_requests_via_tap"].get("err")),
        "L2_curl_direct": verdict(res["legs"]["L2_curl_direct"]["frames"], res["legs"]["L2_curl_direct"].get("err")),
        "L3_rawsock_direct": verdict(res["legs"]["L3_rawsock_direct"]["frames"], res["legs"]["L3_rawsock_direct"].get("err")),
        "L4_requests_kernel_direct": verdict(res["legs"]["L4_requests_kernel_direct"]["frames"], res["legs"]["L4_requests_kernel_direct"].get("err")),
        "L5_GES_dev": "PASS" if mirror else "FAIL_NO_MIRROR",
    }
    # 清理注入的核会话（不留残留——g2b §六-2 教训）
    if child:
        try:
            rd = requests.delete(KERNEL + "/session/" + child, timeout=8)
            res["injection"]["cleanup_http"] = rd.status_code
        except Exception as exc:  # noqa: BLE001
            res["injection"]["cleanup_err"] = str(exc)
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"verdicts": res["verdicts"],
                      "L1_frames_n": len(res["legs"]["L1_requests_via_tap"]["frames"]),
                      "L1_err": res["legs"]["L1_requests_via_tap"].get("err"),
                      "L2_frames_n": len(res["legs"]["L2_curl_direct"]["frames"]),
                      "L3_frames_n": len(res["legs"]["L3_rawsock_direct"]["frames"]),
                      "L4_frames_n": len(res["legs"]["L4_requests_kernel_direct"]["frames"]),
                      "L1_types": [f.get("type") for f in res["legs"]["L1_requests_via_tap"]["frames"][:6]],
                      "L2_types": [f.get("type") for f in res["legs"]["L2_curl_direct"]["frames"][:6]],
                      "tap_s2c_n": len([e for e in tap.events if e["dir"] == "s2c"]),
                      "injection": res["injection"]}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
