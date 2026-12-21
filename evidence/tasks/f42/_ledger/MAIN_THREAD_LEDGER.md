# f42-tui-surface · 主线程委派台账（append-only）

> 写者 = 主线程（Zero/lelouch，f42 权威支线）。子代理只读。
> 注意：`.eureka/.anchors/**` 归 Homura，四锚状态回写走 anchor 通道，不在此文件。

## 断面 1（2026-11-26）：W1 + W2

| 项 | 值 |
|---|---|
| 授权 | 人类 2026-11-26「授权你为 f42 权威支线，全面推进 tui 工程构筑」 |
| 四锚 | `.eureka/.anchors/specs/f42-tui-surface/`（FIXED v2.1 gen1，human [V] 批准并固定） |
| 主线程前置勘察 | module16 不存在；cargo 1.99.1/rustc 1.99.1 可用；ratatui 0.30.2+crossterm 临时目录实测可编译；8770/23336/5173 未监听；avail≈13913MB；git main 无 commit（V=0） |
| Phase1 lead（中层） | `ses_dec415251ffeWSkHwn4sTNSEC8`（state=completed，停 W3 前） |
| 叶 P1.1 | `ses_dec3ae538ffeKNarIGwacvcg3Z` |
| 叶 P1.2 | `ses_dec3ab813ffeC9WDEV8PeuQS2r` |
| 叶 P1.5 | `ses_dec3a8b53ffek6t9pw6C70P8sC` |
| 叶 P1.3 | `ses_dec303717ffek3pza8uFy4HF37` |
| 叶 P1.6 | `ses_dec301396ffeVChhpN376i6kqj` |
| 叶 P1.7 | `ses_dec2fef44ffeyl4dCO8dNBo5gu` |
| 主线程独立核对 | `cargo build --release` OK；`cargo test` = 87 passed / 0 failed（独立复跑）；冻结三文件 sha256 与 FREEZE.json 一致；`public/`+`.eureka/` 近 3h 零写入 |
| 发现并已登记的不一致 | ① FREEZE.json exe 记录 120320B/B22A40… 过期，实测 1,970,176B/4EE7B7…；② `.trae/specs/工程目录拓扑.md` 仍有 2 处写「15 个总数」（应为 16） |
| 三值（主线程判断） | P1.0 = 已闭合（自身判据，通道 B 未涉及）；P1.1/P1.2/P1.5/P1.3/P1.6/P1.7 = 未闭合（通道 B 无装置 / 待接线 / [V5]）；Phase 2 = 当前不可判定（gated） |
| 未决人类裁决点（已集中提呈） | [V6] SurfaceMode 定稿 / [V5] surface public 契约 s0601 / 通道 B 装置授权 / MDLT recipe 登记路线 |

## 断面 2（2026-11-26）：续接 = seam 接线 + 残差 + W3 预备

| 项 | 值 |
|---|---|
| 续接 lead | 同一 `ses_dec415251ffeWSkHwn4sTNSEC8`（task_id 续接） |
| 主线程裁决 R1 | 一次性解冻 `src/app.rs`（Cargo.toml/main.rs 保持冻结），加 composer/command/modal/cluster_tree 调用点；FREEZE 追加 v2 区段（append-only） |
| 主线程裁决 R2 | `BridgeClient::disconnect_stream()` + retarget 调用 + 红先证 |
| 主线程裁决 R3 | P1.4 按 spec §16.1 实现，三值保持 `未闭合`（等 [V6]） |
| 本轮停止边界 | 不做通道 B 活测；不写 cherry；不写 public/.eureka；P1.8/P1.9 未开 |

## 断面 3（2026-11-26）：契约观察 + 装置 + recipe 登记

| 项 | 值 |
|---|---|
| GN-004 观察 P1.5 契约 | `ses_dec18b5d1ffePfWouxg9yaRPwC` → **警示放行（CAUTION-PASS，无硬阻断）** + H-a(payload 夹带)/H-b(双源锁)/H-c(落盘三件套) |
| 装置/活测 lead | `ses_dec185f12ffe8tPWql7jQlPGtk`（dev-11 拉起；B1/B2/B3/B5 有果，B4/B6 BLOCKED，缺陷 D1–D6） |
| 装置叶 C（ConPTY 手法） | `ses_dec1574e8ffeUV7HqHUgn5GAjn` |
| recipe 登记叶 | `ses_dec182982ffePmOSYi0SUD7Ajy`（14 manifest + recipes.yaml append；结构闸门 14/14） |
| 装置态 | `dev-11` / offset 11：vite 5184 / cdp 9344 / api 23344(+1) / 桥 8770 / 核 23336 / HSG 8779；ready；**保留运行** |
| 活测结果摘要 | P1.1 流式 PASS（真实 provider `deepseek-flash`，屏现 `OK42`）；P1.3 功能 PASS；P1.4 模式三分 PASS，root 真实裁决 BLOCKED；P1.6 PASS；P1.5 后端口 BLOCKED（未 bind）；P1.7 树 BLOCKED（无数据路径） |
| 事故登记（D1 复发） | 主线程执行 provider 前置检查时 `ConvertFrom-Json` 失败导致 `opencode.json` 全文回显（含 DeepSeek key 明文）。与 current-note 风险 D1 同源；**建议轮换该 key**；本回合后不再触碰该文件内容 |
| recipe id 口径更正 | MDLT 冻结 schema 禁点号 → 归一为 `f42_p11`…；版本 `0.1.0`；人类 2026-11-26「接受归一 + 写变更」 |

## 断面 4（2026-11-26）：缺陷修复（D2–D6 + 契约三加固）

| 项 | 值 |
|---|---|
| 执行 | Phase-1 lead 续接 `ses_dec415251ffeWSkHwn4sTNSEC8`（inline，无新委派） |
| 结果 | D2 吞吐 PASS（`/retarget` 28 键 ≤3s，3/3）；D6 prompt 发送 PASS；D3 后端口 bind PASS（`127.0.0.1:2361` + 双向 + decision 拒绝）；D4 树数据 PASS（真实会话驱动）；D5 端到端 root 裁决 **BLOCKED** |
| 契约加固 | H-a payload 保留名封禁 + 反例红先证；H-b `consistency_lock.py`；H-c 落盘三件套齐 |
| 构建 | `cargo test` 110 → 116 passed；exe 2,199,040 B；`Cargo.toml`/`main.rs` 冻结未变；`app.rs` freeze_v3/v4（主线程授权） |

## 断面 5（2026-11-26）：人类裁决（集中）

| # | 裁决 |
|---|---|
| [V6] | 批准，按 spec §16.1 定稿 |
| [V5] | 批准；「直接治理授权。GN-004观察，直接Geass写入」 |
| 通道 B 装置 | 授权启动完整 dev + 要求真实活测手法记录留痕（供后续 MDLT 增强） |
| recipe 登记 | 直接授权；「实践过后没问题后再对 MDLT 关于 tui 部分手法进行增强」 |
| P1.9 | 人类明示从未提出「多标签」；按原意修正 = GUI 一键拉起 + 恒 spawned + 可见标记 + 裁决通道关闭 |
| cherry [V3] | 按推荐最小集批准（7 文件） |
| recipe id | 接受归一 + 写变更 |

## 断面 6（2026-11-26）：契约落盘 + 锚点 v2.2 + cherry 写面 + 产品侧补口

| 支 | 结果 | task_id |
|---|---|---|
| Homura 四锚 v2.2 | spec v2.2 / gen2；P1.9 语义修正 + recipe id 归一；5 项残留待清 | 当前不可判定（task 返回未显示 id） |
| Geass 契约落盘 | `public/schema/surface/{surface_protocol.schema.json,CHANGELOG.md}` 1.0.0 + 根 CHANGELOG append + landing 证据 | 当前不可判定（同上） |
| cherry 写面 | 6 文件（IpcChannel.ts 未改，理由 = `.js` 才是运行时权威且未授权）；定向 vitest 14/14 | 当前不可判定（同上） |
| Phase-1 产品侧 | spawned 标记 + 裁决关闭 PASS；深链载荷 PASS；D5 再试仍 BLOCKED；116 tests | `ses_dec415251ffeWSkHwn4sTNSEC8` |
| 主线程独立核对 | 契约 `x-version 1.0.0` + payload 守卫 + 一致性锁 PASS + landed 8/8 合法/7/7 非法；冻结未变；dev-11 五端口在听；cherry 并发写者非本支线（mtime 02:59/03:01 vs 我方 03:17–03:21） | — |

## 断面 7（2026-11-26）：通道 B 收口 + E1/E5 + 起源判定裁决

| 项 | 值 |
|---|---|
| Holem 清理 | 四锚 v2.2 残留清理（point→underscore 全归一；FIXED verification 改如实口径）`ses_debd2149fffe2GoBl1EyEUyXKC` |
| 通道 B 收口 | 装置 lead `ses_dec185f12ffe8tPWql7jQlPGtk`：L1(P1.5/FC4) **PASS**；L2 段2/3/4 PASS / 段1 FAIL(E1)；L3(P1.9) BLOCKED→FAIL(E5)；L4 **证伪**「prokaryon 无 permission 生产者」；P1.7 真实子会话树 **PASS**；叶 L4 `ses_debd1526affeefOhaETt9MW1jO` |
| 类型检查 | `ses_debd1b9feffed0mrDXJNr2FA8K`：定向 tsc PASS（node 10.8s / web 24.7s），修 1 处 logger 类型；CLI 参数双向一致 |
| E1/E5 修复 | `ses_de9e9644affegTDOYh0QetvJU7`：E1 `ProtocolClient.ts` 抽 plan 纯函数、第二次注册只在 packaged；E5 `detached:false` 实测存活 6s + `surface_mode=spawned`；定向 22 tests 绿 + 5 反事实红；重建 14.6s |
| 人类裁决（第二/三轮） | E1 追加授权 `ProtocolClient.ts`（第 8 文件）；E5 形态 = 新开独立控制台；**SurfaceMode 改为「起源判定」**：终端直起 / GUI 人点 = root（TUI 内 question 框裁决，不新增组件）；命令信号 / TUI 内命令 / 管道 / SSH = spawned；agent 完全模拟人类启动 = 豁免（无硬件不可挡） |
| 口径影响 | v2.2 的「令牌+控制台」与 P1.9「拉起恒 spawned」被取代 → Homura v2.3（gen3）；模块16 起源判定 + GUI 起源令牌；cherry launcher 改 `--surface-origin human:gui` |
| 事故/偏差 | dev-11 重启时 `start_dev --stop` 连带杀掉本实例 standalone 桥（8770 短暂 FREE，核未重启）；E1E5 修复期间桥曾离线；均已记录 |
