# f42-tui-surface · Phase 1 收口包（PHASE1_CLOSURE）

> **性质：本文件为收口汇编与索引，不构成闭合宣告。** 闭合 = **人类裁决 + G2**（current-note 七字段）。
> 依据：`test_reports/f42/phase1/**` 真实证据 + `_LIVE/`（dev-11）。日期 2026-11-26。四值严格区分，BLOCKED/UNDECIDABLE 不写红/绿。
> 证据存在性：本包引用文件已逐条 `Test-Path` 核对（71/71 存在，见 `EVIDENCE_INDEX.md`）。`public/**` 对本支线读受限，未在本包断言其落盘。

## 1. FC1–FC8 → 工作包 → 证据映射

| FC | 工作包 | 证据（目录/文件） | 四值/三值 |
|---|---|---|---|
| **FC1** 构建+连桥流式+CJK | P1.0,P1.1,P1.2 | `p1_0/{FREEZE.json,VERDICT.md,verify_p1_0.py,red_run.log,green_run.log}`；`p1_1/*`；`p1_2/{VERDICT.md,OPENCODE_TUI_PIN.md,*.log}`；`_LIVE/evidence/{V1_tool.json,b1_bridge_stream.json,d6_prompt.json,V3_scroll.json,V3_scroll_rejudge.json}` | P1.0=已闭合；P1.1=未闭合(R1)；P1.2=未闭合(R2) ⇒ **FC1 未闭合** |
| **FC2** 输入/命令面 | P1.3 | `p1_3/{VERDICT.md,green_run.log,red_run.log,paste_green.log,paste_red.log}`；`_LIVE/evidence/{V2_paste.json,V2_paste_bracketed.txt,V2_paste_raw_multiline.txt}` | P1.3=未闭合(R3) ⇒ **FC2 未闭合** |
| **FC3** 裁决起源三分 | P1.4 | `p1_4/{VERDICT.md,origin_*,keys_*,t1_*}`；`_LIVE/evidence/{S4_origin_matrix.json,t1_spawned.json,L4_kernel_no_decision_producer.md,L4_bridge_decision_surface.md,L4_tui_d5_wiring.md}` | P1.4=未闭合(R4) ⇒ **FC3 未闭合** |
| **FC4** 后端口双向+无裁决类 | P1.5 | `p1_5/{VERDICT.md,SUBMIT_PACKAGE.md,validate_surface_schema.py,consistency_lock.py,GREEN_run.log,RED_run.log,hb_green.log,hb_red.log}`；`_LIVE/evidence/L1_backport.json` | P1.5=**已闭合** ⇒ **FC4 已闭合** |
| **FC5** retarget 不终止旧任务 | P1.6 | `p1_6/{VERDICT.md,r2_red_run.log,r2_green_run.log}`；`_LIVE/evidence/b5_retarget.json` | P1.6=**已闭合** ⇒ **FC5 已闭合** |
| **FC6** 极简只读树 | P1.7 | `p1_7/{VERDICT.md,green_run.log,red_run.log,readonly_grep.log}`；`_LIVE/evidence/{R4_tree.json,R4_tree.txt}` | P1.7=**已闭合** ⇒ **FC6 已闭合** |
| **FC7** TUI→IDE 深链 | P1.8 | `p1_8/{VERDICT.md,t2_*,t2b_cmd_*}`；`_LIVE/evidence/{P18_e2e.json,P18_final.json,S3_os_deeplink.json,V3_scroll.json}` | P1.8=**已闭合** ⇒ **FC7 已闭合** |
| **FC8** 多实例/一键（拉起=spawned） | P1.9 | `p1_9/VERDICT.md`；`_LIVE/evidence/{S5_spawn_gui.json,L3_spawn.json,L2b_second_instance.json}`；`_CHERRY/{E1E5_VERDICT.md,E1E5_E5_spawn.json}` | P1.9=**已闭合** ⇒ **FC8 已闭合** |

## 2. Phase 1 点级三值总表

| 点 | 判据 | 三值 |
|---|---|---|
| P1.0 | FC1 | **已闭合**（构建+单文件+版本+冻结） |
| P1.1 | FC1 | **未闭合**（工具帧 PASS；thinking 帧 0 观测） |
| P1.2 | FC1 | **未闭合**（长历史/滚动/follow/resize PASS；manual 追新未直接观测） |
| P1.3 | FC2 | **未闭合**（粘贴已修+单测；真机粘贴 UNDECIDABLE；IME BLOCKED(platform)） |
| P1.4 | FC3 | **未闭合**（起源 6 行矩阵+负向+spawned 摘除 PASS；root 真实裁决 BLOCKED） |
| P1.5 | FC4 | **已闭合** |
| P1.6 | FC5 | **已闭合** |
| P1.7 | FC6 | **已闭合** |
| P1.8 | FC7 | **已闭合** |
| P1.9 | FC8 | **已闭合** |

> **单元（f42 Phase 1）整体 = 未闭合**（因 4 个残余 R1–R4；另 R5 未证）。**不得写"已闭合"。**

## 3. 残余清单（显式，带归因）

- **R1 thinking 帧未观测** — 归因：模型/配置（deepseek-flash/eureka 回合未发 thinking 帧），**非模块16 缺陷**；未证 = 该路径未在真实帧出现。
- **R2 manual 态追新未直接观测** — 归因：测试观测限制（滚动 manual 模式下"新帧追新"行为未在活测稳定命中）；单测覆盖 tail/window，活测未直接观测 → UNDECIDABLE。
- **R3 真机粘贴 UNDECIDABLE（ConPTY 无法注入 CSI paste）；IME 组合态 BLOCKED(platform)** — 归因：工具/平台限制（pywinpty.write 被转 key 事件，无法注入 bracketed paste；crossterm 系统 IME 组合态平台限制）。代码修复 + 单测已证；真终端粘贴由装置支复核。
- **R4 root 真实裁决 BLOCKED（prokaryon 无 permission producer；桥 reply 较验前拒）** — 归因：上游（prokaryon）当前不产生 permission/question 待决事件，TUI 无从取得 requestID；裁决传输/根门/负向已实现并单测，端到端无源可测。见 `_LIVE/evidence/L4_kernel_no_decision_producer.md`、`L4_bridge_decision_surface.md`。
- **R5 TX4 14 字段真实帧未单独取证；SSE 断线续读未测** — 归因：观测覆盖不足；适配器单测覆盖 TX4 样例，真实帧未出现/未单列。

## 4. Phase 2 入口门现状 = `BLOCKED(Phase 2 入口门)`

依据 `spec.md §十四`：入口门 = **T1 ∧ T2 ∧ T3 硬信号全成立 + 人类 [V2] + C1/C2/C3 绑定记录 + Phase 1 收口(P1.0/P1.4/P1.5)**。

| 硬信号 | 状态 |
|---|---|
| T1 工具注册面可注入（面-C） | **未满足** |
| T2 launcher 按 cwd 起/复用（1-01b） | **未满足** |
| T3 显式无头 init 调用面（3-09/f29） | **未满足** |
| [V2] 人类批准 | 未发生 |
| C1/C2/C3 绑定记录（`phase2/contract_bind.md`） | **未记录** |
| Phase 1 收口 | P1.0/P1.5 已闭合；**P1.4 未闭合** ⇒ 门未成立 |

⇒ **Phase 2 = BLOCKED(Phase 2 入口门)**；不开启。

## 5. 装置状态（dev-11；不擅自停）

- ports：bridge **8770** / vite **5184** / cdp **9344** / api **23344** / kernel **23336**（`test_reports/runtime_ports_dev-11.json`，asOf 2026-11-26T13:28:52，dev pid 8784）。
- 本包汇编时健康实测：`GET :8770/healthz` = **200**；`GET :23336/healthz` = **200**；端口 8770/23336/9344/5184/23344 均 listening。
- **停止命令（DEVICE_STATE.md §四，未执行；仅备查）**：
  ```
  $env:EUREKA_SPECTRUM_OFFSET='11'; $env:EUREKA_INSTANCE_TAG='dev-11'
  $env:EUREKA_BRIDGE_STANDALONE_GUARD_PATH='D:\\eureka_agent\\test_reports\\instances\\dev-11\\bridge_standalone_guard.json'
  python d:\\eureka_agent\\start_dev.py --stop --json
  ```
- 纪律：本支线**未启停**共享桥/核/GUI；不按进程名清场。

## 6. 复算入口（每类证据的命令）

| 证据类 | 复算命令 |
|---|---|
| P1.0 构建/冻结 | `cargo build --release`；`target/release/eureka-tui.exe --version`；`python test_reports/f42/phase1/p1_0/verify_p1_0.py green` |
| P1.5 契约 | `python test_reports/f42/phase1/p1_5/validate_surface_schema.py`；`python test_reports/f42/phase1/p1_5/consistency_lock.py` |
| 单测/红先证 | `cargo test`（`p1_*/{green_run,red_run}.log` 对应 `P11_RED`/`P12_RED`/`P13_RED`/`F42_P14_RED`/`F42_P1R_RED`/`F42_P15V_RED`/`F42_HB_RED`/`F42_P16_RED2`/`P17_RED`/`F42_P18_RED`/`F42_P18_CMD_RED`） |
| 真实装置（通道 B） | `_LIVE/tools/*.py`（`conpty_drive.py`、`d3_d4_probe.py`、`s4_origin_matrix.py`、`p18_*.py`、`l1/l2/l2b/l3_spawn*.py`、`r4_tree.py`、`v1/v2/v3_*.py`） |

## 7. 声明

**本文件不构成闭合宣告。** Phase 1 单元整体 = **未闭合**（R1–R4 残余）。闭合由**人类裁决 + G2**（current-note 七字段）完成；本包只提供可复算证据索引与点级三值汇编。
