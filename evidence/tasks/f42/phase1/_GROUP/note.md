# f42-tui-surface · Phase 1 组级 note（_GROUP）

> 角色：Phase 1 组级 lead（中层语义层）。持有 Phase 1 组级契约、组内调度、残差与三值状态。
> 纪律：不越级宣称闭合、不写 `.eureka/**`／`public/**`／`current-note.md`、不 git 提交、不启停共享核/桥。
> 断面：**W1 + W2 已完成，按指令停在 W3 之前。**

## 〇、四锚已读（强制记录）

- 四锚已读: `spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md` / `FIXED.json`
  - 路径：`D:\eureka_agent\.eureka\.anchors\specs\f42-tui-surface\`
  - 时间：2026-11-26（本断面开工时）
  - 版本：FIXED v2.1 gen1（fixed_at 2026-11-26T01:20:22+08:00，fixed_by Homura）
- 逐份读原文（非摘要）。

## 一、组级契约（本 lead 冻结）

- **C1 单写冻结**：`Cargo.toml`/`src/main.rs`/`src/app.rs` 由 P1.0 单写冻结，sha256 落 `p1_0/FREEZE.json`；后续点不得改（需改 = 收回闸门包给主线程）。**全程复核：sha256 保持与 FREEZE.json 逐字一致（三个波次后均未变）。**
- **C2 扩展点**：P1.0 预建全部 `mod` + stub；`app.rs` 固定调用点；后续叶只填自己目录。
- **C3 三值 + 证据**：每点 `p1_x/VERDICT.md`。
- **C4 红先证（两跑制）**：RED 反事实先证能红，再 GREEN。
- **C5 写面白名单**：`modules/模块16_TUI终端面/**`、`test_reports/f42/**`、变更档、拓扑 module16 区段。
- **C6 禁止**：不写 public/.eureka/cherry/F702 面/其他 modules/current-note；不 git；不启停共享核/桥；不按进程名清场。
- **C7 资源/循环**：单轮 ≤5min；脚本 deadline；avail≥6144MB、RSS≤1GB；子进程无窗。

## 二、勘察现实（已复核）

- `modules\模块16_TUI终端面` 原不存在 → P1.0 从零建。
- cargo/rustc 1.99.1 可用。
- 8770 桥未运行、无 runtime_ports*、4096/23336/5173/9339 未监听 → **通道 B 无装置**（全 W1/W2 一致）。
- avail ≈ 13957 MB（≥6144 通过）。git main 无 commit（V=0）→ 回退=删目录。

## 三、波次执行进度（三值）

| 点 | 判据 | 三值 | 关键结果 | 证据 |
|---|---|---|---|---|
| A1 变更档 | rules-6 | 已闭合 | 变更档落盘（status 修复中） | `.trae/documents/20261126_模块16_TUI工程构筑.md` |
| A2 S11 登记 | spec §十(3) | 已闭合 | 拓扑 v8：15→16 + 目录树 + 所有权行 | `.trae/specs/工程目录拓扑.md` |
| A3 证据骨架 | — | 已闭合 | 8 目录建 | `test_reports/f42/phase1/{...}` |
| **P1.0** | FC1 | **已闭合**（自身判据） | release 34.20s；exe 120320B(0.115MB) 单文件；`--version`=eureka-tui 0.1.0；冻结 sha256 在案；RED/GREEN 成立 | `p1_0/{FREEZE.json,VERDICT.md,red_run.log,green_run.log,verify_p1_0.py}` |
| **P1.1** | FC1 | **未闭合**（FC1 整体；本叶"固定帧回放"项已闭合） | bridge 11 tests pass；RED/GREEN 成立；通道 B 当前不可判定 | `p1_1/VERDICT.md` |
| **P1.2** | FC1 | **未闭合**（FC1 整体；本叶"CJK 快照"项已闭合） | 20 UI tests pass；opencode TUI pin=`@opencode-ai/tui` v1.18.11 / commit 1882c33；通道 B 当前不可判定 | `p1_2/{VERDICT.md,OPENCODE_TUI_PIN.md}` |
| **P1.5** | FC4 | **未闭合**（FC4 定稿需 s0601+[V5]） | protocol 13 tests pass；8 类 allowlist、decision.* 拒绝；schema 草案落证据面未写 public | `p1_5/{VERDICT.md,schema_draft/}` |
| **P1.3** | FC2 | **未闭合**（FC2 需真实输入活测+接线） | composer/command/modal 27 tests；通道 A 状态机绿；接线 seam 待裁 | `p1_3/VERDICT.md` |
| **P1.6** | FC5 | **未闭合**（FC5 真实两桥活测未做） | retarget 5 tests；结构+旧 endpoint 探活证"不终止"；通道 A 绿 | `p1_6/VERDICT.md` |
| **P1.7** | FC6 | **未闭合**（FC6 真实子会话活测+接线未做） | cluster_tree 11 tests；只读 grep 0 命中；通道 A 绿 | `p1_7/{VERDICT.md,readonly_grep.log}` |

**集成复核（组 lead 亲自，W2 后）**：全量 `cargo build --release` 14.58s 成功；全量 `cargo test` = **87 passed / 0 failed**；`--version`=eureka-tui 0.1.0；冻结三文件 sha256 **未变**（C1 被全波次遵守）。

## 四、下游委派台账（task_id 逐字，来自 task 工具返回）

| 点 | subagent_type | description | actual task_id | 状态 |
|---|---|---|---|---|
| P1.1 | general | P1.1 BridgeClient | `ses_dec3ae538ffeKNarIGwacvcg3Z` | 已完成 |
| P1.2 | general | P1.2 UI render | `ses_dec3ab813ffeC9WDEV8PeuQS2r` | 已完成 |
| P1.5 | general | P1.5 surface backport | `ses_dec3a8b53ffek6t9pw6C70P8sC` | 已完成 |
| P1.3 | general | P1.3 input/command | `ses_dec303717ffek3pza8uFy4HF37` | 已完成 |
| P1.6 | general | P1.6 retarget | `ses_dec301396ffeVChhpN376i6kqj` | 已完成 |
| P1.7 | general | P1.7 read-only tree | `ses_dec2fef44ffeyl4dCO8dNBo5gu` | 已完成 |

## 五、残差 / 接口 seam（汇总上报主线程）

1. **UI 接线 seam（需主线程裁决，是 W3 前最主要结构项）**：`run_terminal`（P1.2 的 `layout.rs`）与 `App::tick()`（冻结 `app.rs`）**无** composer/command/modal/cluster_tree 的实例与调用点。本轮所有叶均按纪律**未越界改冻结/P1.2 文件**，故这些模块目前是"已实现 + 单测绿"，但**尚未接入界面 loop**。两条可选路径：(a) 解冻 `app.rs` 增加输入/树调用点并重新 FREEZE；(b) 在 `layout.rs` 加钩子（但 layout.rs 属 P1.2 已完成文件，需再派使能点）。→ 主线程裁决。
2. **P1.6 retarget 残差**：`BridgeClient` 私有 `stream`（P1.1 域，P1.6 禁改）不被 retarget 清空 → 切桥后 `poll_events` 可能继续读旧桥流直到 EOF（"指向已切、旧流未断"）。需 P1.1 增 `disconnect_stream` 钩子或 Phase2 处理。
3. **P1.3 `/mode` 语义残差**：当前仅切显示标签，不改真实 `SurfaceMode`；是否允许影响实际模式属 [V6] 范畴，接线时由人类裁决。
4. **P1.1 SSE/TX4 残差**：SSE 读超时后可续读性未实测；TX4 14 字段无冻结正本，展示子集可能与 P2.4 canonical 定稿不一致（T4 后对表）。

## 六、诚实边界（滚动）

- **通道 B（连桥活测）全 W1/W2 = 当前不可判定**（8770 未运行 + f42.p1x manifest 未登记 + 无人终端/第二实例）。所有点**只有通道 A 证据**。
- **未做 / 未验证**：真实桥活测、真实终端交互截图、跨进程 surface 联通（仅同进程 loopback）、真实双桥 retarget、真实子会话树。
- **猜测**：TX4 字段语义、SSE 续读行为、opencode TUI commit 与版本 tag 强对应、`SessionRef` 第三字段语义。

## 七、停点声明

- 已停在 **W3 之前**。W3 的 P1.4 需 [V6]、P1.8/P1.9 需 cherry token（[V3]）、P1.5 定稿需 s0601+[V5]——均属人类裁决点，本 lead 不自行推进。

## 八、本轮断面（2026-11-26 第二轮：R1/R2/R3 + T5/T6 + 一致性修正）

### 8.1 执行（按主线程裁决）

- **T1**：`FREEZE.json` exe 区段改实测最终值 `1,983,488 B / 830A8226…569DA5`（保留 v1 120320 + 过期原因）；拓扑 2 处 `15→16` 修毕。
- **R1**：解冻 `src/app.rs` 一次性装配（`on_char/on_backspace/on_paste/submit_current_line/apply_intent/set_cluster/try_decide`）+ `layout.rs` handle_key/render_ui 接线；`freeze_v2` 记 old→new sha（`47417e…` → `cfd4af…`）；`Cargo.toml`/`main.rs` sha 未变。
- **R2**：`client.rs::disconnect_stream()` + `retarget.rs` 调用；红先证 RED=101 / GREEN=0。
- **R3**：`decision/**` 按 spec §16.1 三条件判定 + 负向（argv/stdin/后端口 decision.*）；三值未闭合（[V6]）。
- **T5**：P1.5 契约包（jsonschema draft-07 两跑 + SUBMIT_PACKAGE），未写 public。
- **T6**：cherry 写面提案（只读，未写 cherry）。

### 8.2 最终集成（组 lead 亲自复核）

- `cargo build --release` = 16.15s；`cargo test` = **107 passed / 0 failed**；`--version` = eureka-tui 0.1.0。
- 冻结：`Cargo.toml=35ac58…5ab8` / `main.rs=4bc703…3f6a` **未变**；`app.rs` 经 R1 重冻结为 `cfd4af8a…5a81`。

### 8.3 本轮委派台账（task_id 逐字）

| 点 | subagent_type | description | actual task_id | 状态 |
|---|---|---|---|---|
| P1.4 | general | P1.4 SurfaceMode | `ses_dec23decdffeNEfpFbPmn9BjN7` | 已完成 |
| T5 | general | P1.5 contract package | `ses_dec23bc5bffeLo5D9qkmFSwo5z` | 已完成 |
| T6 | general | T6 cherry proposal | `ses_dec239744ffeUbtIIcg7X0zzt1` | 已完成 |

### 8.4 三值（本轮末）

| 点 | 判据 | 三值 | 备注 |
|---|---|---|---|
| P1.0 | FC1 | 已闭合（自身）/ FC1 未闭合 | exe 值已修正 |
| P1.1/P1.2 | FC1 | 未闭合 | 通道 A 绿 |
| P1.3/P1.7 | FC2/FC6 | 未闭合（已接线） | R1 接线 + 107 tests |
| P1.4 | FC3 | 未闭合（等 [V6]） | 三条件判定+负向绿 |
| P1.5 | FC4 | 未闭合（等 s0601+[V5]） | 契约包就绪 |
| P1.6 | FC5 | 未闭合 | R2 残差已修 |

### 8.5 残差 / 诚实边界（本轮）

- **通道 B 全不可判定**（桥未起 + manifest 未登记 + 无人终端/第二实例）；本轮 R2 的 REAL 双桥、R3 的 REAL spawned 遇权限、P1.3/P1.7 的真实输入/子会话均未做。
- P1.4 条件(c) 控制父为环境标记近似（非完整 socket 父探测）；root 真实裁决提交未接线（Phase1 显式 gated）。
- P1.7 完整树面板独立渲染区域未做（仅 set_cluster + 计数显示）。
- 猜测（未变）：TX4 字段语义、SSE 续读、opencode pin tag 强对应。
- 未写 `public/**`、`.eureka/**`、cherry、其他 modules、`current-note.md`、git；未启停共享核/桥。

## 九、本轮断面（2026-11-26 第三轮：真实活测修复 D2–D6 + H-a/b/c）

- 装置：`dev-11`（offset 11，桥 8770，核 23336）**保留运行**，未停未重启。
- **D2 输入吞吐**：`client.rs` 改后台 SSE 线程（150ms 读超时 + 队列）+ `layout` 每轮 drain-all 事件；`/retarget`（28 键）模态 3s 内 **3/3 PASS**（修前 35s）。
- **D6 prompt 发送**：`create_session` + `post_prompt`；TUI 键入 prompt → 助手 `OK42` 上屏 **PASS**。
- **D3 后端口**：`from_cli` 装配 + 真 bind；`surface.observe → surface.state` 双向 + `decision.permission` 拒绝 **PASS**。
- **D4 只读树**：全局 SSE `session.created` → `ViewState.sessions` → `ClusterTree::build` → 右栏渲染；真实会话后 cluster 面板 **PASS**（只读）。
- **D5 root 裁决**：传输/根门/负向已实现并单测；**端到端 root 提交 = BLOCKED**（无可观测待决事件，未伪造）。
- **H-a/b/c**：schema `payload.propertyNames.not.enum` 封禁 + `protocol::check_payload`（RED/GREEN）；`consistency_lock.py` ALLOWED_CLASSES==schema enum（PASS/RED rc）；`SUBMIT_PACKAGE §9` 落盘三件套。
- **构建/测试**：`cargo test` **110 passed / 0 failed**；release OK；exe **2,121,216 B / 3208BE…641B93**；`Cargo.toml`/`main.rs` sha **未变**；`app.rs` 经 R1 授权再改 → `freeze_v3`（`0B4C215B…`）。
- **详细证据**：`_GROUP/round_live_fixes.md` + `_LIVE/evidence/{d2fix_retarget_1..3,d6_prompt,d3_probe,d4_probe}` + `p1_5/{GREEN_run.log,RED_run.log,hb_green.log,hb_red.log}`。
- **四值**：D2/D3/D4/D6 = **PASS**；D5 端到端 = **BLOCKED**；**未宣称任何 FC 闭合**。
- **诚实边界**：IME/paste/resize/鼠标/TX4 真实帧未物理测；SSE 断线续读未验证；D5 permission 事件是否经 TUI 全局 SSE 透传未证实。

## 十、本轮断面（2026-11-26 第四轮：T1 spawned 标记+裁决通道关闭 / T2 深链 / T3 D5 再试）

- **人类新裁决**：P1.9 语义修正（**不做多标签**；spawned 须**可见标记 + 裁决通道关闭（不注册/不装配）**）；P1.8 复用既有 GUI 深链；**[V6] 已批准**（spec §16.1 定稿）。
- **T1**：状态栏常驻标记 `SPAWNED · 无裁决通道（裁决请到 root 面）` / `ROOT · 可裁决` + 启动横幅 `[banner]`；`surface.state` payload 携 `surface_mode∈{root,spawned}`；spawned **不注册裁决键**（`layout::decision_keys_registered==false`）、**不装配 reply**、tick 清 pending。ConPTY 实拍 root(`t1_root`) / spawned(`t1_spawned`) 各 **PASS**；单测 `spawned_has_no_decision_keys_red_first`（RED `F42_P1R_RED` rc=101 / GREEN rc=0）。
- **T2**：新增 `ui/deep_link.rs` 产出 `eurekaagent://reveal?path=…&line=&lineEnd=&source=`（绝对路径校验 + 百分号编码；相对/空拒绝）；**Ctrl-O** 触发（裸 `o` 归输入），默认经 OS 协议处理器（`EUREKA_REVEAL_OPEN=0` 抑制）。ConPTY 实拍屏含 `[reveal] eurekaagent://reveal` **PASS**；单测两跑 RED rc=101。
- **T3**：D5 再试一次（真实桥 root，prompt→16s 观察→`a`）——**未观测到"裁决待处理"** ⇒ D5 端到端仍 **BLOCKED**（未构造出待决事件 / 订阅面是否透传未证）。
- **接口**：`_CHERRY/INTERFACE.md`（TUI 侧承诺已填；cherry 侧待 [V3] 回填）。
- **构建/测试**：`cargo test` **116 passed / 0 failed**；release OK；exe **2,199,040 B / 59F4AF…**；`Cargo.toml`/`main.rs` sha **未变**；`app.rs` freeze_v4（`0B4C21…`→`527BCA…`）。
- **四值**：T1/T2 **PASS**；D5 端到端 **BLOCKED**；**P1.4 未闭合**（FC3 root 真实提交 BLOCKED；[V6] 只解除门控，不替代 root 提交证据）；**P1.8 未闭合**（cherry token [V3]）。**未宣称任何 FC 闭合**。

## 十一、本轮断面（2026-11-26 第五轮：SurfaceMode 起源判定改造）

- **人类新裁决**：起源判定——终端直起 / GUI 人点（`--surface-origin human:gui`）= 人类正常路径（`root`）；`--surface-parent`（机器/命令信号）= `spawned`；管道/非控制台/SSH = `spawned`。`--surface-parent` **优先且不可被人类令牌覆盖**。有裁决通道仅 GUI 发起 / 命令行发起；agent 完全模拟人类启动不在防护范围。
- **T1 判定改造**：`decision/mode.rs` 改 `SurfaceMode ∈ {Root, RootGui, Spawned}` + 纯函数 `decide(is_parent, human_origin, machine_origin, stdin_console)`；判定顺序 = parent|machine→spawned → human→root_gui → console→root → else spawned。`app.rs` 状态导出 `surface_mode∈{root,root_gui,spawned}` + `origin∈{terminal,gui,machine}`；标记 root=`ROOT·可裁决`、root_gui=`ROOT·可裁决(GUI)`、spawned=`SPAWNED·无裁决通道`。
- **T2 裁决 UI**：root/root_gui 普通 **question 框**（标题/正文/`[1/a]allow [2/d]deny [r]dismiss` + 数字键）；spawned 不注册键/不装配 reply/pending 清空 + 常驻标记。
- **T3 测试**：模式判定 **5 行矩阵 + machine 起源**全测；负向（argv/管道/`--surface-parent` 覆盖 human/后端口 decision.*）。红先证：`F42_P14_RED`→rc=101（`fetch origin_red.log`）、`F42_P1R_RED`→rc=101（keys_red.log）；GREEN rc=0。
- **Live ConPTY**：`origin_root`(ROOT)/`origin_root_gui`((GUI))/`origin_parent_human`(SPAWNED) 三态 **PASS**。
- **构建/测试/冻结**：`cargo test` **119 passed / 0 failed**；release OK；exe **2,202,112 B / C2A133…**；`Cargo.toml`/`main.rs` sha **未变**；`app.rs` freeze_v5（`527BCA…`→`EEE504…`）。
- **与 cherry 参数对齐（重要）**：cherry INTERFACE §1 原计划 GUI 一键传 `--surface-parent gui:<tag>` ↔ 新裁决冲突（会 spawn）。已在 `_CHERRY/INTERFACE.md §5` append 修正：**GUI 人点改传 `--surface-origin human:gui`（→root_gui 可裁）；`--surface-parent` 留给机器/命令信号（→spawned）；两者不得同给**。
- **四值**：起源判定/UI/矩阵 **PASS**；D5 root local 裁决端到端仍 **BLOCKED**；P1.4/P1.8/P1.9 **未闭合**（root 提交 / cherry token）。**未宣称 FC 闭合**。

## 十二、本轮断面（2026-11-26 第六轮：深链触发方式修正 cmd→rundll32）

- **装置支实测**：OS 深链本身通（`os.startfile(url)`→dev-11 收到 `protocol-data`→IDE 跳 `command.rs`），但 **`cmd /c start "" "<url>"` 在本环境挂起、0 帧**；而 module16 的 Ctrl-O 正用 cmd ⇒ 实际不可用。
- **修正**：`ui/deep_link.rs` open 改为 **`rundll32 url.dll,FileProtocolHandler "<url>"`**（ShellExecute），`explorer.exe "<url>"` 回退；fire-and-forget（spawn 不 wait）、**CREATE_NO_WINDOW**；`EUREKA_REVEAL_OPEN=0` 抑制保留；URL 构造/编码/相对与非法拒绝不变；**未改 Cargo.toml**。
- **单测/红先证**：`build_open_command`=rundll32+`url.dll,FileProtocolHandler`+URL（`p1_8/t2b_cmd_green.log` rc=0）；suppress→None；`F42_P18_CMD_RED`→rc=101（`t2b_cmd_red.log`）。ConPTY（OPEN=0）`t2b_reveal_rundll32.json` 屏含 `[reveal] eurekaagent://reveal` **PASS**。
- **构建/测试/冻结**：`cargo test` **122 passed / 0 failed**；release OK；exe **2,203,136 B / 52B43D…**；`Cargo.toml`/`main.rs` sha **未变**；`app.rs` freeze_v6（`EEE504…`→`E5DADF…`）。
- **装置**：8770/23336/9344 现均 True（他支已恢复）；我**未重启**桥/核/GUI。
- **四值**：触发方式修正 **PASS**（单测+屏读）；端到端 rundll32→cherry→IDE **由装置支复核**（我未重复，未伪造）；**P1.8 仍未闭合**（cherry token [V3]）。**未宣称 FC 闭合**。

## 十三、本轮断面（2026-11-26 第七轮：P1.3 bracketed paste 修复）

- **装置支实测 FAIL**：raw 多行首行被当 Enter 提前提交；bracketed paste 控制序列未被识别 → **第二行丢**；代码依据 run_loop 仅处理 `Event::Key`、未 `EnableBracketedPaste`、未处理 `Event::Paste`。
- **修复**（`src/ui/layout.rs`）：`run_terminal` 进入 `EnableBracketedPaste`、退出（无条件 teardown）`DisableBracketedPaste`；`run_loop` 经 `handle_event` 路由，`Event::Paste(s)→app.on_paste(&s)`（多行安全插入、不自动提交、保留 `\n`）；`render_ui` composer 行高 = `clamp(行数,1,5)`（缓冲不截断、显示上限 5 行）；Enter 仍一次提交整段多行。
- **单测**（`p1_3/paste_green.log`）：paste 插入两行不提交、`submit()` 返回两行；4KB 不截断；`write_paste_mode` 发 `\x1b[?2004h`/`\x1b[?2004l`。红先证 `F42_P13_PASTE_RED`→rc=101（`paste_red.log`）/ GREEN rc=0。
- **E2E（ConPTY）**：**UNDECIDABLE** —— pywinpty.write 经控制台输入被转成 key 事件、**不能注入 raw CSI 粘贴字节**（驱动器限制）；应用存活、屏显 banner，但无法断言 paste。真终端粘贴由装置支复核，未伪造。
- **构建/测试/冻结**：`cargo test` **126 passed / 0 failed**；release OK；exe **2,205,696 B / 6B98FA…**；`Cargo.toml`/`main.rs`/`app.rs` sha **均未变**（本轮只改 `layout.rs`，**无 freeze_v7**）。
- **四值**：代码修复 + 单测 **PASS**；端到端 paste **UNDECIDABLE**（驱动器限制）；**P1.3 仍未闭合**（真实输入/IME + 装置复验）。**未宣称 FC 闭合**。

## 九、本轮断面（2026-11-26 第三轮：通道 B 真实活测 + 装置；组 lead 亲自 + 叶 C）

### 9.1 装置
- `dev-11`（offset 11，授权人类"启动完整 dev 栈"）：vite 5184 / cdp 9344 / api 23344 / 桥 8770 / prokaryon 核 23336 / HSG 8779；三源就绪 `healthy`。**栈保留运行**，精确停止见 `_LIVE/DEVICE_STATE.md §四`。
- 启动坑（D1）：默认全局桥 guard 侧车串味 → 设 `EUREKA_BRIDGE_STANDALONE_GUARD_PATH` 到本实例后 ready。

### 9.2 真实活测四值（不作 FC 闭合）
- B1 PASS（TUI 消费真实 SSE，`OK42`/`lines=14`）；B2 PASS（`/help` + CJK `你好`）；B3 模式判定 PASS / root 真实裁决 **BLOCKED**（未接线）；B4 **BLOCKED**（二进制不 bind 后端口）；B5 PASS（`/retarget` 模态 + 旧桥会话可检索）；B6 **BLOCKED**（`set_cluster` 无生产调用点，恒 `cluster:0`）。
- 详见 `_LIVE/RESULTS.md`；手法/坑 `_LIVE/METHODS.md`（+ 叶 C `METHODS_conpty.md`）；recipe 输入 `_LIVE/RECIPE_INPUT.md`。

### 9.3 缺陷/RED（归 Phase-1 lead / start_dev）
- D1 start_dev 全局桥 guard 串味（infra）。
- D2 真实桥在流时按键吞吐显著下降（假设：`poll_events` 阻塞读 + 每轮一键）→ 建议归 P1.1+P1.3。
- D3 后端口不接线（P1.5）、D4 树无数据路径（P1.7）、D5 root 裁决提交未接线（P1.4）、D6 TUI 无 prompt 发送路径（P1.1/P1.3）。

### 9.4 委派台账（task_id 逐字）
| 点 | subagent_type | description | actual task_id | 状态 |
|---|---|---|---|---|
| 叶 C | general | ConPTY 驱动手法探索 | `ses_dec1574e8ffeUV7HqHUgn5GAjn` | 已完成 |

### 9.5 诚实边界
- 未做 B4/B6 真实双向/树（D3/D4 未接线）、root 真实裁决提交（D5）、TUI 自发 prompt（D6）、IME/粘贴/resize。
- 未触碰 `public/**`、`.eureka/**`、cherry、F702 面、其他 modules、`current-note.md`、git；外部 8772 / Cherry 23333 未触碰；未重启共享核/桥（23336/8770 本轮新建）。

## 十、本轮断面（2026-11-26 第四轮：L1–L4）

### 10.1 结果四值（不作 FC 闭合）
- **L1 P1.5/FC4 = PASS**：spawned TUI 后端口真实跨进程；observe→state(`surface_mode=spawned`)、navigate 接受无回帧、`decision.*`（unknown/forbidden）与 reserved payload 均拒；屏显 SPAWNED。证据 `_LIVE/evidence/L1_*`。
- **L2 P1.8/FC7 = 段1 FAIL / 段2·3·4 PASS（整体 BLOCKED）**：OS 注册表 handler 缺 app 路径；经真实 second-instance（`--user-data-dir` 匹配锁）证明 main→renderer→`requestJump` 生效（DOM `hasMainRs` false→true）。证据 `L2b_second_instance.*`。
- **L3 P1.9/FC8 = BLOCKED（构建陈旧）**：`out-offset-11` 02:31 不含 P1.9 源码，`window.api.eurekaTui` undefined；需 cherry 重建+GUI 重启。
- **L4 D5/FC3 = FAIL（证明不可达）**：prokaryon 无 permission/question 生产路径（501 + strict fail-closed）；TUI 侧接线完整但上游无源 → Phase 1 内 root 裁决不可达（结论②）。

### 10.2 新增缺陷/RED
- E1 cherry P1.8 ProtocolClient dev 双注册覆盖 → registry `electron.exe "%1"` 缺 app 路径；dev OS 深链不可达。
- E2 cherry P1.9 构建陈旧（缺 eurekaTui）→ L3 阻塞。
- E3 prokaryon 无裁决生产路径（环境事实）。
- E4 测试侧探针监听器累积（非产品，记录防误读）。

### 10.3 委派台账（task_id 逐字）
| 点 | subagent_type | description | actual task_id | 状态 |
|---|---|---|---|---|
| 叶 L4 | general | D5 裁决可达性调查 | `ses_debd1526affeefOhaETt9MW1jO` | 已完成 |

### 10.4 诚实边界/副作用
- 未执行 OS `start`（registry 畸形会弹错窗，按无窗纪律跳过）；L3 实拉起未做（构建缺席）；L3 spawned 无裁决按键级负向 `UNDECIDABLE`（无注入路径）。
- 副作用：L2b 在人类 dev GUI 打开 IDE 面板并跳 `main.rs`（未回退）。
- 未重启共享核/桥；未写 cherry 源码/`public/**`/`.eureka/**`/其他 modules/`current-note.md`；未 git；无密钥打印。

## 十一、本轮断面（2026-11-26 第五轮：R1 重建 + R2 重启 + L3 + P1.7）

### 11.1 结果
- **R1 构建**：`electron-vite build`（python→node，env offset=11）rc=0 / 15.6s；`out-offset-11` 03:41 含 `eurekaTui` / `eureka-tui:spawn` / renderer 命中。
- **R2 重启**：dev child 21476→22712；vite 41360→39756；api/cdp 25652→39360；桥 37804→35372；HSG 37500→22124；核 34040 未重启（live owner 漂到 35224）。**事件**：`--stop` 连带杀桥（guard 在 dev child 树内），随后同口径 start 恢复；三源 200。已记 `DEVICE_STATE §七`。
- **L3 = FAIL（E5）**：`eurekaTui` API 在位、args 正确，但 `spawn()` 子进程 ~0.1s 退出；根因 detached=`DETACHED_PROCESS` 无控制台 → `enable_raw_mode` os error 6（已复现）。归属 cherry P1.9 launcher。
- **P1.7 = PASS**：父/子真会话（子经核 `parentID` 创建）→ TUI 后端口 `surface.observe` `payload.cluster=2`、屏含 `f42-tree-child`、`/help` 无控制命令。**关键**：先起 TUI 再建会话（回放不含历史 session.created）。
- **L2 段1（E1）仍 FAIL**：重建+重启后注册表仍 `electron.exe "%1"`；段2/3/4 复跑仍 PASS。

### 11.2 诚实边界
- 构建写 `out-offset-11/**`（非源码）；`--stop` 连带重启了本实例桥（非他人共享桥；核未重启）。
- 未改任何产品源码；未 git；未按名清场；无密钥。

### 11.3 委派台账
- 本轮未下派子代理（构建/重启/活测均为组 lead 亲自，串行依赖 + 单一装置窗口；无独立可并行面）。

## 十二、本轮断面（2026-11-26 第六轮：S1–S6 恢复+复验）

### 12.1 结果
- **S1 恢复 PASS**：下线后 `start_dev --json`（offset 11 + 本实例 guard）→ ready；dev 22624 / vite 9624 / cdp+api 12276 / 桥 22052 / 核 25020 / HSG 13924；三源 200。
- **S2 E1 = PASS**：HKCU handler 现含 app 路径（`out-offset-11\main\index.js`），`has_app_path=true`。
- **S3 OS 深链 = FAIL（段1）/ 段2·3·4 补充 PASS**：真实 `cmd start` 未达 dev-11（0 帧、8s 无新 main、cmd 挂起）；同 handler+匹配 env+`--user-data-dir` 补充路径 PASS（DOM 跳到 `deep_link.rs`）。归属 cherry P1.8（handler 不带实例身份）。
- **S4 起源矩阵 = 6/6 符合**：1 ROOT、2 ROOT(GUI)、3 SPAWNED、4 SPAWNED(父胜)、5 管道 SPAWNED、6 machine SPAWNED；等号形 `--surface-parent=` 现亦 SPAWNED（旧坑已修）。
- **S5 P1.9 = PASS**：`previewSpawn` origin human:gui；`spawn` pid 7184 存活≥5s；cmdline 含 origin+bridge 无 parent；`kill({pid})` 精确清理；后端口 N/A（root_gui 设计）。
- **S6 P1.7 = PASS**：父+子真会话，后端口 `cluster=2`，屏含子 title，无控制命令。

### 12.2 诚实边界
- S3 OS 路径未成（非 E1；是实例身份/env 未随 handler）；`cmd start` 挂起已按精确 PID 终止其 cmd，无 electron 残留。
- 未 `--stop`（避免连带桥）；未改产品源码；未写 `public/**`/`.eureka/**`/cherry 源码/其他 modules/`current-note.md`；未 git；未按名清场；无密钥；无 stray eureka-tui。

### 12.3 委派台账
- 本轮未下派（S1→S6 串行依单一装置窗口；无独立可并行面）。

## 十三、本轮断面（2026-11-26 第七轮：只重启 dev + OS 深链定稿）

### 13.1 结果
- **R1b 只重启 dev PASS**：electron 树 + start_dev child（不带 /T）终止 → start_dev attach 桥/reuse 核/重建 dev；新 dev 15876 / vite 26584 / cdp+api 8784 / 桥 22052(未重启) / 核 25976(未重启) / HSG 27472；三源 200；electron main=1。
- **R2 注册表 PASS**：handler 含 app 路径 + `--user-data-dir=...instances\dev-11\userData`（`points_dev11_instance=true`）。
- **R3 OS 深链 PASS（ShellExecute）**：`os.startfile(eurekaagent://reveal?...command.rs...)` → dev-11 renderer 收 `protocol-data`、IDE 跳 `command.rs`、无滞留 main。`cmd /c start` plain/`%%` 均挂起 0 帧（调用侧问题，非产品）。
- **f42_p18 可填实**：步骤与判据见 `RECIPE_INPUT §7`。

### 13.2 诚实边界
- 未改注册表/产品源码；未写 `public/**`/`.eureka/**`/cherry 源码/其他 modules/`current-note.md`；未 git；未按名清场；无密钥；无 stray（main=1/cmd=0/tui=0）。
- `cmd /c start` 挂起未完全归因；ShellExecute 为标准 OS 关联路径且 PASS。

### 13.3 委派台账
- 本轮未下派（串行、单装置窗口）。

## 十四、本轮断面（2026-11-26 第八轮：P1.8 真端到端）

### 14.1 结果
- **P1.8/FC7 端到端 = PASS**：ConPTY root TUI 内 **Ctrl-O** → `rundll32 url.dll,FileProtocolHandler` → OS → 运行中 dev-11 GUI → `protocol-data`（url 含 `scroll.rs`）→ IDE 标签切到 `scroll.rs`。
  - 环1 帧 PASS；环2 非树 `[title*="scroll.rs"]` pre0→post1 PASS；环3 无滞留行/main=1 PASS；环4 TUI alive/exit0 PASS。
  - 反向对照：`EUREKA_REVEAL_OPEN=0` → Ctrl-O 0 帧 PASS。
- **方法学修正**：ring2 不能用整页 `innerText`（文件树假阳性）或 `.view-lines.innerText`（隐藏时为空）；改用**非树 `[title*=file]`** + fixture（先跳 modal.rs 置 0）。
- 证据：`_LIVE/evidence/P18_final.json`；失败样本 `P18_e2e*.json` 保留。

### 14.2 装置
- 本轮未重启；三源 200、main=1、无 stray；保留运行（停止命令见 DEVICE_STATE §四，单停 dev 见 §八）。

### 14.3 诚实边界
- 真机（ConPTY + rundll32 + 运行 GUI），非 mock；未改产品源码/注册表；未写 `public/**`/`.eureka/**`/cherry/其他 modules/`current-note.md`；未 git；无密钥。
- `reveal_selected` 无行范围（line 缺省=1），未断言行高亮细节。

### 14.4 委派台账
- 本轮未下派（单装置窗口、串行）。

## 十五、本轮断面（2026-11-26 第九轮：V1–V3）

### 15.1 结果
- **V1（P1.1/FC1）工具帧 = PASS**：TUI 键入 → agent 真调 `bash echo f42tool`；桥 `tool.call`/`tool.result(exit0,stdout f42tool)`；屏 `[tool]bash`；`/message` 200 含 tool。thinking 帧 0（模型未发，记未观测）。
- **V2（P1.3/FC2）粘贴 = FAIL**：bracketed paste 未接线（无 EnableBracketedPaste、Event::Paste 忽略、on_paste 仅测试调用）；raw `\n` 提前提交、bracketed 第二行丢失。IME 组合态 `BLOCKED(platform)`。
- **V3（P1.2/FC1）长历史/滚动/resize = PASS**（1 子项 UNDECIDABLE）：60 行长输出（distinct `L<i>` 33）；PageUp/Home→MANUAL、End→FOLLOW；resize 140x40 / 60x20 CJK 无 `\ufffd`。manual 态追新内容未直接观测。

### 15.2 诚实边界
- 未改产品源码；未写 `public/**`/`.eureka/**`/cherry/其他 modules/`current-note.md`；未 git；无密钥；无 stray；装置保留运行。
- `lines=N` 数字不可靠（diff 重绘），改行 token 计数。

### 15.3 委派台账
- 本轮未下派（单装置窗口、串行）。
