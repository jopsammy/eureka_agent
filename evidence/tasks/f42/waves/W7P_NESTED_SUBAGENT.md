# W7P — 嵌套 subagent 委派「无响应」庭审与修复

> 支线：f42 / 7P 急诊叶 ｜ 角色：叶（唯一写者 = `event_adapter.rs` + 最小 `app.rs`）
> 日期：2026-11-28 ｜ 桥：`http://127.0.0.1:8770`（kernel `http://127.0.0.1:23336`，健康）
> 人类反馈（原话）：「我试了委派嵌套 subagent，结果直接炸了无相应」。
> 元纪律：本节点及下游均显式召回 `G0-zero-mask-meta-discipline-ritual`（本次已加载执行）。
> 脚本纪律：`sse_capture.py` / `w7p_live.py` 均内建代码级时间墙（`test_reports/f42/_harness/deadline.py` 的 `Deadline` + 110s `watchdog`），打印 pid，`finally` 只清本实例自起 pid。

---

## 一、症状（复现结论）

在**真实** ConPTY 中启动 release `eureka-tui --bridge http://127.0.0.1:8770`，注入一条**明确要求嵌套委派**的提示词（root → 2 子代理 → 每子代理各 2 孙代理），采样 60s：

- 父会话在委派期间**并不是真死**——进程全程存活、输入可读（每 5s 注入 F1，11/11 次均读到输出）、RSS ≤ 57MB、CPU 短暂 ≤ 107%。
- 但页脚状态在 **t≈36.8s 起翻成 `! 无响应... Ns`**（stall 标签），并持续到 60s 采样结束——**这就是人类看到的「无响应」**。
- 期间子代理/孙代理**确实在推进**（孙代理在新父会话树里于 9.1s / 11.3s / 12.3s 陆续创建），但父会话「最后一次被接受的帧」停在 t≈6.8s，之后 30s 无「被计为存活」的帧 → 触发 `stalled=true`。
- 嵌套孙代理的「完成」**不显示**（修复前只surface直接子级）；且桥侧 `subagent-start` 顶帧被当作无归属帧渲染成 `[subagent-start]` 噪声行。

**定性：假死（false "no response"），不是真死/崩溃。**（见 §三 H3）

---

## 二、证据（帧 / CPU / 桥日志 / SSE）

产物目录：`test_reports/f42/waves/W7P/`
- `sse_capture.py` + `caps/`：只读抓取 `/api/event` 真实帧形与 `/api/session` 父子表（无额度）。
- `w7p_live.py` + `live_before/`（修复前，旧 release exe）+ `live_after/`（修复后，`target/w7p_fix/release`）。

### 2.1 修复前（`live_before/result.json`）

| 指标 | 实测 |
|---|---|
| 状态时间线 | `idle@0` → `streaming@214ms` → **`no_response@36826ms (`! 无响应... 36s`)`** → 持续到 60199ms（`无响应 60s`） |
| 帧采样 | 268 帧，**`no_response` 帧占比 = 末段全部**；`streaming` 仅前 36s |
| 真死/假死 | `dead_frames=0`；末帧 `alive=True`；**无崩溃** |
| 输入响应 | key_probes 11/11 `read_after_f1=True` |
| 资源 | max RSS **56.39MB**；max CPU **72.5%**（单核突发，均值近 0） |
| 嵌套委派 | 新 root `...xwm75hbj`；子级 @7.0s（×2）；孙级 @9.1/9.2/13.2/19.4s（3 层成立） |
| 终屏 | 含 `[子代理] 子代理A/B…完成`（仅直接子级）；含 **`▸[subagent-start]` 噪声行×2**；孙代理完成**无** |
| 页脚 | `! 无响应... 60s | ...xwm75hbj | 工具 12 [bash×8 task×4]` |

真实帧形（`caps/sse_capture.json`，关键点）：
- `session.status`/`session.idle` 顶层与 `data` 内均带 `sessionID`（child 终态可被 `frame_session_id` 归属 → 不会误关父 turn）。
- 内容帧（`message.assistant`/`part.text`/`session.next.text.delta`/`tool.call`）均带 `data.sessionID`（子内容被过滤，不污染父 transcript）。
- `subagent-start`/`subagent-finish` 为**顶层**帧：`{type, childSessionId, parentSessionId, task, ...}`，**无 `sessionID`** → `frame_session_id` 无法归属 → 落入 fallback 渲染成 `[subagent-start]`。
- `w7p_live` 期间 SSE 计数：`session.created 14`、`subagent-start 6`、`part.text 22`、`session.next.text.delta 22` 等，无 `500`/`Traceback`（`live_before/analysis2.txt` 桥日志尾段仅常规 `GET`）。

---

## 三、H1–H4 判定（逐条，附 file:line 与证据）

结论：**只有 H4 成立（假「无响应」呈现缺陷）；H1/H2(内容)/H3 均被推翻；另发现 H2 的两个潜在泄漏面（`subagent-*` 顶帧、tx-projection 早于 session 过滤），已一并硬化。**

| 假设 | 判定 | 依据 |
|---|---|---|
| **H1** 子会话终态被当父终态 → `turn_closed` → 父 delta 被丢弃 | **推翻** | 终态判定在 `event_adapter.rs:282`，但 `close_turn` 仅在 `accept` 之后（原 `:301` → 现 `:311` 附近）；子终态 `fsid=child≠current` → `accept=false` → 提前 `return`。且 `delta` 分支从不因 `turn_closed` 丢帧（`touch_busy` 仅门控 spinner）。实测：父会话 busy 全程为真、从未中途 idle、60s 内 268 帧持续产出。单测 `nested_grandchild_completion_surfaced_and_parent_turn_open_red_first` 显式断言「孙终态不关父 turn」。 |
| **H2** 全局 child 事件污染父 transcript | **内容面推翻 / 潜在面成立** | 真实内容帧均带 `data.sessionID`，被 `accept` 过滤（`event_adapter.rs:274-278`、`:296`）。但两处未过滤：① `subagent-*` 顶帧无 sessionID → 实测 `▸[subagent-start]` 噪声入父 transcript；② tx-projection 分支在原 `:200-208` 早于 session scoping，带属主的投影帧会漏入（本次未观察到该类帧，属潜在）。两者均已硬化。 |
| **H3** 递归/无界增长 → 卡死 | **推翻** | 队列有界（`client.rs:25 MAX_QUEUE=8192`，`:431` 丢弃最旧）；cluster 构建为迭代 + visited + cap（`cluster_tree.rs:98,181-189`）；帧去重窗口 512（`event_adapter.rs:187`）。实测 60s：RSS 56→57MB，CPU 峰值 107%（单核突发），线程 3–6，无 abort（release `panic="abort"` 下若 panic 会退进程；实测全程存活）。 |
| **H4** 桥/核阻塞或 TUI 不呈现等待态 | **成立（根因）** | 桥侧健康（`healthz kernelChannel=up`、`accepted=28018 rejected=0`）；核是真在跑（孙级持续创建）。TUI 侧：存活时钟 `last_event_at` 只在「被接受的当前会话帧」更新（`event_adapter.rs:300` 原逻辑），子/孙帧虽到达却被过滤且**不计存活**；`app.rs:244-249` 的 `stalled = busy && now-last_event_at>30s` 因此误判 → 渲染 `无响应`（`layout.rs:716-722`）。这是「委派期间长时间无父自身帧」的必然误报。 |

> 附：`expire_timers()`（`app.rs:225-250`）不感知「仍有活跃后代」——但本叶写面不含 `layout.rs`（`ViewState` 字段在此），故修复选择**在适配层刷新存活时钟 + 显式呈现子代理进度**，不动 `ViewState`，避免跨文件写。

---

## 四、修复（diff 级，均在 `src/bridge/event_adapter.rs`；未改 `app.rs`/`Cargo.toml`/`main.rs`）

> 说明：本仓 git 无跟踪（`git status` 全 `??`），故以 file:line + 代码块呈 diff；文件 sha256 见 §六。

### 4.1 把 `current` 提前 + tx-projection 归属门控（H2 硬化）
`event_adapter.rs:196` 起：
```rust
let current = view.current_session.clone();
...
if is_tx_projection {
    // W7P (H2 hardening): 本分支早于 session scoping；属他会话的投影帧不得写入本 transcript。
    if let (Some(cur), Some(fsid_tx)) = (&current, &frame_session_id(&v)) {
        if fsid_tx != cur && !is_descendant_of(fsid_tx, cur, &view.sessions) {
            return;
        }
    }
    ...
}
```

### 4.2 显式处理 `subagent-start` / `subagent-finish`（嵌套进度 + 去噪 + 存活）
`event_adapter.rs:224-234`：
```rust
if tl.contains("subagent-start") || tl.contains("subagent-finish") {
    handle_subagent_lifecycle(&v, &tl, &current, view);
    return;
}
```
`handle_subagent_lifecycle`（`:656`）：按 `parentSessionId/childSessionId` 走**祖先链**归属；在选中会话子树内 → 刷新 `last_event_at` + 输出「[子代理] … 启动 / … 完成」；不在子树内 → 直接丢弃（不再渲染 `[subagent-start]` 噪声）。

### 4.3 子/孙终态完成摘要按「后代」surface（H1 守卫 + 嵌套可见）
`event_adapter.rs:284-290`：把原「仅直接父==current」改为 `is_descendant_of(child, cur, …)`，孙代理完成也出一条摘要（按 child 去重）。

### 4.4 后代活动刷新存活时钟（H4 根因修复）
`event_adapter.rs:293-305`（`if !accept { … }` 内）：
```rust
if let (Some(cur), Some(fsid)) = (&current, &fsid) {
    if is_descendant_of(fsid, cur, &view.sessions) {
        view.last_event_at = Some(Instant::now()); // 委派是进展，不是"无响应"
    }
}
return;
```

### 4.5 新增纯函数
- `surface_child_done_with(view, child, label_hint)`（`:600`）：优先用 `task` 文本作标签，仍按 `seen_child_done` 去重（session 终态与 subagent-finish 同时到达只出一条）。
- `is_descendant_of(node, ancestor, sessions)`（`:622`）：沿 `parent` 链上溯，visited 集 + 步数上限 64，防环防深爆。

---

## 五、红先证（两跑制）

新增 4 个单测（`event_adapter.rs:1814/1842/1865/1913`）。GREEN = 默认跑（正确断言）；RED = 置入反事实断言（必须失败，证明断言非恒真）。

命令（workdir = `modules/模块16_TUI终端面`）：
```
# GREEN（正确行为）
cargo test --bin eureka-tui -- nested_grandchild descendant_activity subagent_lifecycle tx_projection_unrelated
# RED（反事实，须 FAIL）
$env:W7P_NESTED_RED=1;$env:W7P_LIVENESS_RED=1;$env:W7P_SUBAGENT_LEAK_RED=1;$env:W7P_TXPOLL_RED=1
cargo test --bin eureka-tui -- nested_grandchild descendant_activity subagent_lifecycle tx_projection_unrelated
```

| 测试 | RED 结果（应失败） | GREEN 结果（应通过） |
|---|---|---|
| `nested_grandchild_completion_surfaced_and_parent_turn_open_red_first` | FAIL：`RED: grandchild completion must not surface`（left=1 right=0） | PASS（孙完成 surface 1 次；父 busy 仍真、turn_closed 仍假） |
| `descendant_activity_refreshes_liveness_red_first` | FAIL：`RED: descendant frame must NOT refresh liveness` | PASS（孙帧刷新 last_event_at） |
| `subagent_lifecycle_attributed_by_ancestry_red_first` | FAIL：`RED: unrelated subagent frame must leak as noise` | PASS（子树内 启动/完成；无关子树零新增行、无噪声） |
| `tx_projection_unrelated_session_not_polluting_red_first` | FAIL：`RED: unrelated tx projection must pollute` | PASS（他会话投影不写入；本会话投影照常） |

全量回归：`cargo test --bin eureka-tui` → **`test result: ok. 360 passed; 0 failed; 1 ignored`**（无回归）。

---

## 六、修后 60s 复测（四值判定）

复测脚本：`w7p_live.py`，exe = 修复后 release（`target/w7p_fix/release/eureka-tui.exe`），同一提示词、同 200ms 采样。

| 判据 | 修复前 | 修复后 | 判定 |
|---|---|---|---|
| 是否出现「无响应」 | `no_response@36.8s`（末段全部） | **0 帧 `no_response`** | **PASS** |
| 父会话是否持续流式 | 36s 后停摆标签 | 全程 `streaming`，末帧 `streaming... 59s` | **PASS** |
| 子/孙完成是否可见 | 仅直接子级 2 条，孙级无 | 子+孙 **启动/完成**多行（如「读取Cargo.toml前3行…完成」） | **PASS** |
| `[subagent-start]` 噪声 | 有（×2） | 无 | **PASS** |
| 按键响应 | 11/11 读到 | **11/11 `read_after_f1=True`** | **PASS** |
| 进程存活 / 资源 | alive 全帧 | `dead_frames=0`、末帧 alive=True；RSS ≤57MB、CPU ≤107% | **PASS** |
| 嵌套委派真实发生 | 3 层 | 新 root `...kmwc2cse` → 子×2@7.6s → 孙@8.7/9.2/11.3/12.3s（3 层） | **PASS** |

**四值结论 = `PASS`**（按本波判据；器械自检成立：屏幕模拟器实际吸收字节、SSE 观测到新 root 与孙级 birth、状态时间线非空；`final_alive=false` 系复测脚本在 60s 窗口后 Ctrl-C 精确清理本实例 pid 所致，**窗口内末帧 alive=True**）。

> 复测证据：`live_after/result.json`、`live_after/analysis.txt`、`live_after/final_screen.txt`、`live_after/frames/`。

---

## 七、产物 sha256 / 命令留痕

| 物件 | sha256 |
|---|---|
| 修复后 release exe `target/w7p_fix/release/eureka-tui.exe` | `0B2C0DDCB3D472A8E48F369F019558B4E19C89A2786D7EBB37D51477D690C60A` |
| 测试 harness `target/debug/deps/eureka_tui-433d3b1e253f6b21.exe` | `99D213008A0C2384498818FB46A5AA5C5B21E40B2C818DC11CFBD8B5109C7220` |
| 源文件 `src/bridge/event_adapter.rs` | `5C04ABFCB8D44FF12D803BD060EF8F8B15279FB99E62D5F94EA43210D04719E6` |
| 修复前 exe（对比基线） | `target/release/eureka-tui.exe`（2026-11-28 20:26:35，未在本波改动；旧实例 pid 10076 持有，禁止覆盖/清理） |

构建：`cargo build --release --target-dir target/w7p_fix`（1m14s，0 error，仅 1 条既有 `markdown.rs` unused 警告）。

---

## 八、硬约束合规

- 未改 `Cargo.toml` / `main.rs`；未新增 crate；**未重启 8770/核/桥**；**未按名清场**（唯一 spawn 的 TUI 均按本 pid 精确 Ctrl-C/terminate 清理；残留仅人类既有 pid 10076）。
- 未打印密钥。
- 真实子代理额度：**2 次**极简嵌套复现（1 次 before 取证 + 1 次 after 复测；中间一次因探针 settle 误判未发出 prompt，未消耗额度）。
- 复测各轮 ≤ 120s 单案、整轮 ≤ 300s；watchdog 110s。

---

## 九、未闭合 / 下一步

1. **真·静默子代理**：若某子代理 >30s 完全不发帧（非流式），存活时钟仍会到期 → 此时「无响应」其实是正确信号；但缺一个**专用「等待子代理…」页脚态**（需 `ViewState` 新字段，落在 `layout.rs`，越出本叶写面）。建议后续波次在 `layout.rs` 增 `waiting_subagents: usize` 并把页脚分成 `streaming / 等待子代理 / 无响应` 三态。
2. **`app.rs::expire_timers` 活后代替换**：当前以「后代帧刷新存活」间接修复；未做「有活跃后代 ⇒ 抑制 stall」的直接判定（避免旧轮后代永不计 done 导致 stall 永不触发的风险）。若引入 turn 作用域的活跃集合，可再做直接判定。
3. **tx-projection 属主**：本次未观测到该类帧；硬化按「带属主则归属、无属主则显示」保守处理。若桥侧后续稳定产出带 `session_id` 的投影帧，建议在桥侧直接按会话投递而非全局广播。
4. **孙级 `subagent-finish`**：复测窗口内桥侧以 `session.status/idle` 终态为主触发完成摘要；`subagent-finish` 路径已实现并单测覆盖，待出现该帧再做一次 live 复核。

> 最小复现（无需额度）：`python test_reports/f42/waves/W7P/sse_capture.py`（抓真实帧形）。带额度复测：`W7P_TUI_EXE=<exe> W7P_OUT_DIR=<dir> python test_reports/f42/waves/W7P/w7p_live.py`。
