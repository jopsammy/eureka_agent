# -*- coding: utf-8 -*-
"""F17 R5 B6 / XR6 器械：桥故障注入代理（零产品码；只在 test_reports/f17_r5/xr 链路上）。

用途（XR6「核未受理死窗 + 零痕迹」的结构性注入）：
  - 代理监听 BRIDGE_PORT（实例 EUREKA_BRIDGE_BASE_URL 指向此口），全量转发到上游真桥
    （U0 bridge，另一口）。**不改桥/产品任何一行**。
  - `--drop-prompts 1`：第一条 `POST /api/session/:sid/prompt` **伪成功丢弃**（不转发上游，
    直接回 200）——cherry 主进程据此记 "Eureka prompt submitted"（认为已提交），
    而核侧该回合零痕迹（absent 形态；A5-r4 型死窗的确定性构造）。
  - 控制面 `POST /__xr6/flap`：关闭当前全部下游 SSE（/api/event）连接 ⇒ 主进程 GES
    观察到断连（下一边沿）+ 1s 自动重连（上一边沿）⇒ 协调器 tick → absent → 卡 A
    安全重投（第二条 prompt 放行）→ 核受理。**不杀桥、不杀核**（结构性触发，非概率 wait）。
  - `GET /__xr6/state`：只读状态（dropped/forwarded/flaps/prompt 事件表），供 run_arm
    与判定器取证。

实现：ThreadingHTTPServer + http.client 流式转发（read1；SSE 逐块 flush）。
线程模型：每连接一线程；SSE 长连接占一线程（可接受——本机低并发）。
"""
import argparse
import http.client
import json
import re
import socket
import sys
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ARGS = None
STATE_LOCK = threading.Lock()
STATE = {
    "started_at": None,
    "prompts_dropped": 0,
    "prompts_forwarded": 0,
    "prompts_seen": 0,
    "flaps": 0,
    "events": [],  # {ts, method, path, action, status}
}
ACTIVE_SSE = []  # {conn, handler, opened_at}

PROMPT_RE = re.compile(r"^/api/session/[^/]+/prompt(\?.*)?$")


def _log_event(method, path, action, status=None):
    with STATE_LOCK:
        STATE["events"].append({
            "ts": datetime.now().isoformat(timespec="milliseconds"),
            "method": method, "path": path, "action": action, "status": status,
        })
        if len(STATE["events"]) > 800:
            del STATE["events"][:400]


def _save_state():
    if not ARGS.state_file:
        return
    try:
        with STATE_LOCK:
            snap = json.loads(json.dumps(STATE))
        with open(ARGS.state_file, "w", encoding="utf-8") as f:
            json.dump(snap, f, ensure_ascii=False, indent=1)
    except Exception:  # noqa: BLE001
        pass


class ProxyHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "xr6-proxy/1.0"

    def log_message(self, fmt, *args):  # 静音（证据走 state 文件）
        pass

    # ---------------- 控制面 ----------------

    def _handle_control(self):
        if self.path.startswith("/__xr6/state"):
            body = json.dumps({"ok": True, **STATE}, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)
            return True
        if self.path.startswith("/__xr6/flap"):
            closed = 0
            with STATE_LOCK:
                STATE["flaps"] += 1
                entries = list(ACTIVE_SSE)
            for ent in entries:
                # B6 修：必须断**下游 client socket**（关闭上游 conn 不能中断阻塞中的
                # read1 ⇒ 下游无感——实证：flap 后 GES 无 disconnect 日志）。
                h = ent.get("handler")
                try:
                    if h is not None:
                        h.close_connection = True
                        try:
                            h.connection.shutdown(socket.SHUT_RDWR)
                        except Exception:  # noqa: BLE001
                            pass
                        h.connection.close()
                except Exception:  # noqa: BLE001
                    pass
                try:
                    ent["conn"].close()
                except Exception:  # noqa: BLE001
                    pass
                closed += 1
            STATE["events"].append({
                "ts": datetime.now().isoformat(timespec="milliseconds"),
                "method": "POST", "path": "/__xr6/flap", "action": "flap", "status": closed,
            })
            _save_state()
            body = json.dumps({"ok": True, "flaps": STATE["flaps"], "closed": closed},
                              ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)
            return True
        return False

    # ---------------- 转发核心 ----------------

    def _read_body(self):
        n = self.headers.get("Content-Length")
        if n:
            try:
                return self.rfile.read(int(n))
            except Exception:  # noqa: BLE001
                return b""
        return None

    def _forward(self, method):
        body = self._read_body()
        is_prompt = method == "POST" and PROMPT_RE.match(self.path)
        drop = False
        if is_prompt:
            with STATE_LOCK:
                STATE["prompts_seen"] += 1
                seen = STATE["prompts_seen"]
            if ARGS.drop_prompt_index > 0:
                drop = (seen == ARGS.drop_prompt_index) and STATE["prompts_dropped"] < 1
            else:
                drop = (ARGS.drop_prompts - STATE["prompts_dropped"]) > 0
        if drop:
            with STATE_LOCK:
                STATE["prompts_dropped"] += 1
            _log_event(method, self.path, f"prompt-dropped(fake-200) index={STATE['prompts_seen']}", 200)
            _save_state()
            payload = json.dumps({"data": {"accepted": True, "xr6": "dropped-by-proxy"}}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(payload)
            return
        try:
            conn = http.client.HTTPConnection(ARGS.upstream_host, ARGS.upstream_port,
                                              timeout=ARGS.timeout_s)
            hdrs = {k: v for k, v in self.headers.items()
                    if k.lower() not in ("host", "connection", "keep-alive",
                                         "proxy-connection", "transfer-encoding")}
            if body is not None:
                hdrs["Content-Length"] = str(len(body))
            conn.request(method, self.path, body=body, headers=hdrs)
        except Exception as e:  # noqa: BLE001
            _log_event(method, self.path, f"upstream-connect-fail:{type(e).__name__}", 502)
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            payload = json.dumps({"error": f"xr6-proxy upstream down: {e}"}).encode()
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(payload)
            return
        try:
            resp = conn.getresponse()
        except Exception as e:  # noqa: BLE001
            _log_event(method, self.path, f"upstream-response-fail:{type(e).__name__}", 502)
            try:
                conn.close()
            except Exception:  # noqa: BLE001
                pass
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            payload = json.dumps({"error": f"xr6-proxy upstream no-response: {e}"}).encode()
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(payload)
            return
        if is_prompt:
            with STATE_LOCK:
                STATE["prompts_forwarded"] += 1
            _log_event(method, self.path, "prompt-forwarded", resp.status)
            _save_state()
        else:
            _log_event(method, self.path, "forwarded", resp.status)

        is_sse = "text/event-stream" in (resp.getheader("Content-Type") or "")
        try:
            self.send_response(resp.status, resp.reason)
            for k, v in resp.getheaders():
                lk = k.lower()
                if lk in ("transfer-encoding", "connection", "keep-alive"):
                    continue
                if is_sse and lk == "content-length":
                    continue
                self.send_header(k, v)
            if not is_sse:
                cl = resp.getheader("Content-Length")
                if cl is None:
                    # 无长度（理论不发生于 JSON 端点）：改 EOF 帧
                    self.send_header("Connection", "close")
            self.end_headers()
            ent = None
            if is_sse:
                ent = {"conn": conn, "handler": self,
                       "opened_at": datetime.now().isoformat(timespec="milliseconds")}
                with STATE_LOCK:
                    ACTIVE_SSE.append(ent)
            while True:
                try:
                    chunk = resp.read1(8192)
                except Exception:  # noqa: BLE001
                    break
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                    self.wfile.flush()
                except Exception:  # noqa: BLE001
                    break
        finally:
            if ent is not None:
                with STATE_LOCK:
                    if ent in ACTIVE_SSE:
                        ACTIVE_SSE.remove(ent)
            try:
                conn.close()
            except Exception:  # noqa: BLE001
                pass
            self.close_connection = True

    def do_GET(self):
        if self._handle_control():
            return
        self._forward("GET")

    def do_POST(self):
        if self._handle_control():
            return
        self._forward("POST")

    def do_PUT(self):
        self._forward("PUT")

    def do_DELETE(self):
        self._forward("DELETE")

    def do_PATCH(self):
        self._forward("PATCH")


def main():
    global ARGS
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--upstream-port", type=int, required=True)
    ap.add_argument("--upstream-host", default="127.0.0.1")
    ap.add_argument("--drop-prompts", type=int, default=0,
                    help="伪成功丢弃前 N 条 prompt POST（首条计）")
    ap.add_argument("--drop-prompt-index", type=int, default=0,
                    help="伪成功丢弃第 N 条 prompt POST（1-based；优先于 --drop-prompts；XR6 注入轮=4）")
    ap.add_argument("--state-file", default="")
    ap.add_argument("--timeout-s", type=float, default=3600.0)
    ARGS = ap.parse_args()
    STATE["started_at"] = datetime.now().isoformat(timespec="seconds")
    _save_state()
    srv = ThreadingHTTPServer(("127.0.0.1", ARGS.port), ProxyHandler)
    srv.daemon_threads = True
    print(f"[xr6-proxy] listen 127.0.0.1:{ARGS.port} -> upstream {ARGS.upstream_host}:"
          f"{ARGS.upstream_port} drop_prompts={ARGS.drop_prompts}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        _save_state()


if __name__ == "__main__":
    sys.exit(main())
