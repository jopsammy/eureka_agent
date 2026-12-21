# F21 R10 / W10-3 并行实测报告 —— 「多开可用」验收 + W7 live 复验场（W8/W9 通道 B）

> 批：F21 R10 / W10-3（并行实测 subagent）。证据落点：`test_reports/f21/r10/w10_3/`（本报告 + snapshots/ + rounds/ + redfirst/ + bridge/ + frames/ + scripts/）。
> 纪律承：不 kill 他路进程（仅受控关闭本批实例树）、subprocess 带 `creationflags=0x08000000`、PowerShell 5.1、红先证两跑、器械自检先行、无 emoji。
> 时间窗：2026-10-08 15:53 ~ 16:40（+08）。

---

## 〇、结论摘要（验收判定）

| # | 验收项 | 判定 | 依据（数字） |
|---|--------|------|--------------|
| 1 | ≥3 实例并存（offset 220/240/260，各自端口族无冲突） | **✓ 达成** | 三实例全就绪且稳态共存（`steady_3i`：9 端口各单 owner；avail 6414MB ≥ 6144 硬门）|
| 2 | 并发机械活测互不干扰（≥2 实例并行真实回合） | **✓ 达成** | r2_2i：2 实例 t_enter 差 **0.06s**；r3_3i：3 实例 t_enter 差 **1.02s**；5/5 探针 PASS（DB 三件套 + POST 非空 + DOM 互斥）|
| 3 | W9-B live 复验（POST content 非空） | **✓ 达成** | 5 条真实 POST 全 `content_len=54` 含 needle，HTTP 200（不再空串静默提交）|
| 4 | W8/W10-2 通道 B（并发订阅峰值下桥健康） | **✓ 达成** | n8/n16/n18 三档全绿：200×N、桥→核连接 5→13/21/23→**回落 5**、CLOSE_WAIT=0、healthz 200、核直连对照 200 |
| 5 | 器械自检 + 红先证 | **✓ 达成** | 扫描器 404 判别 ✓；端口 owner 单值 ✓；注入回读 ✓；**红先证 20/20 有区分力** |
| 6 | 收尾零残留 + 保留 4096/8770/F20 资产 | **✓ 达成** | 9 端口全释放、out-offset-2xx 进程 0；4096(12860)/8770(32320)/F20 新栈全在跑 |

**总判定：多开并行可用性 = ✓（在有重大环境事件的前提下）；缺口/未竟项见 §六。**

---

## 一、执行流水与两个环境事件（必读）

1. **15:53-15:57 初次编排**：起共享核 4096（pid 12860，`OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS=true`）→ 串行起 220（43s）→ 240（54s）。
2. **事件 A（物理门受阻，非强行）**：260 首启前 avail=5600MB < 6144 硬门 ⇒ **未盲启**，登记受阻（`snapshots/gate_recheck_260.json`）；等待回落期间 5600 未过门。
3. **事件 B（F20 受控重载，16:03:39）**：F20 支线整体替换其 dev-default 栈——旧核 4101/旧 dev 13952/旧 vite 21276/**旧桥 24156（本任务书的复用对象）** 全部退出；新栈（start_dev 30912 树）接管 8770/5173/9333/23334 并起自己的核 4097。**连带后果**：我方两个旧 launcher（24940/28708）被杀 → dev stdout 断管 → dev-220 主进程 EPIPE 风暴（10455 行）→ 实例降级（CDP 挂起、注入失效）。**归因**：非本批所致（本批全程无 kill 他路/无触碰 F20）；属 F20 侧清场口径的连带（观察级证据 `snapshots/ps_tree_now.json`）。
4. **16:25 受控重置**：受控关闭我方 220/240 两树（仅我方 PID 树根）→ 全新 launcher 重启 220/240 + 新起 260 ⇒ 干净态。此后共享桥 32320 **锚定我方核 4096**（`bridge_instance.json`：kernelBaseUrl 4096）；三实例核口解析均为 4096（共享复用）。
5. **16:29 并发实测**：r2_2i（2 实例）→ r3_3i（3 实例）→ 通道 B 爆测 n8/n16/n18 → 红先证/自检 → 16:36:37 受控关闭三树 → 零残留终验。

> 事件 B 后的等价性说明：任务书设想的「桥=24156 已载新码」变为「桥=32320」，但 32320 由同一 working tree（含 W8+W10-2 变更）拉起，且通道 B 全项按 W8 判据复验 GREEN（§四），故复用判定成立（过程性偏差已登记）。

---

## 二、并发机械活测（核心判据）

**探针**：`scripts/turn_probe.py`（承 r9 `t6c10_turn.py` trusted 键盘配方 + W9-B 网络捕获 + DOM 互斥断言 + 注入回读自检；use `bring_to_front` + JS-focus 回退 + insert_text/native-setter 回退链）。
**needle 全实例唯一**（`W10-3-<offset>-<hhmmss>`）防共享核 DB 串证。

### r2_2i（220+240 并行；t_enter 差 0.06s）—— 2/2 PASS

| 实例 | DB 三件套首现 (s) user/tool/asst | POST content | DOM 命中/互斥 | 判定 |
|------|--------------------------------|--------------|--------------|------|
| 220 | 13.4 / 13.4 / 16.5 | len=54 含 needle；resp 200 | 1 / 他=0 | PASS |
| 240 | 13.4 / 13.4 / 16.5 | len=54 含 needle；resp 200 | 1 / 他=0 | PASS |

### r3_3i（220+240+260 并行；t_enter 差 1.02s）—— 3/3 PASS

| 实例 | DB 三件套首现 (s) | POST content | DOM 命中/互斥 | 判定 |
|------|------------------|--------------|--------------|------|
| 220 | 3.6 / 3.6 / 6.9 | len=54 含 needle；resp 200 | 2 / 他=0 | PASS |
| 240 | 3.8 / 3.8 / 7.0 | len=54 含 needle；resp 200 | 1 / 他=0 | PASS |
| 260 | 10.3 / 13.5 / 13.5 | len=54 含 needle；resp 200 | 1 / 他=0 | PASS |

**会话隔离**（核 DB，`rounds/db_excerpt.json`）：220→`ses_ee55e9341ffe…`、240→`ses_ee55e9354ffe…`、260→`ses_ee55e1c92ffe…`，各 needle 恰 1 user_text + 1 tool + 1 assistant_text ⇒ **无跨实例串证、无共享核队列串扰**。
**证据帧**：`frames/dev-220_rounds.png`（含 W10-3-220-162901 与 162933）、`frames/dev-240_rounds.png`、`frames/dev-260_rounds.png`。

---

## 三、W9-B live 复验（POST content 非空）

- 5 次发送（r2×2 + r3×3）经 CDP Network 捕获：渲染层→API Server `POST /v1/agents/{id}/sessions/{sid}/messages`，body `{"content":"请用 bash 工具执行命令: echo W10-3-…"}`，**content_len=54（非空）且含 needle**；响应 200。
- 核侧交叉：对应 needle 的 user_text part 完整落库（§二表），回合推进到 tool + assistant 收口 ⇒ **「空串静默提交」未再出现（W9-B 修复 live 生效）**。
- 附带实证：全新实例「未绑定模型」黄色横幅（信息提示）**不阻断**发送——空绑定走核默认模型（R9-S5/W9-A/F3 设计路径），回合照常完成。

---

## 四、通道 B：桥并发订阅峰值（W8/W10-2）

**装置**：`scripts/burst_probe.py`（裸 socket 并发 `GET /api/event`；持开后关闭；期间 healthz×3 + 核直连对照；前后连接计数）。桥 8770（pid 32320，workers=24 / SSE 池 48）。

| 档 | 状态码 | 头延迟 max | 首字节 max | 桥→核 ESTABLISHED（前/峰/25s后/45s后） | CLOSE_WAIT | healthz during | 对照(核直连) | 判定 |
|----|--------|-----------|-----------|----------------------------------------|-----------|----------------|--------------|------|
| n8（hold 20s） | 200×8 | 0.94s | 1.07s | 5 / 13 / 5 / 5 | 0 | 200×3 | 200/200 | GREEN |
| n16（hold 20s） | 200×16 | 1.53s | 1.78s | 5 / 21 / 5 / 5 | 0 | 200×3 | 200/200 | GREEN |
| n18（hold 12s） | 200×18 | 1.65s | 1.99s | 5 / 23 / 5 / 5 | 0 | 200×3 | 200/200 | GREEN |

- **W8 判据**：并发订阅全 200 ✓；客户端关闭后桥→核连接数**回落基线 5**（= 3 实例 GES + F20 新栈 1 + 余 1；零泄漏）✓；对照组（核 4096/4097 直连 /event）恒 200 ✓。
- **W10-2 判据**：n16 时并发 SSE=21（> 旧上限 16）全数服务 ⇒ 升档 24 生效；n18 时 23/24 贴线仍全绿、头/首帧 <2s。**越容量档（≥25 > 24 workers）未执行**（不扰 F20 + 超设计容量；按代码语义为 accept 阻塞+backlog 排队不丢，标注「未实测」）。
- 桥日志交叉：`bridge/bridge_log_excerpt.txt` 逐条 `GET /api/event … 200`（16:29~16:34 全档）。
- **器械自检**：扫描器对不存在路径得 404（`discriminates_404=true`，证明状态判别有区分力）；首轮误报 RED 系脚本 `http.client` sock 缺陷（器械假红），已修复重跑（两跑制：修复前后状态码读数 8×None→8×200 对照留档）。

---

## 五、器械自检与红先证

| 自检项 | 结果 |
|--------|------|
| 注入类（needle 核侧可检索 = 观测动作发生） | ✓ 5/5（db_excerpt） |
| DOM 类（断言前锚点命中数>0） | ✓ needle_count ≥1（r2:1/1；r3:2/1/1） |
| 进程/端口类（双栈 owner 去重核对） | ✓ 11/11 单 owner（`rounds/port_owner_check.json`）；owner 与树归属逐一对应（out-offset-2xx/userData instances/dev-2xx） |
| 注入回读（textarea value==prompt） | ✓（relaunch 后全走 keyboard_type 直通；回退链未触发） |
| 扫描器哨兵（404 判别） | ✓ |
| reload 类（onboarding 置标） | ✓ timeOrigin 已变 + flag=true（setup 记录） |
| **红先证（两跑制）** | ✓ **20/20 有区分力**（`redfirst/redfirst_w10_3.json`：每判据 RED=反事实必抛 AssertionError + GREEN=正向断言通过） |

---

## 六、残余 / 当前不可判定（如实登记）

1. **260 首启受阻（5600<6144）**：未盲启；随后环境整体重置，重启链路 220/240/260 分别过门（7123/9450/7939）。「受阻」与「重置」因果独立，二者皆保留为事实。
2. **F20 重载清场口径未取证**（哪条脚本、什么匹配规则杀掉了 start_dev 同名进程）：现象级证据在档（`ps_tree_now.json` + 我方实例日志断点 16:03:35 + EPIPE 首现），归因于 F20 侧受控重载的连带，**不视为我方产品缺陷、也不视为 F20 缺陷**（跨支线清场口径问题 → W10-4 craft/纪律素材）。
3. **旧实例输入异常（16:12 r1c 注入回读=0）与 EPIPE 降级的因果**：高置信（重启后同配方全绿），但无降解态的受控复现 ⇒ 精确因果**当前不可判定**。
4. **越容量档（n≥25）未实测**：不扰 F20 + 超出 W10-2 设计容量；队列语义（不丢/排队）按代码记录为未实测。
5. **W7 复验面覆盖度**：本批覆盖 W8 通道 B + W9-B 两个关键项 + 多开并发；W3~W6 各缺陷项的逐项复验未在本批全量执行（W7 收口批可续；本批为其「live 复验场」的主体场次之一）。
6. **CO-1（呈现层键名）**：rounds summary 中 `dom.other_count=null` 系汇总器键名差异（探针实际字段为 `other_total=0` 且 checks.dom_other_absent=true）；不影响判定，登记为工具小瑕。
7. 桥日志 16:29:06-08 有 6 条 `ConnectionAbortedError GET /api/blackbox/ledger-tail`（他路客户端中断；非本批探针调用面），登记为环境噪声。

---

## 七、新发现（供 W10-4 / 主控）

- **N-A（launcher 脆弱单点）**：跨支线清场若按进程名匹配 `start_dev`，会连带杀他路 launcher；其子链存活但 stdout 断管 → 主进程 EPIPE 风暴 → 实例「看似在跑、实则降级」。建议：清场按目标 PID/端口 owner 白名单；实例健康度判据补「stdout/日志活性」。
- **N-B（核口漂移）**：多栈共存时 `free_scan` 使新 dev-default 核漂到 4097（4096 已被占）；「共享核=4096」在多开语义下应以 runtime_ports 运行时权威为准（本批桥/实例全部解析 4096 ✓）。
- **N-C（注入配方硬化）**：失焦窗 rAF 节流会让 Playwright click actionability 超时、keyboard 注入在降级实例失效；建议入册配方 = `bring_to_front` →（click 失败则 JS focus）→ 键盘注入 → **回读校验** → insert_text/native-setter 回退链（本批已实现并全绿）。
- **N-D（桥冷启动延迟）**：SSE 订阅头延迟 ~0.9-2.0s（并发 8→18 大致线性缓增）；并发 18 时仍 <2s，无池饱和。
- **N-E（W9-B 附带结论）**：未绑定模型横幅不阻断发送（信息性），空绑定走核默认；「多开新实例开箱可对话」成立（需核在）。

---

## 八、证据清单（本目录）

| 类别 | 文件 |
|------|------|
| 报告 | `w10_3_report.md`（本文）· `memory_timeline.md`（内存/进程时间线） |
| 回合 | `rounds/r2_2i_summary.json` + `r2_2i_turn_{220,240}.json` · `rounds/r3_3i_summary.json` + `r3_3i_turn_{220,240,260}.json`（含 posts/DOM/DB/注入回读） |
| DB 摘录 | `rounds/db_excerpt.json`（5 needle × 三件套逐行） |
| 桥 | `bridge/burst_n8.json` · `burst_n16.json` · `burst_n18.json` · `bridge/bridge_log_excerpt.txt` |
| 红先证 | `redfirst/redfirst_w10_3.json`（20 判据两跑） |
| 自检/端口 | `rounds/port_owner_check.json`（前）· `rounds/port_owner_check_post_shutdown.json`（后） |
| 快照 | `snapshots/{baseline_w10_3,kernel_up,after_220,after_240,gate_recheck_260,mid_w10_3,steady_3i,post_rounds,final_w10_3,ps_tree_now,ps_tree_final,ps_tree_post_shutdown}.json` |
| 帧 | `frames/dev-{220,240,260}_rounds.png` · `frames/setup_dev-{220,240,260}.json` · `frames/recon_dev-220.json` · `frames/dev-220_setup.png` |
| 脚本 | `scripts/`（snapshot/turn_probe/run_round/setup_probe/burst_probe/redfirst/db_excerpt/port_owner_check/kill_tree/wait_ready/launch_instance/kernel_launch/ps_*） |
| 保持运行 | 核 4096（12860）· 桥 8770（32320）· F20 新栈（30912 树：4097/5173/9333/23334）· ps_burst_guard（26596） |

**s0401 口径声明**：本批全部写面 = `test_reports/**`（证据域）+ 各实例自身 userData/instance 日志（运行态自发写入）；**零产品代码/零 public/、零 rules/、零 AGENTS.md/current-note 触碰** ⇒ 无需变更档（`.trae/documents/`）落笔，留痕由本报告承担。
