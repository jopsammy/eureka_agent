
---

## 十二、L5-c SI 判据修订登记（2026-10-21 · T3 复审 SB-B′）

> **背景**：L5-c SI 桥杀复起首跑 `si_l5_c.json` 的 `all_ok=false`；**原因 = 判据过粗**，非产品红。守护自愈 <1s，端口 down 窗口未被 1s 轮询捕获。
> **首跑证据（保留）**：`b4/live_si/si_l5_c.json`——
> - `b-down` = **GREEN-FAIL**（「bridge 28770 down within 30s」断言未成立；实测守护 2s 内复起，端口未持续 down）；
> - `b-counterfactual-healthy` = **RED-FAIL**（反事实「杀后仍 healthy」本应 AssertionError，但因复起后 health=200，反事实成立 → 红证未如期）。
> **取代证据**：`b4/live_si/si_l5_c_bridge.json`——判据改为 **「PID 变更 + health 200」**：杀前 owner=25176 → 杀后 owner=22080，health=200，2.0s 内复起；`red_ok=true`（反事实 owner 不变 → AssertionError 如期）、`respawn_ok=true`、`all_ok=true`。
> **判据修订**：端口 down 判据在「守护自愈 <1s」场景下不可用（观测动作可能从未发生）；改用 **PID 变更 + health** 作为 GREEN，反事实 **owner 不变** 作为 RED。两跑制 = RED（owner 不变断言抛 AssertionError）/ GREEN（PID 变 + health 200 通过）。
> **共享面口径**：本窗 8770 owner 为空（缺席），`shared-untouched` **仅对 4096 有效**；**8770 不可判定**（不得以「前后都为空」冒充 untouched）。
> **证据**：`b4/live_si/{si_l5_c.json,si_l5_c_bridge.json}`；`b4/closure/summary.md §1.3`。
