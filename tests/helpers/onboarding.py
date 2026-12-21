# -*- coding: utf-8 -*-
"""渲染面活测首启屏障公共处置库（onboarding 引导墙）——F14d/SB8 w8 公共库提取。

## 为什么需要这个库（屏障机制）

Cherry Studio（cherry-studio-v1.9）渲染层存在「新手引导墙」：

- `src/renderer/src/Router.tsx:78-80`：`if (!onboardingCompleted) return <OnboardingPage .../>`
  ——该 return 位于 HashRouter 挂载（:84/:93）**之前**。未完成引导时，OnboardingPage
  **替换整棵路由树**：Home/AgentPage/Sidebar 全部不挂载；`location.hash='#/agents'`
  可设置但无效，AgentPage 永不挂载。
- `src/renderer/src/hooks/useOnboardingState.ts:3-8`：存储 key = `onboarding-completed`，
  判定 = `localStorage.getItem(k) === 'true'`；localStorage 随 userData 目录隔离
  ⇒ **全新 userData = 必触发引导墙**。

遮蔽下的可用面 / 不可用面（GN-004 F14a_73 §1.1，leveldb 字节级取证确证）：
- 可用：`window.store`（Redux，引导页在场）、`window.api.*`（preload IPC 注入，
  不依赖路由树）、主进程一切服务（导出/ring/桥/核/API Server/SSE）。
- 不可用：一切 DOM 组件断言（textarea/按钮/面板）、组件级 CDP 交互（fill/click）、
  rendererProbe（blackboxHost 挂载于组件树内）。

因此：**凡渲染面活测（等 textarea / fill / fire / DOM 断言 / rendererProbe），
wait_page_ready 之前必须先过 `ensure_onboarded`**；否则渲染面断言恒空（假阴）或
负向断言恒真（假阳）。历史受害实例：E51-b 修复前 A0/旧A1/T12（假阴，已处置）；
E50/E57 live 实例（rendererProbe 整节缺席的真因即此，F14a_73 R2 勘误）。

## 用法

本库探针级、零产品代码依赖；`cdp` 只需提供 `async ev(expr) -> value` 一个方法
（e51b/e51b2 的 `Cdp` 类即满足，自制 helper 同样可注入）：

    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # test_reports/
    from lib.onboarding import ensure_onboarded, probe_onboarding, ONBOARD_JS

    rec = {"anomalies": []}
    # 1) 发生性自检（R3 纪律）：记录置标前状态（复用旧 userData 谱系时证明「已置标」）
    rec["onboarding_state_before"] = await probe_onboarding(cdp)
    # 2) 前置处置：未置标则置标 + reload；已置标则幂等直通
    if not await ensure_onboarded(cdp, rec):
        raise RuntimeError("引导页修复失败")
    rec["onboarding_state_after"] = await probe_onboarding(cdp)
    # 3) 之后才可 wait_page_ready / fill / fire / rendererProbe 断言

复用旧 userData 谱系的置标事实（F14a_73 §1.3 leveldb 字节取证）：
- `e51_userdata`：已置标（run_A9 于 2026-10-02 置标持久化，000031.ldb @byte120）
- `instances/dev-10` / `dev-20` / 主 dev：已置标（种子复制自带）
- `e50_userdata` / `e57_userdata`：**未置标**（000003.log / 000004.log+000005.ldb 零命中）
  ——若复用该谱系做渲染面活测，必须先经 ensure_onboarded（同 R1/R3/R5 口径）。

## 提取来源与行为基线

2026-10-03 自 `test_reports/e51b_live/e51b_run_arm.py` 提取（E51-b 修复①，diag_DIAG1
红证定谳）；`ONBOARD_JS`/`wait_store`/`ensure_onboarded` 三件与原件逐字等价
（原件保留不动，作为历史证据完整性）。`probe_onboarding` 为本库新增只读探针
（发生性自检用，F14a_73 R3 纪律「置标动作 + 发生性自检」）。
"""
from __future__ import annotations

import asyncio
import time

# 置标探针（E51-b 修复①，2026-10-02，diag_DIAG1 红证）：首跑引导页拦截处置。
# 根因：未置标 userData 的 Router.tsx:78 以 <OnboardingPage> 替换整棵路由树
# ⇒ AgentPage 永不挂载 ⇒ 无 textarea ⇒ wait_page_ready 240s 超时。
# 修法：探针级 localStorage.setItem + location.reload（零产品代码改动）。
ONBOARD_JS = r"""
(() => {
  const k = 'onboarding-completed';
  try {
    if (localStorage.getItem(k) !== 'true') {
      localStorage.setItem(k, 'true');
      setTimeout(() => location.reload(), 200);
      return { set: true, reloading: true };
    }
    return { set: false, reloading: false };
  } catch (e) { return { err: String(e) }; }
})()
"""

# 只读发生性自检（本库新增，R3 纪律）：读当前置标态与路由可见性，不写任何状态。
# 用途：① 复用旧 userData 谱系时证明「启动即已置标」（set:false 路径的解释依据）；
#       ② ensure_onboarded 前后对照，证明置标动作真实发生/未发生。
PROBE_ONBOARD_JS = r"""
(() => {
  try {
    const k = 'onboarding-completed';
    const ta = document.querySelectorAll('textarea').length;
    return { flag: localStorage.getItem(k), textarea: ta,
             hash: location.hash,
             readyState: document.readyState };
  } catch (e) { return { err: String(e) }; }
})()
"""


async def probe_onboarding(cdp):
    """只读探测当前置标态（不置标、不 reload）。cdp.ev 可用即可。"""
    v = await cdp.ev(PROBE_ONBOARD_JS)
    return v if isinstance(v, dict) else {"raw": v}


async def wait_store(cdp, timeout_s=180):
    """只等 window.store 就绪（引导页上 store 也在场——diag_DIAG1 实测）。"""
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        try:
            v = await cdp.ev("(() => ({ok: !!(window.store && window.store.getState)}))()")
        except Exception:  # noqa: BLE001  reload 期间执行上下文销毁属正常
            v = None
        if isinstance(v, dict) and v.get("ok"):
            return True
        await asyncio.sleep(3)
    return False


async def ensure_onboarded(cdp, rec):
    """置 onboarding-completed 并 reload；返回是否进入可断言态。

    - rec 需为 dict（写入 rec["onboarding_fix"] 与 anomalies；e51b 系驱动器同构）。
    - 已置标 → ONBOARD_JS 返回 {set:false}，不 reload，幂等直通。
    - 未置标 → 置标 + reload，重等 store（Router 此时才真正挂载）。
    """
    ok = await wait_store(cdp)
    if not ok:
        rec["anomalies"].append("ensure_onboarded: store 180s 未就绪")
        return False
    ob = await cdp.ev(ONBOARD_JS)
    rec["onboarding_fix"] = ob
    reloaded = isinstance(ob, dict) and bool(ob.get("reloading"))
    if reloaded:
        # reload 后 hash 保留 #/agents；重新等 store（Router 此时才真正挂载）
        if not await wait_store(cdp):
            rec["anomalies"].append("ensure_onboarded: reload 后 store 180s 未就绪")
            return False
        await asyncio.sleep(3)
    return True
