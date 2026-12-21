# F21 终审收口 · 未闭合项 dossier（A 件）

> 性质：只读研究产出（研究 subagent，2026-10-07 晚）；供主线程呈人类第五次验收 / 终审收口用。
> 范围：note 七字段④所列全部遗留项 + R8/R9 批 GN-004 登记落实项，共 12 项逐项编纂。
> 证据基线：磁盘实读（spec 三件套 / note / 变更档 8 件 / 台账档 / test_reports f21 r9+live 证据目录）；本文件零锚点改动。
> 用语：三值 = 已闭合 / 未闭合 / 当前不可判定；建议四选一 = 现有证据可闭合 / 需人类裁决 / 已过时或被吸收 / 保持当前不可判定。

---

## 总表（一行一项）

| # | 项 | 建议 | 一句话理由 |
|---|---|---|---|
| 1 | N1（D5 替代连坐） | 需人类裁决 | 连坐对象（F17 在场）已退场，替代证据充分但「是否免重跑」是验收口径裁量 |
| 2 | N2（awaitReady api=null 竞速） | 需人类裁决 | 本轮判据（ready 非 timeout）已达标，竞速探针是「是否再要铁证」的裁量 |
| 3 | N3（空态 IDE 入口） | 需人类裁决 | 产品形态取舍（空态是否挂 IDE 入口），非证据问题 |
| 4 | N5（baseline 重启后 UI 轨复验） | 需人类裁决（倾向可闭合） | 前提已失效（baseline 清洁重启消费全部修复）+ t6c10 等价轨 GREEN；仅 baseline UI 专属一跑未做 |
| 5 | O-1（F1 跨侧一致性） | 现有证据可闭合（附备案） | inv H1/H2 定谳桥→核两侧寻址正确 + t6c10 端到端 GREEN 行为级覆盖 |
| 6 | O-3（加 root 可移除活体证据） | 需人类裁决 | R9 各批均未触「移除 root」面，活体证据仍缺，建议并入 Wave3 补一跑或豁免 |
| 7 | D2（rverifyB round-2 帧丢失） | 保持当前不可判定 | 一次性环境扰动窗已消散、F17 交叉核对未做，补验成本大于价值 |
| 8 | R4 C4b（onboarding 直接读数） | 需人类裁决 | 替代证据链已获两个独立实例样本（r4seed + demo2 B′），是否免第三次 spawn 属验收裁量 |
| 9 | obs⑧ kernel 懒拉起腿（24096） | 保持当前不可判定 | F8 plugin 预置仅通道 A + OCM 测试钉死；活体腿待 Wave3 续跑（24096 实例起活） |
| 10 | A11（共享核窗口内消失） | 现有证据可闭合（备案） | 归因链闭合：本方零杀核行 + 后续两起同类核死亡独立归因 f17 + 契约面 A9/A10/A16 独立 GREEN |
| 11 | f17 4 处 spawn 旗标 | 移交协调（四选一外单列） | f17 域文件非 F21 写面；登记在案 + 看护闸兜底实证；随 F17 收口代改 |
| 12 | stale sidecar（attach 不刷新） | 修复中 | S1 subagent 正在修复（r9/sidecar/ 红绿证据已在盘生成中），收口时以其结论为准 |

---

## 逐项编纂

### 1. N1（D5 替代连坐）

- **定义**：demo2 案 D 的 D5 判据（spawn 期间 F17 连坐对象存活恒定）因 F17 连坐对象自行退场而不适用；以替代证据（baseline 恒定 + 用户进程零伤 + kill 白名单落痕）请求闭合——是否接受替代证据为充分。
  登记出处：`test_reports/f21/r8/demo2/demo2_report.md` L136（§六 N1）；呈裁链 = note.md L86（R8 批 GN-004 呈裁清单）+ tasks.md L123。
- **证据现状**：替代证据三件均在盘（demo2_report §八 Z1/Z2/Z3：零残留 + baseline 连坐 + 资源；收尾 kill 白名单落痕）；此后无新证据、无人类裁决记录。严格 F17 连坐重跑需要 F17 在场窗口（预算 ±1 spawn，仅 D 段）。
- **建议**：需人类裁决。
- **呈报要点**：D5 连坐对象已自行退场，是否接受替代证据（baseline 恒定 + 用户进程零伤 + kill 白名单落痕）直接闭合？
  - 选项 A：接受替代证据，N1 闭合；
  - 选项 B：要求 F17 在场窗口重跑 D 段（±1 spawn 预算）取严格连坐证据；
  - 选项 C：判 D5 永久不适用（前提失效），N1 以「判据失效」归档闭合。

### 2. N2（awaitReady api=null 竞速）

- **定义**：R8-1c 的 awaitReady 兜底分支（runtime_ports.ports.api=null 且期望口已 LISTENING 时仍后置处理 ready）缺少「rp 初写 <1s 内调用」的竞速窗口铁证——是否需要补竞速探针。
  登记出处：`demo2_report.md` L137（§六 N2）；限制登记 L106 / L121（M11：CDP 连接 ~39s 错失 E1 窗口）。
- **证据现状**：本轮判据「后置调用已完成实例 → ready（非 timeout）」已达标（demo2 案 E）；竞速特化窗口未捕获，未补跑。改进方向已登记（rp 初写轮询与 CDP 连接并行 + 更早 attach）。
- **建议**：需人类裁决。
- **呈报要点**：awaitReady 兜底分支以「ready 非 timeout」达标，是否豁免竞速探针铁证？
  - 选项 A：豁免，N2 闭合（现判据已覆盖用户可感知面）；
  - 选项 B：随 Wave3 增设竞速探针（rp 初写 <1s 内调用）取「api=null + 就绪」铁证；
  - 选项 C：维持登记，留待后续支线复证。

### 3. N3（空态 IDE 入口）

- **定义**：F2 后空态导航条仅挂 InstanceBadge，IDE 入口（IdePanelDock）在 AgentChat 仅非空态可达——空态是否也应挂 IDE 入口。
  登记出处：`demo2_report.md` L138（§六 N3）；背景 L61。
- **证据现状**：现状 = 空态不可达 IDE 入口；demo2 以 UI 驱动创建 Eureka Agent（3.3s）后可达并加 root 成功——功能路径通，纯形态取舍问题。R9 各批（徽标/文案/位置/blackbox 标识）未触碰该面。
- **建议**：需人类裁决。
- **呈报要点**：空态（还没有 Agent）是否需要直接挂 IDE 入口？
  - 选项 A：维持现状（IDE 入口随首个 Agent 出现，与 F2「空态也挂 InstanceBadge」边界一致）；
  - 选项 B：空态也挂 IDE 入口（新增小改动，随下批实施）；
  - 选项 C：空态入口以引导态呈现（点击引导创建首个 Agent）。

### 4. N5（baseline 重启后 UI 轨复验）

- **定义**：demo2 时点 baseline main 仍为修复前版本（03:46 启动），修复后行为（核口解析/兜底）未在 baseline UI 直接复验——建议按 STARTUP.md 重启 dev 后复验。
  登记出处：`demo2_report.md` L140（§六 N5）；关联登记 = 台账档（20261006_模块0_F21收口通道Bsubagent台账.md）§四 3（baseline 待自然重启消费 D1）。
- **证据现状（2026-10-07 晚已实质变化，证据链）**：
  1. **前提失效**：baseline 已于 2026-10-07 晚清洁重启并消费全部修复——变更档 `20261007_模块0_弹窗全歼_窗口守卫与守护误判修复.md` L131「主线程追记」：baseline 清洁重启（消费全部修复 + CDP 9333 幽灵口释放，就绪 15.5s）；旁证 = `test_reports/f21/r9/unified/p0_boot.json`（16:29 受控重启：vite 5173 / CDP 9334 / kernel 4096 健康 / 桥 8770 pid 4232）+ `test_reports/f21/r9/console/baseline_restart*_stdout.log`（18:0x 段重启日志）。⇒ N5 登记的「baseline 仍为修复前版本」不再成立，D1 修复随之在 baseline 生效（原「待自然重启消费 D1」已被消费）。
  2. **等价轨 GREEN**：`test_reports/f21/r9/console/t6c10_turn.json`（18:13:45，verdict=GREEN）——seed 多开 dev-100（out-offset-100，含全部修复形态）+ 真键盘 trusted 输入（playwright click+type+Enter）→ 核 DB text/tool/text 三件套（会话 ses_eea256365ffeMXSbPkIRHmYbKF；needle `F21R9-T6C10-181345`；db_hit +3.3s；bash 回显原样回传）——修复后「实例可用」端到端成立（dev-100 渲染层 → 桥 → 共享核 4096〔= baseline 重启后的核〕 → DB）。
  3. **未覆盖面**：baseline 自身 UI（5173 页）的显式修复后行为复验（在 baseline 渲染面直接体验核口解析/兜底）无专项证据——t6c10 回合在 dev-100 UI（脚本默认 CDP=9433 / VITE=5273）执行，属「新实例 + 共享核」等价轨而非 baseline UI 轨。
- **判定**：**部分闭合 → 主体可闭合**——N5 的动机（baseline 带旧码误导人类活测）已随清洁重启消除；修复后行为经等价轨 GREEN。仅 baseline UI 专属一跑未执行（可选补强）。
- **建议**：需人类裁决（倾向：接受闭合）。
- **呈报要点**：baseline 已清洁重启消费全部修复、实例真实回合（t6c10）GREEN，N5 是否按「前提失效 + 等价轨 GREEN」闭合？
  - 选项 A：闭合（接受等价轨）；
  - 选项 B：随 Wave3 在 baseline UI（5173）补一次显式复验（核口解析/兜底一跑）后闭合；
  - 选项 C：维持登记。

### 5. O-1（R8 批 GN-004：F1 跨侧一致性）

- **定义**：F1（shared 核口对齐实际基线核口）修复的跨侧一致性——KERNEL_MIRROR_BASE_URL / 桥→核寻址 vs 实际核口——未被验证覆盖，登记待补验。
  登记出处：note.md L86（R8 批 GN-004 终审：O-1 定义与「本 note 七字段④登记待补验」处置）；tasks.md L123（落实项 O-1/O-3）。
- **证据现状（R9 批已获行为级覆盖）**：
  1. 桥→核侧（shared）：`test_reports/f21/r9/inv/inv_report.md` H2 证伪「上游核引用陈旧」——桥 8770 `/api/session/status` 返回 = 4096 直连同集投影（上游=4096 核实，L61-65）；
  2. 桥→核侧（自迭代）：inv H1——self-iteration-20000 sidecar `kernelBaseUrl=http://127.0.0.1:24096` 指向正确 + /healthz 200 + /api/session/status 200（58~79ms 代理链通，L47-55）；
  3. 端到端：t6c10 真实回合 GREEN（渲染层→桥→共享核→DB 全链行为级）；
  4. demo2 案 D（此前已有）：rp.kernel=4097 对齐基线实际口。
  未单独断言的窄面 = KERNEL_MIRROR_BASE_URL 环境变量本身的镜像链专项读数（无直接证据，但其行为面已被回合链覆盖）。
- **建议**：现有证据可闭合（附备案：随终审呈报归档；如需铁证可在 Wave3 顺手加一条 mirror 链断言，非阻断）。
- **呈报要点**：（备案式，非阻断）O-1 跨侧一致性已由 inv H1/H2 + t6c10 行为级覆盖，是否认可闭合或要求 Wave3 补 mirror 链专项断言？

### 6. O-3（R8 批 GN-004：加 root「可移除」活体证据）

- **定义**：R8-4 IDE 加 root 的「可移除」（移除已添加 root）缺活体证据，登记待演示批补。
  登记出处：note.md L86（R8 批 GN-004：O-3 定义与「登记待演示批补」处置）；tasks.md L123。
- **证据现状**：R9 全部批次（Wave1/Wave2/弹窗全歼/t6c10）证据目录均未触及「移除 root」操作面；unified（Wave3）在盘证据仅 Phase0 五帧（p0_boot/badge/blackbox_panel/gate_header/confirm_modal），无 root 移除用例。活体证据仍缺。
- **建议**：需人类裁决。
- **呈报要点**：IDE 移除 root 的活体证据未随 R9 批补验，如何处置？
  - 选项 A：随 Wave3 统一活测补一跑（加 root → 移除 root → 树更新）；
  - 选项 B：豁免（加 root 主链已 GREEN，移除属低风险附属面，通道 A 测试覆盖即可）；
  - 选项 C：维持登记留后续支线。

### 7. D2（rverifyB round-2 帧丢失，环境扰动窗）

- **定义**：2026-10-06 22:40 窗口 round-2（marker C/D）核侧执行成功但渲染层零帧——判定为环境扰动（并行分支高扰动窗口），当前不可判定，建议与 F17 交叉核对。
  登记出处：`test_reports/f21/live/rverifyB/rverifyB_report.md` L27-28 / L98（§五 D2）/ L178；台账档 §四 1；note.md L17（七字段⑤）。
- **证据现状**：无新证据。22:40 窗口的一次性条件（并行分支扰动、当时实例组合）已消散；F17 侧交叉核对未执行。同期根因族（桥 SSE 饿死）已由 R9-2β F1~F4 根修并在桥受控重启后实证恢复（SSE 245 帧/20s）——但 D2 窗口发生于修复前，无法回溯复算。
- **建议**：保持当前不可判定（理由：一次性环境窗已消散、不可回溯复算；补验需重建同等扰动组合，成本大于价值；D1 同链缺陷已修复并活体复验，D2 无独立产品红证据）。
- **呈报要点**：无需裁决（维持登记；如人类要求，可与 F17 台账做一次时间线比对后归档为环境事件）。

### 8. R4 C4b（onboarding 旗直接读数，证据链替代待认）

- **定义**：seed 迁移 C4b 判据（新实例 renderer store 的 `onboarding-completed='true'` 直接读数）因器械 + 环境限制无法取得直接帧，以「代码 entailment + 主 UI 涌现 + 前态对照」证据链替代——替代是否被接受待裁决。
  登记出处：`test_reports/f21/live/r4seed/r4seed_report.md` L17 / L25 / L94-97 / L132（待裁决：接受替代 or 第三次 spawn）；台账档 §四 2；note.md L17。
- **证据现状（替代链已获第二个独立样本）**：r4seed attempt1（主 UI 涌现 + 主进程 supported 翻转 + 机制 entailment：dispatch 与 setItem 相邻同步）；**新增**：demo2 案 B′（2026-10-07）self-iteration-20000 实例「配置 seed 已读取并删除」日志（06:44:54）+ 首启跳过 onboarding + providers=61 携带——同一 seed 读删应用链在第二个独立实例上涌现级复现（demo2_report.md §九-2 / B2.7-B2.9）。直接读数帧仍缺（结构性：无稳定通道读新实例 renderer store）。
- **建议**：需人类裁决。
- **呈报要点**：C4b 现有「日志链 + entailment」替代证据已跨两个独立实例（r4seed dev-100 + demo2 self-iteration-20000）一致复现，是否接受替代判达成的结论？
  - 选项 A：接受证据链替代，C4b 判达成、R4 全闭合；
  - 选项 B：追加第三次 spawn 取直接读数（需豁免「不得多次反复」预算；建议窗口：并行分支停 + .vite-offset-100 预热 + 连接延后）；
  - 选项 C：维持当前不可判定（登记「机制多因」备注后归档）。

### 9. obs⑧ kernel 懒拉起腿（自迭代核 24096，器械时序）

- **定义**：R7 obs⑧ 自迭代点火专项中 kernel 24096 懒拉起腿——新实例 fresh 数据根处于 onboarding 首窗、ensureReady 单次调用遇 Redux-not-ready（显式可重试态）——判当前不可判定（器械时序），留后续批补验。
  登记出处：`test_reports/f21/live/rverify/rverify_report.md` L29 / L41 / L59；note.md L17；tasks.md R7 行。
- **证据现状**：根因已升级认知并代码级修复——R9-2α H1 定谳「自迭代发命令立即失败的真根因 = 核 plugin dev 版本号不在 registry → 安装失败 → prompt 全 Die」（inv_report.md L52-54）；R9-2β F8 = OCM `preseedKernelPluginDeps` vendored 预置（通道 A 红 9/9→绿 9/9 + OCM 测试钉死）。**活体验证（24096 实例起活 + ensureReady 成功）未做**——受「不新增实例」约束显式留 Wave3（`20261007_模块0_桥过载与实例可用性修复.md` §残留与登记 4）；unified（Wave3）在盘证据仅 Phase0，自迭代形态真实回合未见证据。
- **建议**：保持当前不可判定（理由：代码级根因已修 + 测试钉死，但「kernel 懒拉起腿」的活体判据按定义须 24096 实例起活实测；Wave3 续跑后即可判——与第 11 号 Wave3 缺口同根，建议合并补验）。
- **呈报要点**：无需即时裁决；Wave3 续跑完成后随 R9 批 GN-004 一并定值。

### 10. A11（demo 案 A：共享核窗口内消失）

- **定义**：R8 demo 案 A 断言「共享核未被杀」——观测窗内 4096 owner（pid 27488）消失（k0=[27488]→k1=[]），dev-100 全日志无杀核行、有共享复用行，窗口与并行分支/F18 活动同期——判环境扰动、当前不可判定。
  登记出处：`test_reports/f21/r8/demo/demo_report.md` L39 / L62-66（§1.4 归因）；note.md L86（R8 批 GN-004 呈裁清单）。
- **证据现状（归因链其后闭合）**：
  1. 本方零因果：demo 案 A 全日志零杀核行 + kill 白名单落痕（§1.4 / §1.6）；
  2. 契约面独立 GREEN：A9（runtime_ports.kernel=4096）/ A10（无独占核）/ A16（ensureReady 复用 `{restarted:false}` + opencode Δ=0）均闭合——「共享核不被本代码路径杀死」的契约面已独立证明；
  3. 同类事件后续两起均独立归因 f17：`20261007_模块0_桥过载与实例可用性修复.md`（共享核 4096 于 ~15:11-16:06 死亡——外部事件，本批未 kill 除桥外任何进程，以端口连接拒绝 + 进程谱排除）；弹窗全歼档 §5.5（t6c 回合被 f17 ZB14 轮 reset 杀停，核日志 17:52 断与 f17 D_STATUS 17:51:04 吻合）。⇒ demo 窗口核消失的「环境扰动」归因由后续重复模式坐实（f17 杀核为当时窗口的已知活动源）。
- **建议**：现有证据可闭合（备案：A11 以「环境归因成立 + 契约面独立闭合」结案；严格复跑需重建 demo 窗口，价值低）。随终审呈报备案即可，不单独占裁决题。
- **呈报要点**：（备案式）A11 环境扰动归因已由后续两起同类核死亡事件（均归因 f17）+ 契约面 A9/A10/A16 独立 GREEN 坐实，是否认可闭合？

### 11. f17 4 处 spawn 旗标（协调项）

- **定义**：f17 脚本族 4 处 taskkill 子进程 spawn 无无窗旗标（`test_reports/f17_r4/d/d_d_seq.py:247/250/351`、`d_d_run_arm.py:289`——本轮实读复核：四行均为裸 `subprocess.run(["taskkill", ...])`）；弹窗全歼批对 f17 域仅清单登记不代改（105 点仅清单，写面纪律）。
  登记出处：`20261007_模块0_弹窗全歼_窗口守卫与守护误判修复.md` §5.3 + 追记「残余登记」；note.md L16（七字段④残余 a）。
- **证据现状**：登记在案；实锤证据 = t6a_spawn_400.json（+46.9s 两窗归因 f17 d_d_seq taskkill，生拍双抓）；**兜底在岗** = 看护闸 console_watch 即时隐藏 f17 分支弹窗（t5_attribution.md：8 事件 6 条归 f17）——人类可感知面已被压住。代改属 f17 域写面，F21 不越界。
- **建议**：移交协调（四选一之外单列：本项不属 F21 闭合面）。处置 = f17 域代改 4 处 + 看护闸持续兜底；随 F17 支线收口核对清零。
- **呈报要点**：（知悉式）f17 4 处旗标已登记待协调、现由看护闸兜底；是否需要主线程跨支线协调代改（一句话知会即可，无需选项）。

### 12. stale sidecar（attach 路径不刷新，修复中）

- **定义**：实例目录复用时 attach 路径不 rewrite sidecar——诊断面缺陷：`test_reports/instances/dev-100/logs/bridge_instance.json` 仍指 16:33 双孤儿事件的死桥（pid 33844 / port 8771），而现役桥 = 4232@8770；消费方读旧 sidecar 会误导诊断。
  登记出处：`20261007_模块0_弹窗全歼_窗口守卫与守护误判修复.md` 追记「残余登记」；note.md L16（七字段④残余 b）；侧证 = `20261007_模块0_桥过载与实例可用性修复.md` §桥受控重启验证（默认路径 sidecar 残留旧 pid 属多实例既有形态）。
- **证据现状**：**修复中**——S1 subagent 正在修复；本轮研究期间 `test_reports/f21/r9/sidecar/` 已在盘生成红绿证据（probe_attach_refresh.py + red.json / green.json + red_case/green_case 双形态 sidecar 快照 + presnap 改前快照 bridge_guardian.py / start_dev.py），方向 = attach 时刷新/回正 sidecar。收口时以 S1 结论为准，本 dossier 不预判。
- **建议**：修复中（不适用四选一；待 S1 闭合后按其变更档定值）。
- **呈报要点**：无需裁决（随修复批呈报）。

---

## 附：dossier 之外的新发现 / 提请注意项（研究期实测）

1. **baseline GES HTTP 500 信号（20:50:42）**：`test_reports/f21/r9/console/baseline_restart2_stdout.log` 尾段（重启后 ~2.75h）出现 `GlobalEventStream connect failed: HTTP 500` ×2，同时段 ApiServer isRunning 恒 true。GES 500 在既有归因中与「核死/桥断链」关联（桥过载档：GES 因核死重连 500）。建议第五次验收呈报前先跑一次核/桥健康快照（healthz + /api/session/status + 三通道对账探针），避免人类验收窗口撞上同类环境事件。
2. **Wave3「统一全面活测（双形态）」实际在盘证据仅 Phase0**：unified/ 目录 = p0_boot/badge/blackbox_panel/gate_header/confirm_modal 五帧 + p0_proc_map + 工具库；台账（20261006 台账档 L40）记「首轮中断 → 已续接」。**自迭代形态（24096）实例内真实回合未见在盘证据**——与 obs⑧ kernel 腿（第 9 项）同根。若第五次验收以「全面活测（双形态）」为口径，需 Wave3 续跑完成，或在呈报中明示口径 =「regular 形态真实回合 GREEN（t6c10）+ 自迭代形态代码级修复待活体」。
3. **cherry 上游 powershell 调用点（CodeToolsService / OvmsManager）仅登记未补旗标**（弹窗全歼档 §5.6 残余 3）：低频路径，但人类在 cherry 内触发相关功能时仍可能弹 PS 窗——与「弹窗全歼」死命令的完全闭合有残距，建议随 Wave3 或下批一并处置。
4. **历史一次性探针未代改旗标**（§5.6 残余 4）：旧 test_reports 脚本复用前须先补旗标——登记在案，提醒执行侧遵守。
5. **台账编号卫生**：`20261006_模块0_F21收口通道Bsubagent台账.md` L38 与 L40 均编号「11」（弹窗全歼批与 Wave3 撞号）——主线程回填时可顺手改正（Wave3 应为 13 或重排）。


---

> **O-1 处置更正（2026-10-07 晚）**：原「现有证据可闭合（备案）」判定被跨执行流 21:10 健康快照（GES 500 循环 = 桥核口锚死 4096 vs 核 4097）+ Wave3 F1 活测证伪——该窄面确系活断链；**已由 S4 F1 修复（重锚自愈，实弹 4.26s 验证）闭合 ⇒ 升级为「已闭合（修复链）」**。
