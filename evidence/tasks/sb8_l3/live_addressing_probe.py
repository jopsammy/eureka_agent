# -*- coding: utf-8 -*-
"""E60/E61（F14d/SB8·L3）活探针：只读观测「渲染层寻址口 vs 本实例运行时实际口」。

用法：
    python test_reports/sb8_l3/live_addressing_probe.py [--out <json>] [--label <name>]

观测（I7 器械自检：动作发生性断言内建）：
  - 本实例 API 监听口（netstat 实采，唯一来源 = 系统真实状态，非渲染层自述）
  - 渲染层 store.settings.apiServer.port（旧码 = 持久化期望口）
  - 渲染层 store.runtime.apiServerActualPort（E60 新增覆盖层；旧码缺席 = 红）
  - 渲染层实际发起 agent 请求所用的 baseURL 口径（settings vs runtime 覆盖）
CDP 口：env EUREKA_CDP_PORT / runtime_ports.json 优先；否则回退 9333（旧码 dev 硬编码）。

只读：仅 Runtime.evaluate 读 store，不改任何状态。
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import subprocess
import sys
import urllib.request

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(_HERE), 'lib'))
try:
    from lib import runtime_ports as _rp  # noqa: E402
except Exception:  # pragma: no cover
    _rp = None

import websockets  # noqa: E402

PROBE_JS = r"""
(function () {
  try {
    var s = window.store.getState();
    var rt = s.runtime || {};
    var api = s.settings.apiServer || {};
    return JSON.stringify({
      settings_apiServer_port: api.port,
      settings_apiServer_host: api.host,
      settings_apiServer_enabled: api.enabled,
      runtime_has_apiServerActualPort_field: Object.prototype.hasOwnProperty.call(rt, 'apiServerActualPort'),
      runtime_apiServerActualPort: (rt.apiServerActualPort === undefined ? null : rt.apiServerActualPort),
      runtime_apiServerRunning: rt.apiServerRunning,
      location_hash: window.location.hash
    });
  } catch (e) {
    return JSON.stringify({ error: String(e) });
  }
})()
"""


def resolve_cdp_port() -> int:
    env = os.environ.get('EUREKA_CDP_PORT')
    if env:
        try:
            return int(env)
        except ValueError:
            pass
    if _rp is not None:
        try:
            got = _rp.discover('cdp')
            if got:
                return int(got)
        except Exception:
            pass
    return 9333  # 旧码 dev 硬编码回退


def listening_pids(port: int) -> list[int]:
    out = subprocess.run(['netstat', '-ano'], capture_output=True, text=True).stdout
    pids = set()
    for line in out.splitlines():
        parts = line.split()
        if (len(parts) >= 5 and parts[0].upper() == 'TCP'
                and parts[1].endswith(f':{port}') and parts[3].upper() == 'LISTENING'):
            try:
                pids.add(int(parts[4]))
            except ValueError:
                pass
    return sorted(pids)


def pick_page(cdp_port: int) -> str | None:
    raw = urllib.request.urlopen(f'http://127.0.0.1:{cdp_port}/json/list', timeout=5).read()
    targets = json.loads(raw)
    for t in targets:
        if t.get('type') == 'page':
            return t['webSocketDebuggerUrl']
    return None


async def eval_probe(ws_url: str) -> dict:
    async with websockets.connect(ws_url, max_size=None) as ws:
        await ws.send(json.dumps({
            'id': 1, 'method': 'Runtime.evaluate',
            'params': {'expression': PROBE_JS, 'returnByValue': True, 'awaitPromise': True}
        }))
        while True:
            r = json.loads(await ws.recv())
            if r.get('id') == 1:
                result = r.get('result', {})
                value = (result.get('result') or {}).get('value')
                if isinstance(value, str):
                    return json.loads(value)
                return {'raw': result}


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(_HERE, 'live_addressing_probe_out.json'))
    ap.add_argument('--label', default='current')
    args = ap.parse_args()

    cdp_port = resolve_cdp_port()
    ws_url = pick_page(cdp_port)
    i7: dict = {'cdp_port': cdp_port, 'cdp_target_found': ws_url is not None}
    if not ws_url:
        print(json.dumps({'i7': i7, 'verdict': 'cdp_target_absent'}, ensure_ascii=False))
        return 2

    observed = await eval_probe(ws_url)
    api_port = observed.get('settings_apiServer_port')
    actual_listeners = listening_pids(api_port) if isinstance(api_port, int) else []
    # 本实例 dev 实际 API 口（旧码 = 23334；期望口 23333 属正式版）
    api_23334 = listening_pids(23334)
    payload = {
        'label': args.label,
        'i7': {**i7, 'evaluate_ok': 'error' not in observed},
        'observed_renderer': observed,
        'actual_listeners_of_settings_port': actual_listeners,
        'actual_listeners_of_23334': api_23334,
        'verdict': {
            'renderer_addresses_settings_port': api_port,
            'expected_port_holds_other_instance': bool(actual_listeners) and 27808 not in actual_listeners,
            'dev_actual_api_port_23334_listening': bool(api_23334),
        }
    }
    with open(args.out, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(asyncio.run(main()))
