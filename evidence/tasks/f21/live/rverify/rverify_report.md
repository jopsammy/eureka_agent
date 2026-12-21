# F21 活测统一批 · part A 报告（rverify）

> 角色：F21 活测统一批 part A subagent（不重启基线 / 新 spawn 实例自带新码）。
> 日期：2026-10-06 19:00~19:21（本地）。工具链：page 级 WS（r5/r3 风格）+ playwright（pw_lib/pw_e2lib，trusted 输入）+ b2_lib/b2r_lib（端口谱/进程谱/连坐/清场）。
> 环境：基线四口 5173/9333/4096/8770 在线（人类 F20 会话并行活跃，全程零扰动）；基线页面 `http://127.0.0.1:5173/#/agents`，loadedAt=19:01:52（A/B 全程 load_id 稳定；页面 19:19:10 于 B 结束后自行 reload——非本批脚本动作，登记观察）。
> 安全纪律：不发消息 / 不改配置 / 不 reload / 不导航；面板开合探针自开自关；BP 只 claim UI 控件。收尾还原核对 `restore_state.json`（modal/panel/tooltip/idePanel 全 absent）。

## A. 基线欠帧三案 + R3 视觉复核 —— 四案全绿

| 案 | 三值 | I7 器械自检 | I8 红先证（两跑制，期望 AssertionError） | GREEN 正向断言 | 帧 |
|---|---|---|---|---|---|
| **R5 灯牌** | 已闭合（绿） | status-bar 命中 1；灯牌锚点命中 1（evaluate 响应到达） | ①断言灯牌数==0 反事实 → raised（实际 1）②断言旧长文案在场 反事实 → raised（`编辑已锁定/人类可编辑/状态源不可达` 命中=[]） | 灯牌恰 1（gate=1/unknown=0）；文案∈{锁定,可编辑,未挂载} 且 ≤4 字（实际「可编辑」）；旧长文案零常驻；cause 走 `data-cause`/title 不常驻（data-root=d:/eureka_agent） | `r5_badge_frame.png`（单枚 icon+短字胶囊，单行）+ `r5_full_frame.png` |
| **R6 搜索 README.md** | 已闭合（绿） | 输入框命中 1 非 disabled；注入回读 `README.md`（注入类自检） | ①命中数==0 反事实 → raised（实际 200）②文件名 chip==0 反事实 → raised（实际 173） | 结果列表在场（data-count=200）；**首位命中 = 根 `README.md`（文件名匹配 chip）**；含 173 个文件名 chip；统计头「180 个文件 · 200 条命中」（data-truncated=true） | `r6_search_frame.png`（结果含路径/统计/chip）+ `r6_full_frame.png` |
| **R1-A 终端折叠/最大化** | 已闭合（绿） | 折叠头命中 1；最大化钮命中 1 | ①折叠头==0 → raised ②最大化钮==0 → raised | 点折叠 → `data-collapsed=true` + fold-body `data-folded=true` + 终端 stub 保挂载（data-folded=true 时 `ide-panel-terminal` 仍在 DOM）；再点复原 → false/false；最大化钮在场（`data-maximized=false`、title=最大化终端） | `r1a_expanded_frame.png`（▾ 终端 + 攞大钮 + 体区）+ `r1a_collapsed_frame.png`（▸ 终端 + 攞大钮 + 体区隐） |
| **R3 视觉复核（波普尔式）** | 已闭合（绿） | chain 命中 1；藏钮命中 1；tooltip 锚点命中 1；矩形入视口 | ①断言 popup zIndex==1070（修复前旧值）→ raised（实际 1250）②断言顶层命中不在 tooltip（=被面板遮挡，修复前真）→ raised（实际命中在内） | **elementFromPoint(梗文案区) 顶层命中 = tooltip 内部**（非面板内容）；popup `.ant-tooltip` computed z=1250；梗文案「千万不要点这个按钮（…你确定你认识它？）当前实例：dev-default · dev」；Esc 关闭 → panel 与 tooltip 均退场（未点击钮） | `r3_full_frame.png` + `r3_tooltip_crop.png`（梗文案浮于面板内容之上） |

判据视觉级注释（R3）：round1 曾因 z 读取节点错位（读到 `[data-eureka]` 内部内容 div = static/auto，未读 antd popup 根）产生**器械假红**——round1 证据原文保真另存 `a_part_r3_round1_instrument_false_red.json`，round2 校正后绿（`a_part_r3.json`）。
R5/R1-A 首轮帧裁剪过窄（仅折叠头、区块曾错位），round2 重取整行帧（`a_part_r1a_round1_narrow_clip.json` 保真旧帧记录）。
现场不可复现修复前态 → 红先证以「反事实断言（期望败）+ 修复前态断言（期望败）」双枚留证；修复前红侧历史证据 = 通道 A（`test_reports/f21/r5/red_module8.txt` 7/7 红 等，见各变更档）。

## B. obs⑧：自迭代点火 → api 43333 专项 —— 核心全绿（kernel 懒拉起腿：当前不可判定）

| # | 断言 | 三值 | 实证 |
|---|---|---|---|
| 1 | I8 红先证：点火前 EXP 五口全监听（反事实必败） | 已闭合 | raised ×2（red_all：`actually_listening` 全 False） |
| 2 | 暗红钮→二次确认弹层→「我意已决，点火」真 spawn | 已闭合 | toast「已点火 self-iteration-20000（pid 3248），日志 …start_dev_self-iteration-20000.log」；弹层取证 `obs8_confirm_modal.png` |
| 3 | **api 43333 LISTENING（核心）** | **已闭合** | UP @+34.6s（`obs8_spawn_poll.json`） |
| 4 | vite 25173 / cdp 29333 / bridge 28770 LISTENING | 已闭合 | UP @+15.8s / +23.9s / +2.2s；bridge=自迭代独占 base+20000 |
| 5 | kernel 24096 懒拉起 | **当前不可判定（器械时序）** | 新实例 fresh 数据根 → 首窗为 onboarding（`obs8_new_instance_window.png`）→ `kernel.ensureReady()` 单次调用（+10s）返回显式可重试错误「Provider 配置暂时不可读，请重试（Timeout waiting for Redux store to be ready）」；实例已按纪律关闭，无补验（spawn 预算 1/1） |
| 6 | runtime_ports_self-iteration-20000.json 全对 | 已闭合 | `{vite:25173, cdp:29333, api:43333, kernel:24096, bridge:28770}`；instanceTag/spectrumOffset=20000 全等 |
| 7 | 实例日志 apiServer enabled 链 | 已闭合 | `[ApiServerConfig] Spectrum instance first boot: seeded apiServer defaults (enabled=true, spectrum port) { port: 43333 }`（`obs8_instance_log.json`） |
| 8 | 实例数据根（E61 深隔离） | 已闭合 | `.eureka-self-iteration/self-iteration-20000/`：opencode-data/cache/config/state 四根 + userData 全备（xdg_ok=true） |
| 9 | 基线连坐：≥3 采样 alive + owner 恒定 | 已闭合 | **8 采样**（S0~S7）5173:5168 / 9333:21836 / 4096:32164 / 8770:23168 全程 alive、owner 零漂移（owner_anomalies=[]） |
| 10 | 受控关闭 + 零残留 | 已闭合 | kill_tree(3248) → 五口全释放；进程谱清零（排除并行批 3 进程后 instance_residue=[]）；`out-offset-20000`+`.vite-offset-20000` 已清；实例数据根已清；runtime_ports 文件已清 |
| 11 | api 行为探针（加证） | 已闭合（附瑕疵） | `GET /api/health` → **404**（健康路由实为 `/health`，`app.ts:88`；404=HTTP 应答，反证服务在场应答；URL 口径为器械小瑕） |

## 异常登记（全量）

1. **器械假红（R3 round1）**：zIndex 读自 `[data-eureka]` 内部内容 div（static/auto），未读 antd popup 根（.ant-tooltip=1250 承载节点）→ round1 误报；round2 校正。原文保真：`a_part_r3_round1_instrument_false_red.json`。
2. **判据提取键名错位（obs8.py 初版）**：greens 从 step 摘要读 `first_up_s`/`artifacts` 键错位 → 多项假红；按 dump 原文复算（`obs8_recompute.py` → `obs8_final_verdict.json`），修正后核心全绿。
3. **kernel 腿当前不可判定**：ensureReady 单次调用遇 Redux-not-ready（产品显式可重试态）；新实例 fresh 数据源处于 onboarding 首窗。建议后续批：实例主窗过 onboarding 后重试或等待 store ready 再拉 kernel（非谱/env 违例——runtime_ports 谱值 24096 正确）。
4. **/api/health → 404**：正确路由 `/health`；器械 URL 口径小瑕（服务在场由 404 反证）。
5. **进程树快照 evidence gap**：tree_n=2（bridge+npm）而 taskkill /T 实际到达更深树（4+）；`owners_in_tree` 检查含空集真空假（kernel:True 为 `[]⊆` 恒真）——不影响「五口释放 + 无实例残留」结论；未来批建议杀前取新快照。
6. **residue 3 进程归因**：`w6_p1p2.py`（F20 批）/ `e9_nest_live.py`（F19 批）/ playwright driver——并行批进程，非本实例。
7. **页面 reload 环境事件**：19:01:35/19:01:52 两次（A 开跑前）、19:19:10 一次（B 结束后）——非本批脚本动作（最后写操作 19:18:33）；A/B 全程 load_id stable，证据不受影响。
8. **基线欠帧口径**：R5 曾「现场呈旧 dist/面板未开」不可截取（R5 变更档 §第五章登记）——本批页面已于 19:01:52 携带新 dist 加载，欠帧全部补取完成。

## 证据路径清单（test_reports/f21/live/rverify/）

- 结果：`a_part_summary_final.json`（A 四案终版）、`obs8_final_verdict.json`（B 终判复算）、`obs8_result.json`（原始）、`restore_state.json`
- A 明细：`a_part_r5.json` / `a_part_r6.json` / `a_part_r1a.json` / `a_part_r3.json`（+ `a_part_r3_round1_instrument_false_red.json` 保真）
- A 帧：`r5_badge_frame.png` / `r5_full_frame.png` / `r6_search_frame.png` / `r6_full_frame.png` / `r1a_expanded_frame.png` / `r1a_collapsed_frame.png` / `r3_full_frame.png` / `r3_tooltip_crop.png`
- B 证据：`obs8_ports_before.json` / `obs8_toast.json` / `obs8_spawn_poll.json` / `obs8_runtime_ports.json` / `obs8_instance_log.json` / `obs8_data_root.json` / `obs8_process_tree.json` / `obs8_zero_residue.json` / `obs8_confirm_modal.png` / `obs8_new_instance_window.png`
- 脚本：`a_part.py`（A 四案）/ `a_r3_only.py` / `a_r1a_only.py`（重跑器）/ `obs8.py`（B）/ `obs8_recompute.py` / `a0_recon.py`、`a0b_recon2.py` / `restore_state.py`

## 三值总结

- **A 四案**：全部 `已闭合（绿）`（I7 器械自检 + I8 红先证两枚/案 + 正向断言全绿 + 帧齐）。
- **B obs⑧**：核心 `已闭合（绿）`——**api 43333 LISTENING 实证 @+34.6s** + vite/cdp/bridge + runtime_ports 全对 + apiServer enabled 链 + 基线 8 采样连坐全绿 + 零残留全清；唯一 `当前不可判定` = kernel 24096 懒拉起腿（器械时序，归因见异常 3）。
