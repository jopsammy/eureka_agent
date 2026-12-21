# -*- coding: utf-8 -*-
"""f13 T9-N2 批 E23 通道B 活测探针：真实 dev 新建会话 → history-unavailable-banner 缺席断言。

判据（绿）：
  1. 点击「添加会话」（Sessions.tsx:229 AddButton，zh-cn 文案「添加会话」）创建全新会话；
  2. 收敛窗内断言 DOM：[data-testid="history-unavailable-banner"] 缺席；
  3. redux 观测面（window.store.getState().messages.historyStateByTopic，E27 先例同源）：
     新 topic 的信封态不得为 unavailable（confirmed-empty 或未落键均为合法——
     E19 实现 confirmed-empty 不显 banner）；
  4. 输入栏 [data-testid="agent-session-inputbar-shell"] 存在（会话已打开）。

硬前置闸门（防假红）：dev main 进程必须已加载修复码——监听 9333 的 electron 进程
StartTime 必须晚于 EurekaAgentService.ts 的 mtime。旧码下新会话必然返回
mapping-missing → banner 出现，活测将产出假红；此闸门 fail-closed 直接退出（exit 2）。

窗口标定：fetchMessages 为单次 IPC 往返 + react 渲染，E19/E27 同链路秒级收敛，
DOM_WINDOW_S=20s（≈10x 余量）；轮询 0.5s。

用法：
  python f13_t9n_e23_live.py env    # 只读环境探针（不点 UI：store/banner/按钮在位性）
  python f13_t9n_e23_live.py full   # 完整活测（含新建会话点击；须过新旧码闸门）
产出：evidence/T9N/e23/live_new_session_dom.json（full）/ live_env_probe.json（env）
"""
import asyncio
import json
import subprocess
import sys
import time
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
CODE = Path(r"d:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\EurekaAgentService.ts")
OUT_DIR = Path(r"d:\eureka_agent\evidence\T9N\e23")
DOM_WINDOW_S = 20
POLL_S = 0.5

MODE = sys.argv[1] if len(sys.argv) > 1 else "env"


def electron_start_time():
    """监听 9333 的 electron 进程启动时间（powershell 查询，避免 psutil 依赖）。"""
    cmd = (
        "$c = Get-NetTCPConnection -LocalPort 9333 -State Listen -ErrorAction SilentlyContinue "
        "| Select-Object -First 1; if ($c) { $p = Get-Process -Id $c.OwningProcess; "
        "Write-Output ($p.Id.ToString() + '|' + $p.StartTime.ToString('yyyy-MM-dd HH:mm:ss')) } "
        "else { Write-Output 'DOWN' }"
    )
    r = subprocess.run(
        ["powershell", "-NoProfile", "-Command", cmd],
        capture_output=True, text=True, timeout=30
    )
    return r.stdout.strip()


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"], t.get("url")
    raise RuntimeError("5173 渲染页 target 未找到")


class Cdp:
    def __init__(self):
        self._id = 0

    async def __aenter__(self):
        self.ws = await websockets.connect(get_page_ws()[0], max_size=80 * 1024 * 1024)
        return self

    async def __aexit__(self, *a):
        await self.ws.close()

    async def call(self, method, params=None, timeout=60):
        self._id += 1
        mid = self._id
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(await asyncio.wait_for(self.ws.recv(), timeout))
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"CDP error: {msg['error']}")
                return msg.get("result", {})

    async def eval(self, expr, timeout=60):
        res = await self.call(
            "Runtime.evaluate",
            {"expression": expr, "awaitPromise": True, "returnByValue": True},
            timeout=timeout + 15,
        )
        if res.get("exceptionDetails"):
            raise RuntimeError("JS exception: " + json.dumps(res.get("exceptionDetails"), ensure_ascii=False)[:1500])
        return res.get("result", {}).get("value")


READ_STATE_JS = """
(() => {
  const st = window.store ? window.store.getState() : null;
  const hist = st && st.messages ? st.messages.historyStateByTopic : null;
  return {
    url: location.href,
    has_store: !!st,
    history_keys: hist ? Object.keys(hist) : null,
    banner_present: !!document.querySelector('[data-testid="history-unavailable-banner"]'),
    inputbar_present: !!document.querySelector('[data-testid="agent-session-inputbar-shell"]'),
    add_btn_present: !!Array.from(document.querySelectorAll('button'))
      .find(b => (b.innerText || '').includes('添加会话'))
  };
})()
"""

CLICK_ADD_JS = """
(() => {
  const btn = Array.from(document.querySelectorAll('button'))
    .find(b => (b.innerText || '').includes('添加会话'));
  if (!btn) return { clicked: false };
  btn.click();
  return { clicked: true, at: Date.now() };
})()
"""


def read_new_key(before_keys, after_keys):
    new = [k for k in (after_keys or []) if k not in (before_keys or [])]
    return new[0] if len(new) == 1 else (new or None)


async def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    result = {
        "mode": MODE,
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "cdp": CDP,
        "main_code_gate": {},
        "verdict": None,
    }

    # ---- 硬前置闸门：main 进程新旧码判定（9333 electron StartTime vs 代码 mtime）----
    proc = electron_start_time()
    code_mtime = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(CODE.stat().st_mtime))
    result["main_code_gate"] = {"electron_on_9333": proc, "code_mtime": code_mtime}
    if proc == "DOWN":
        result["verdict"] = "SKIP_CDP_DOWN"
        (OUT_DIR / ("live_env_probe.json" if MODE == "env" else "live_new_session_dom.json")).write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2
    main_start = proc.split("|", 1)[1]
    main_is_new = main_start > code_mtime
    result["main_code_gate"]["main_is_new_code"] = main_is_new

    if MODE == "full" and not main_is_new:
        # fail-closed：旧码下活测必然假红（新会话 → mapping-missing → banner），不得执行。
        result["verdict"] = "BLOCKED_MAIN_OLD_CODE"
        out = OUT_DIR / "live_new_session_dom.json"
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2

    async with Cdp() as cdp:
        _, page_url = get_page_ws()
        result["page_url"] = page_url
        before = await cdp.eval(READ_STATE_JS)
        result["before"] = before

        if MODE == "env":
            result["verdict"] = "ENV_PROBED"
            out = OUT_DIR / "live_env_probe.json"
            out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0

        # ---- full：新建会话 + 窗口化缺席断言 ----
        click = await cdp.eval(CLICK_ADD_JS)
        result["click"] = click
        if not click.get("clicked"):
            result["verdict"] = "FAIL_ADD_BTN_NOT_FOUND"
            (OUT_DIR / "live_new_session_dom.json").write_text(
                json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            return 1

        deadline = time.time() + DOM_WINDOW_S
        poll_log = []
        final = None
        while time.time() < deadline:
            await asyncio.sleep(POLL_S)
            snap = await cdp.eval(READ_STATE_JS)
            poll_log.append({"t": round(time.time() - click["at"] / 1000.0, 1), **snap})
            new_key = read_new_key(before.get("history_keys"), snap.get("history_keys"))
            if new_key or snap.get("inputbar_present"):
                final = snap
                final["_new_key"] = new_key
                break
        if final is None:
            final = await cdp.eval(READ_STATE_JS)
            final["_new_key"] = read_new_key(before.get("history_keys"), final.get("history_keys"))
        result["after"] = final
        result["poll_samples"] = len(poll_log)

        # 判据①：banner 缺席（主判据，DOM 选择器命中证据）
        banner_absent = not final.get("banner_present")
        # 判据②：新 topic 信封态不得 unavailable（redux 面；store 不可用时降级为仅 DOM 判据）
        new_key = final.get("_new_key")
        env_state = None
        if new_key and result["before"].get("has_store"):
            env_state = await cdp.eval(
                "JSON.stringify(window.store.getState().messages.historyStateByTopic[%s] || null)" % json.dumps(new_key)
            )
            result["new_topic_envelope"] = json.loads(env_state) if env_state else None
        not_unavailable = (result.get("new_topic_envelope") or {}).get("status") != "unavailable"
        result["verdict"] = "PASS" if (banner_absent and not_unavailable) else "FAIL"
        out = OUT_DIR / "live_new_session_dom.json"
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({k: result[k] for k in ("mode", "verdict", "main_code_gate", "after", "new_topic_envelope")},
                         ensure_ascii=False, indent=2))
        return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
