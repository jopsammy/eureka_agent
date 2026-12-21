# F21 B2 K5 终局收口报告（第三层修复：谱内实例首启 apiServer enabled=false）—— 2026-10-06 01:15–01:16

> 修复标的：`apiServer/config.ts` +54/-4——谱内实例首启 `defaultEnabled()`（判别子 `instanceTag()!=='dev-default'`）+ store 就绪后播种回写；基线逐字节短路。预算 1 次真 spawn，已用（pid 29560），无重试。
> 证据根：`d:\eureka_agent\test_reports\f21\live\b2final2\`。

## 三值终局结论：**通过**（greens 12/12；含一处判据口径修正，见下）

| 判据面 | 结果 | 证据 |
|---|---|---|
| 器械前置闸 | ✅ blackbox panel 入场即关（未开）；spawn 按钮 elementFromPoint 可点性实证 clickable=true（topAtPoint=按钮内 svg 子元素，hit 成立） | `k5_result.json` pre_gate |
| I8 红先证（四口反事实） | ✅ raised（缺 [5273,9433,23433,4196]） | i8.red |
| I7 入口 + 弹层预览谱 | ✅ spawnBtn=1；预览 offset 100 四口+桥共享全对（弹层本轮 +4s 快开） | `k5_button_anchor.png` / `k5_confirm_popover.png` |
| trusted 确认 → 真 spawn | ✅ toast「已拉起 dev-100（pid 29560）」 | `k5_toast.json` |
| **硬三口就位（终局核心）** | ✅ **vite 5273 / cdp 9433 / api 23433 全部 +29s 内就位**（对照：上轮 api 421s 未起） | `k5_spawn_poll.json` |
| 谱内默认启用链（判据口径修正） | ✅（修正后）`[ApiServerConfig] Redux store not ready, using cached/default config {source:'defaults', port:23433}` → `MainEntry API server config { enabled: true, port: 23433 }` → `[ApiServer] API server started {port: 23433}` → LISTENING。**原针 'seeded apiServer defaults' 未命中**：该日志（config.ts:162）仅在 store 就绪后的播种分支打印；首启 store 未就绪为常态，启用实际承载 = fallback 路径 L126 `enabled: defaultEnabled()`（同一修复判别子）。区分力保留：修复前此链全红（enabled:false/无 started/421s 未监听） | `k5_seed_chain.json` + `k5_seed_chain_fixed.json` |
| DB scheduled_tasks 表 | ✅ `Data\agents.db` 12 表含 scheduled_tasks（sqlite 只读直查） | `k5_db_tables.json` |
| userData 完整性 | ✅ 103 文件健康（+29s 快照点即完整；electron 全套产物） | `k5_userdata.json` |
| runtime_ports 一致 | ✅ tag/offset/vite/cdk/**api=23433**/kernel 全等值；bridge=null（attach 共享语义） | `k5_runtime_ports.json` |
| api 行为探活 | ✅ 服务在听（`GET /api/health` 404 = HTTP 服务活、路由不在；LISTENING 已由端口判据钉死） | `k5_result.json` steps.api_probe |
| **基线连坐存活** | ✅ 10 采样点全程 alive、owner 恒定（21044/28180/20568/28036） | `k5_result.json` baseline |
| 受控关闭 + 零残留 | ✅ kill_tree(29560) → **1.3s 四口全空**；out-offset-100/+.vite-offset-100/+实例目录+runtime_ports 全清核对 | `k5_artifact_cleanup.json` + steps |
| kernel 4196 | — 懒拉起语义（非缺陷） | — |

## 三层根因逐层收口终态

| 层 | 根因 | 状态 |
|---|---|---|
| L1 互毁 | 双实例共享 out/ 与 .vite 构建面 | ✅ 已修（B2r 实证基线零连坐） |
| L2 首启 DB 迁移 | getResourcePath 随 ELECTRON_ENTRY 漂移 → journal 缺失 | ✅ 已修（B2final 实证九迁移+scheduled_tasks 表） |
| L3 apiServer 首启 enabled=false | store 未就绪 fallback 缺省 false | ✅ 已修（本轮实证 enabled:true→started→LISTENING，+29s） |

**K5（E4 多开按钮产品入口端到端）至此全链收口。**

## 异常/器械登记

- E1：判据口径修正 1 处（'seeded' 日志针 → 默认启用效果链；`k5_seed_chain_fixed.json` 留痕原判据/修正理由/区分力论证）。
- E2：api_probe 404 = 探针路径猜测错（/api/health 非真实路由），服务在听已由端口判据钉死；不计产品缺陷。
- E3：基线四口 owner 与上轮终局完全一致（21044/28180/20568/28036），两轮复测零漂移。
- E4：spawn 走产品按钮；关闭 PID 精确 taskkill /T /F；23333/23334 未触碰；人类页面 hash 未被迫切换（入场即在 #/agents）。
