# f42 Phase1 · 真实活测修复轮（D2–D6 + H-a/b/c）· _GROUP

> 角色：Phase1 组级 lead（中层）。日期：2026-11-26。装置 `dev-11` **保留运行**（未停）。
> 纪律：不写 public/.eureka/cherry/F702/其他 modules/current-note；不 git；未启停共享核 23336 / 桥 8770；密钥未打印/落盘。
> 说明：本文件汇本轮根因/修法/证据；各点 `VERDICT.md` 有三值指针。**不宣称任何 FC 闭合**。

## 一、逐缺陷（根因 / 修法 / 证据 / 红先证 / 四值）

### D2 输入吞吐退化（P1.1+P1.3，最高优先级）
- **根因**：`client.rs` 原 SSE 在 `poll_events` 内以 500ms 阻塞读，`layout.rs` 每轮只处理一个按键 → 输入与网络读串行，真实流时每键秒级。
- **修法**：`BridgeClient` 改为**后台 SSE 线程**（`std::thread` + `Arc<Mutex<Vec<RawEvent>>>` 队列，150ms 读超时；不引入 async）；`run_loop` 每轮 `event::poll(0)` **drain 所有**按键。`disconnect_stream` 用 generation 令后台线程切流。
- **证据**：`_LIVE/evidence/d2fix_retarget_{1,2,3}.{json,txt}`。
- **红先证**：判据 = `/retarget http://127.0.0.1:1`（28 键）后模态在 ≤3s 窗口出现；3/3 `assert_all_pass=true`（`已切换桥目标`）。
- **四值**：**PASS**（响应性：3/3 在 3s 窗内出模态；修前 35s）。

### D6 TUI 无 prompt 发送路径（P1.1+P1.3）
- **根因**：`app.submit_current_line` 普通文本仅 `transcript.push_text`，无 `POST /prompt`。
- **修法**：`BridgeClient::create_session()` + `post_prompt(sid,text)`（桥真实路由 `/api/session`、`/api/session/:id/prompt`）；`app.send_prompt` 惰性建会话→发 prompt→经后台 SSE 消费流式回复。
- **证据**：`_LIVE/evidence/d6_prompt.{json,txt}`。
- **红先证**：单测 `plain_input_offline_records_prompt_error`（离线端点→`[prompt error]`）；端到端正向 = TUI 键入英文 prompt→助手 `OK42` 上屏。
- **四值**：**PASS**（TUI 自发 prompt → 真实 provider `deepseek-flash` 回复 `OK42` 上屏）。

### D3 后端口不 bind（P1.5）
- **根因**：`app.rs` 恒 `SurfaceContext::default()`（parent=None→root）→`maybe_start` 直接返回，永不 bind。
- **修法**：`SurfaceContext::from_cli(args)`（`--surface-parent[=id]`/`--surface-id=`/`--parent-addr=`/env）装配；`maybe_start` 显式 `service_state`（`disabled(root)` / `listening:<addr>`）；`app.tick` 收到 `surface.observe`→回 `surface.state`；拒绝帧写 `EUREKA_SURFACE_REJECT_FILE`。
- **证据**：`_LIVE/evidence/d3_probe.json`、`d3_listen.txt`、`d3_reject.txt`。
- **红先证**：反事实"不 bind 也算通过"由 bind 成功 + 双向 reply 证伪（无 listen 则 BLOCKED）。
- **四值**：**PASS**（bind 127.0.0.1:2361；observe→state 回帧；`decision.permission` → `forbidden decision class` 拒绝且未投递）。

### D4 只读树无生产数据（P1.7）
- **根因**：`set_cluster` 仅单测调用；运行期恒 `cluster:0`。
- **修法**：`event_adapter` 从全局 SSE 的 `session.created/updated` 累积会话索引（`ViewState.sessions`）→ `ClusterTree::build` 重建；`render_ui` 树非空时右栏渲染只读树（空树保持原全宽布局，P1.2 快照不受影响）。
- **证据**：`_LIVE/evidence/d4_probe.json`、`d4_cluster.txt`。
- **红先证**：反事实"树内容写死"由真实 `session.created` 驱动（external `POST /api/session`）证伪。
- **四值**：**PASS**（真实会话产生后右栏 `cluster` 面板 + 节点渲染；只读、无控制入口）。

### D5 root 裁决未接线（P1.4）
- **根因**：`decision/reply.rs` root 返回 `E_PHASE1_GATED`；`layout.rs` 无裁决键。
- **修法**：`reply::submit_permission_http`（root 门 → `POST /permission/:rid/reply`）；`event_adapter` 解析 permission/question 帧到 `ViewState.pending`；`layout` 在 **root** 下把 `a/d/r` 映射到提交，**spawned 下不注册键位且 `app.tick` 清空 pending**（运行期拒绝，非仅隐藏）。
- **证据**：单测（`reply` spawned→E_NOT_ROOT / root 授权；`mode` 三分负向；`protocol` decision.* 拒绝）。
- **红先证**：spawned→`E_NOT_ROOT`（单测）；root 非法 reply 值拒绝（单测）。
- **四值**：**端到端 `BLOCKED`** —— 未能在预算内构造并在 TUI 全局 SSE 上观测到**真实** permission/question 待决事件（未产生需权限的工具回合；全局订阅面是否透传 permission/question 未证实）。传输/根门/负向已实现并单测；**不伪造 root 真实裁决**。

## 二、契约三加固（H-a / H-b / H-c，全部落 `p1_5/`）
- **H-a payload 夹带**：schema 草案 `payload` 增 `propertyNames.not.enum`（封 decision/permission/allow/deny/ec7/ec7_option/arbitration/reply/reject/approved/human_decision/permission_id）；`protocol.rs` 增 `RESERVED_PAYLOAD_NAMES` + `check_payload`，`new`/`decode_line` 双重拒绝。证据：`GREEN_run.log`（8/8 合法 + 7/7 非法含 2 payload 夹带 rejected）、`RED_run.log`（H-a 反事实 rc=1）。
- **H-b 一致性锁**：`consistency_lock.py` 解析 `protocol.rs::ALLOWED_CLASSES` 与 schema `type.enum` 逐字相等；schema 路径 public-若存在-否则草案。`hb_green.log`（rc=0 PASS）、`hb_red.log`（反事实 rc=1）。
- **H-c 落盘三件套**：`SUBMIT_PACKAGE.md §9` 显式枚举 `public/schema/surface/CHANGELOG.md`（族）+ `public/schema/CHANGELOG.md`（根）+ `pre_snapshot.json`（sha256 快照）+ 回滚步骤。**未写 public**。

## 三、全量构建/测试/冻结
- `cargo test` = **110 passed / 0 failed**。
- `cargo build --release` = Finished（全量 ~25s）；`--version`=eureka-tui 0.1.0。
- exe = **2,121,216 B (2.023 MB)**，sha256 `3208BE7042…641B93`。
- 冻结：`Cargo.toml=35ac58…5ab8`、`main.rs=4bc703…3f6a` **未变**；`app.rs` 经 R1 授权为装配枢纽，本轮再改 → `freeze_v3`（旧 `CFD4AF…` → 新 `0B4C215B…`）。

## 四、诚实边界
- **未做/未验证**：D5 端到端 root 裁决（BLOCKED，理由见上）；IME/粘贴物理输入；resize/鼠标；TX4 14 字段在真实帧的呈现；SSE 断线续读。
- **猜测**：permission/question 事件是否经 TUI 全局 SSE 透传（未证实）；D2 精确单键 p95（用命令级 ≤3s 近似）。
- **未触碰**：public/.eureka/cherry/F702/其他 modules/current-note/git；共享核 23336 / 桥 8770 **未重启未停止**；dev-11 保留运行。
