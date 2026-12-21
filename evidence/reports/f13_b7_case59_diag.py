# -*- coding: utf-8 -*-
"""f13 B7 案59 r1 投影面缺口归因诊断：当前桥进程 cmdline/stdout 落点 +
桥日志 U6 投递行（r1 时窗 13:2x）+ 渲染层挂载态（active 会话视图是否在场 +
u6 订阅链活性——GlobalEventStream channelAlive）。
"""
import json
import subprocess
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402

rec = {}

# 1) 8770 owner 进程 cmdline
out = subprocess.run(
    ["powershell", "-NoProfile", "-Command",
     "(Get-NetTCPConnection -LocalPort 8770 -State Listen -ErrorAction SilentlyContinue)"
     ".OwningProcess | Sort-Object -Unique"],
    capture_output=True, text=True, timeout=15).stdout.split()
pids = [int(x) for x in out if x.isdigit()]
rec["bridge_pids"] = pids
for p in pids:
    r = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         f"(Get-CimInstance Win32_Process -Filter 'ProcessId={p}').CommandLine;"
         f"(Get-CimInstance Win32_Process -Filter 'ProcessId={p}').CreationDate"],
        capture_output=True, text=True, timeout=15)
    rec[f"proc_{p}"] = r.stdout.strip()[:500]

# 2) 渲染层挂载态：active 会话消息视图在场性 + u6 呈现组件挂载 + 事件流活性
MOUNT_PROBE = r"""
(() => {
  const mc = document.querySelector('[class*="messages-container"], [class*="message-list"], #messages');
  const pres = document.querySelector('[data-testid="u6-signal-presenter"], [class*="u6-signal-presenter"]');
  const center = document.querySelector('[data-testid="u6-adjudication-center"]');
  const ta = document.querySelector('textarea');
  // 会话标题区（agents workbench 当前打开会话的可读线索）
  const leaf = [...document.querySelectorAll('span,div')].filter(el =>
    el.children.length === 0 && el.getBoundingClientRect().width > 0);
  const ses_like = leaf.filter(el => /未命名|会话|session/i.test(el.textContent||''))
    .slice(0, 8).map(el => (el.textContent||'').trim().slice(0,50));
  return JSON.stringify({
    href: location.href,
    msgsHost: !!mc, msgsTextLen: mc ? (mc.textContent||'').length : -1,
    presenter: !!pres, center: !!center, textarea: !!ta,
    sesLike: ses_like
  });
})()"""
try:
    rec["mount"] = json.loads(cdp_eval_sync(MOUNT_PROBE))
except Exception as e:
    rec["mount"] = {"err": str(e)[:150]}

# 3) SSE/事件流活性（GlobalEventStream——u6 信号消费的主进程→渲染通道）
SSE_PROBE = r"""
(async () => {
  try {
    const r = await window.api.agents?.getHealth ? await window.api.agents.getHealth() : null;
    return JSON.stringify({health: r});
  } catch (e) { return JSON.stringify({err: String(e).slice(0,120)}); }
})()"""
try:
    rec["health_probe"] = cdp_eval_sync(SSE_PROBE)[:400]
except Exception as e:
    rec["health_probe"] = f"ERR {str(e)[:120]}"

print(json.dumps(rec, ensure_ascii=False, indent=1))
with open(r"d:\eureka_agent\sandbox\b7_c59_diag1.json", "w", encoding="utf-8") as f:
    json.dump(rec, f, ensure_ascii=False, indent=1)
