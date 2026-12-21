# -*- coding: utf-8 -*-
"""E33 EXP-B/EXP-C：mini-SSE 对照 server（判别 H1 客户端库 vs H2 桥实现）。

设计（popper-sword 步骤④，手法7 变因对照/消融 + 手法4 可控节奏注入）：
- mini server 用与桥完全同款技术栈与响应形态：http.server.BaseHTTPRequestHandler
  + protocol_version="HTTP/1.0" + ThreadingHTTPServer + SSE 头（无 Content-Length /
  无 Transfer-Encoding / 无 Connection 头 = close-delimited body）。
  消融桥的全部业务逻辑（核订阅/就绪屏障/dropping 队列/断开探测），只保留
  「HTTP 形态 + 定时发帧」——若 requests 在此形态下复现「首帧后静默」，
  则 H1（HTTP 形态 x urllib3 读取语义）成立，与桥实现无关。
- 模式：
    b1  = 每 1s 一帧（帧体 ~120B > chunk 64B）——健康流（预期 requests PASS）
    b2  = 每 3s 一帧（帧体 ~40B < chunk 64B）——小帧稀疏流（H1 正向预测：
          urllib3 read(64) 需攒 2 帧=6s > read timeout 5s -> Read timed out；
          curl 同流应正常收帧 -> 判别性差异）
    dead = 发首帧后停发（I8 反事实红证：健康判据应 FAIL）
- 客户端 = OB-23 现场同款形态（g2b_probe_decisive.py:28,32）：
    requests.get(stream=True, timeout=(5,5)) + iter_content(chunk_size=64)
    对照腿：curl.exe -N --max-time 18 行读
- 健康判据（窗口化，标定依据见变更档 §2.1）：
    订阅建立（HTTP 200 + 首帧在案）后 10s 窗口内 >= 2 帧 = PASS；
    静默无显式失败 = FAIL（静默即错）。
"""
import json
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import requests

OUT_DIR = Path(r"d:/eureka_agent/evidence/T9N/e33")
WINDOW_S = 10.0  # 标定：底噪=b2 最坏帧距 3s（设计值）x 安全系数 3.3；覆盖 curl 子进程启动抖动


class MiniHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"  # 与桥 u0_http_bridge.py:853 同款
    mode = "b1"

    def log_message(self, *args):  # 静默访问日志
        pass

    def do_GET(self):
        if self.path != "/api/event":
            self.send_response(404)
            self.end_headers()
            return
        # 与桥 _sse_flow(u0_http_bridge.py:1458-1465) 同款响应形态：
        # 200 + text/event-stream + no-cache + end_headers（无 CL/TE/Connection）
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(b'data: {"type":"server.connected"}\n\n')
        self.wfile.flush()
        if self.mode == "dead":
            time.sleep(60)  # 首帧后停发（连接保持）
            return
        n = 0
        for _ in range(30):
            time.sleep(1.0 if self.mode == "b1" else 3.0)
            n += 1
            if self.mode == "b1":
                payload = {"type": "mini.tick", "n": n, "pad": "x" * 100}  # ~130B 帧
            else:
                payload = {"type": "mini.tick", "n": n}  # ~35B 帧 < 64B
            self.wfile.write(("data: " + json.dumps(payload) + "\n\n").encode("utf-8"))
            self.wfile.flush()
            if n >= 12:
                break


def run_server(port, mode):
    MiniHandler.mode = mode
    srv = ThreadingHTTPServer(("127.0.0.1", port), MiniHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def requests_tap(url, t0, out, key):
    """OB-23 现场同款客户端形态。"""
    frames = []
    try:
        r = requests.get(url, stream=True, timeout=(5, 5))
        out[key + "_head_s"] = round(time.time() - t0, 3)
        buf = ""
        with r:
            for chunk in r.iter_content(chunk_size=64, decode_unicode=True):
                if time.time() - t0 > 25:
                    break
                buf += chunk
                while "\n\n" in buf:
                    frame, buf = buf.split("\n\n", 1)
                    for line in frame.splitlines():
                        if line.startswith("data:"):
                            try:
                                ev = json.loads(line[5:].strip())
                            except ValueError:
                                continue
                            frames.append({"dt": round(time.time() - t0, 3), "type": ev.get("type"), "n": ev.get("n")})
    except Exception as exc:  # noqa: BLE001
        out[key + "_err"] = f"{type(exc).__name__}: {exc}"
    out[key + "_frames"] = frames


def curl_tap(url, t0, out, key):
    frames = []
    try:
        proc = subprocess.Popen(
            ["curl.exe", "-s", "-N", "--max-time", "20", url],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
        )
        for line in proc.stdout:
            if time.time() - t0 > 25:
                proc.kill()
                break
            line = line.strip()
            if line.startswith("data:"):
                try:
                    ev = json.loads(line[5:].strip())
                except ValueError:
                    continue
                frames.append({"dt": round(time.time() - t0, 3), "type": ev.get("type"), "n": ev.get("n")})
        proc.wait(timeout=5)
    except Exception as exc:  # noqa: BLE001
        out[key + "_err"] = f"{type(exc).__name__}: {exc}"
    out[key + "_frames"] = frames


def verdict(frames, err, first_seen_dt=None):
    """健康判据：订阅建立（首帧在案）后 WINDOW_S 内 >= 2 帧 = PASS。"""
    if not frames:
        return "FAIL_NO_FIRST_FRAME" if err is None else f"FAIL_ERR({err.split(':')[0]})"
    first = frames[0]["dt"]
    within = [f for f in frames if f["dt"] - first <= WINDOW_S]
    if len(within) >= 2:
        return "PASS"
    return "FAIL_SILENT_AFTER_FIRST" if err is None else f"FAIL_TIMEOUT_AFTER_FIRST({err.split(':')[0]})"


def run_case(mode, port, tag):
    srv = run_server(port, mode)
    time.sleep(0.3)
    out = {"mode": mode, "tag": tag, "url": f"http://127.0.0.1:{port}/api/event"}
    t0 = time.time()
    th_r = threading.Thread(target=requests_tap, args=(out["url"], t0, out, "requests"), daemon=True)
    th_c = threading.Thread(target=curl_tap, args=(out["url"], t0, out, "curl"), daemon=True)
    th_r.start(); th_c.start()
    th_r.join(timeout=30); th_c.join(timeout=30)
    out["requests_verdict"] = verdict(out.get("requests_frames", []), out.get("requests_err"))
    out["curl_verdict"] = verdict(out.get("curl_frames", []), out.get("curl_err"))
    srv.shutdown(); srv.server_close()
    return out


def main():
    results = {}
    # EXP-C 先行（I8 反事实红证：dead 流两客户端都应 FAIL——证明判据会红）
    results["exp_c_dead"] = run_case("dead", 18771, "I8 counterfactual: dead stream")
    # EXP-B1：健康大帧流（预期 requests PASS——判据绿基线）
    results["exp_b1_bigframe"] = run_case("b1", 18772, "healthy big-frame stream")
    # EXP-B2：小帧稀疏流（H1 正向预测：requests Read timed out 而 curl PASS）
    results["exp_b2_smallframe"] = run_case("b2", 18773, "small sparse frame stream")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "e33_mini_sse_result.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: {"requests": v["requests_verdict"], "curl": v["curl_verdict"],
                          "req_frames_n": len(v.get("requests_frames", [])),
                          "curl_frames_n": len(v.get("curl_frames", [])),
                          "req_err": v.get("requests_err")}
                     for k, v in results.items()}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
