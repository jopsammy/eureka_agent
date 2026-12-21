# round6 · STATUS

## 整改（白名单/零触碰）—— 已闭合
- 白名单 PID：480,5284,8768,14012,23964,28928,30200（我 spawn 的 kernel/bridge/guard/dev + 按端口识别的 owner）。ound6/pids_whitelist.json。
- 清理**只按该白名单** 	askkill /PID <n> /T /F，**无正则/无进程名**。
- ps_before.json / ps_after.json：**8772=6184（外来 u0_http_bridge）前后不变**；23333(10524)/23336/8770/4096 前后不变；我的 23334/8782/5237/9397/23397 收尾全 FREE。

## --script 口径（B）—— 见 adapter_script_arg.md（resolve_argv L1049-1067）

## A0 采样（C）—— 部分突破，post_idle 仍缺
- 修通后首例 --cases 1：40=PASS, wall=66.6s，**
eedle_found=2（注入成功！）**，agent 真跑（bash ping→session.terminal reason=interrupted cause=user_interrupt），canonical=2, dom_hits=1, process ok。
- **但 observation.raw_bytes=0 / stages_n=0 → 	_frame_emit 空 → post_idle=null → valid=false**（polls:0）。
- 判读：probe 侧注入/agent/终止均成立；缺的是 un_e14 从 DEV_LOG 切窗挖 F20 terminal frame / F02R9B 行 = 0 字节 → 说明 dev 主进程 F20 诊断行未进 DEV_LOG 那个文件（DEV_LOG 路径与 dev 实际 stdout 落点不一致，或本实例 F20 diag 未开）。**这是下一窗单点**：对齐 DEV_LOG 与 dev stdout 实际落点后即可得 post_idle。
- A1 未跑（A0 post_idle 未成）。

## 端口 owner（D）
| 端口 | 前 | 后 |
|---|---|---|
| 23334 隔离核(8768) | 起 | FREE |
| 8782 我的桥(480/guard14012) | 起 | FREE |
| 8772 外来(6184) | BUSY | **BUSY（未动）** |
| 5237/9397/23397 dev(30200 tree) | 起 | FREE |
| 23333(10524)/23336/8770/4096 | — | 未动 |

## 元纪律
- 严格白名单清理、before/after 快照、8772/6184 与共享面零触碰（已证）；未改原 harness；未伪造（post_idle 如实 null）；未写 current-note。
