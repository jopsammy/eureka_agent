# F21 R16 批 Lane n1：「会话消失半天后又出现」事实核查 + 机制定位报告

> 任务：核查人类原话「我有一次会话消失了。然后半天之后有飞了出来了」是否存在此事实 + 若存在定位机制。
> 姿态：只读调查（零产品改动）；探针轻量只读（纯 Python SQLite 只读 + 日志流式扫描，无子进程 spawn、无 CDP、无注入）。
> 环境：dev 21136 / 核 4096（pid 9044，19:56 GUI 拉起）；核 DB = `opencode-dev.db`；cherry 登记簿 = `CherryStudioDev\Data\agents.db`；时间 = 本机 UTC+8。
> 纪律：§4.16（无窗、脚本 deadline 60~115s、单跑 ≤5min、收尾零残留——全程未起任何常驻进程）。

---

## 一、事实判定（结论先行）

**判定 = 部分成立（数据级事实确证；人类所指"那一次"单点会话无法钉死到具体 id）。**

1. **「会话消失期 → 批量出现」的登记延迟事实：确证存在，多例，量级 0.5h～18.8h（与"半天"吻合）。**
   - 最近 7 天（10-04 起）实测 **160 个会话**「核已存在（time_created）- cherry 登记簿无行」延迟 >30min，其中 **最大 1125.5 分钟 ≈ 18.8 小时**（10-04 01:43 创建 → 10-04 20:28:51 批量登记）；**10-08 组 823min ≈ 13.7h**；**10-07 组 581.8min ≈ 9.7h**；**10-09 单例 90.2min**。
   - 批量登记时刻（=「飞出来」的时刻）实证：10-04 20:28:50-51 一次性登记 **101 行**；10-07 13:28:40 登记 21 行；10-08 15:14:11 登记 25 行；10-09 18:44:35 登记 1 行。
   - 另有 **63 个 10-04 窗口会话至今仍是 K2C**（核有 / cherry 无），永久性缺席 —— 回填只检查核列表前 ~100 条（见 §四）。
2. **边界如实登记**：
   - 所有小时级延迟实例 **100% 为测试/多开实例会话**（内容 = 机械测试指令 / itest / W2-PAR / 「分布式系统」注入模板 等），**未发现人类手聊主会话出现小时级延迟**（人类样本 ed617/ed6b0/ed6e852 均为"UI 行先行、镜像即时合并"的正常路径，延迟 −0.5min 级）。
   - 这些延迟行登记为 **kernel-mirror 镜像行**（`configuration.mirror=1`）；**09-29 E19 过滤器后主列表默认不显示镜像行**——因此「回填批」在**主列表**上不可见（09-29 前可见）；主列表人员可见面 = **委派区（子会话随父登记即现）**、E62 远端行（见 §四-3）与 09-29 前的主列表。
   - **人类感知面本地对应残余**：R15V 已复现「首页→点智能体 tab 冷挂载主会话不拉 GetHistory（仅委派卡无历史）」——该残余属"会话内容缺席"，恢复条件是 reload/直入，与"半天"量级不符；本 lane 判定其为**同一感知族的另一成因**（内容缺席而非登记缺席），不作为"半天"事实的机制。

---

## 二、异常会话扫描结果（最近 3 天 + 全史回溯窗口）

### 2a. 核侧（opencode-dev.db，2927 行 session 表）

| 扫描项 | 结果 | 证据 |
|---|---|---|
| `time_archived` 非空（近 3 天） | **0** | `out/scan1.json` |
| `time_created → time_updated` 跨度 >3h | 1 例（长寿命人性会话，非异常） | `out/scan1.json` |
| time_updated < time_created（时间倒挂） | 0 | `out/scan2.json` |
| metadata 异常（非空怪异值） | 0 | `out/scan1.json` |

### 2b. cherry 侧（agents.db，2551 行 sessions 表）

| 扫描项 | 结果 | 证据 |
|---|---|---|
| `created_at` 显著晚于核 `time_created`（>30min，近 7 天） | **160 例**（10-04:100 / 10-05:2 / 10-07:33 / 10-08:24 / 10-09:1） | `out/late_classified.json` |
| source 分布（近 3 天） | user 1223 / delegation 982 / governance 341（全库；无近期翻转可追溯） | `out/scan1.json` |
| workspace_key 异常（近 3 天） | 无新增异常；NULL 行为 delegation/governance 惯例 | `out/scan1.json` |
| 重复 agent_session_id 行 | **0** | `out/scan2.json` |
| 孤儿子会话（parent 不存在） | **0** | `out/scan2.json` |
| 行更新跨度 >3h | 128（= 长聊会话，正常） | `out/scan1.json` |

### 2c. 交叉差分

| 项 | 结果 | 证据 |
|---|---|---|
| K2C（核有 / cherry 无）近 3 天 | **0**（D1 口径达标） | `out/scan1.json` |
| K2C 全窗（10-04 起） | **63**（全部为 10-04 00:04~01:15 f13 itest/空会话/GN-004 类；15 例 parent 非空；按 agent：None 32 / eureka 13 / GN-004 9 / Geass 3 / Homura 3 / build 3） | `out/missing.json` / `n16_miss.py` 输出 |
| C2K（cherry 有 / 核无，幽灵） | 114（全部为 10-08 前历史行，近期 0 新增——归因历史迁移幽灵口径） | `out/scan1.json`、`out/scan2.json` |

---

## 三、候选时间线（T0=核创建 → T1=cherry 登记 → 消失期 → 复现）

| # | 候选组 | T0（核创建，本地时） | T1（cherry 登记） | 消失期 | 复现方式 | 证据 |
|---|---|---|---|---|---|---|
| C1 | 10-04 批（f13 itest + 91 个 0 消息空会话爆发〔该爆发组已随本批登记；另 63 例更早的 00:04~01:15 itest 类永久残留〕） | 10-04 00:04~02:14（当日核会话共 184 个，其中 101 个随本批登记） | **10-04 20:28:50-51**（单刻登记 101 行） | **最长 18.8h** | 核就绪回填批（app 冷启动） | `out/windows.json`、`out/boundary.json` |
| C2 | 10-07 批（「分布式系统」注入会话 + explore 子会话） | 10-07 01:51~06:34 | **10-07 13:28:40**（登记 21 行） | **7~9.7h** | 同上 | 同上 |
| C3 | 10-08 批（W2-PAR 并行测试 + 上午注入会话） | 10-08 01:31→09:07 | **10-08 15:14:11**（登记 25 行） | **6~13.7h** | 同上（含 01:31 窗口事件缺失子案） | 同上 + `out/kernelwin2.json` |
| C4 | 10-09 单例（ses_ee00ec3e，1 消息） | 10-09 17:14:25 | **10-09 18:44:35** | 90min | 同上 | `out/scan3.json` |

**人类样本对照（正常路径，非延迟）**：`ses_ed617ed4`（cherry UI 行 15:40:10 → 核会话 15:40:37 → 镜像行 15:40:37 → 即时合并，延迟 −0.46min）；`ses_ed6e852f`（UI 11:52:18 → 核 11:52:59）；`ses_ed6b0fb0`（UI 12:46:06 → 核 12:53:26）——均**持续可见、无消失期**（3/3）。

**C3 子案（机制上最有信息量）**：10-08 01:31:11~01:32:20 的 7 个会话（W2-PAR 测试组）延迟 823min。周边会话（01:20:13、01:44:44）却为秒级登记 ⇒ **主 app 当时在线，但恰在 [01:31, 01:44] 约 13 分钟窗口漏收这批出生事件**；同一时刻并行的另一实例（dev-140）对其中 ses_ee894adf0 的镜像登记仅 +0.2s（`dev-140\userData\Data\agents.db` 实证）⇒ 核事件广播本身正常，属该 app 连接/消费窗口的局部缺口。该 gap 根因因 10-08 cherry 日志已轮转**不可回查（未闭合）**。

---

## 四、机制定位（证据链）

### 4.1 登记链本体 = D1 核镜像登记（两条腿）

- **出生事件腿**：`startKernelMirrorRegistration`（`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:4831`）挂 GES tap（`session.created/updated` → `handleKernelMirrorBirthEvent` :4674 → `registerKernelMirrorSession`），**仅在 app 进程在线且收到事件时即时登记**（日志实证 `Kernel mirror session registered`，如 10-11 12:15:56/12:18:02 秒级；dev-140 对其余实例会话 +0.2s）。
- **冷启动差集回填腿**：`reconcileKernelMirrorSessions`（:4733）——触发锚 = ①核就绪事件（甲）②启动定时器+指数退避（乙，上限 10 次/3min，成功后**静默静默不周期**（:4842-4870））。回填源 `listKernelSessionsFromKernel`（:5299）对 `GET /session` **不带分页参数**——核默认页 = 100 ⇒ **回填只检查核会话列表前 ~100 条**（日志实证 `kernel mirror reconcile done {"listed":100,...}` ×40）。
- **登记延迟的直接机制**：会话创建时若**本 app 不在线/未连接**（多开测试实例共享核 4096，各自独立 userData/agents.db——`test_reports/instances/dev-*/userData/Data/agents.db` 20 处实证），该 app 的登记簿不会有行；直到**下一次核就绪（app 重启/核重启）**，回填腿一次性补齐（= 批量"飞出来"）。
- **100 条上限的后果**：漏登记会话一旦滑出核列表前 100（如 10-04 的 63 例），**永不回填** ⇒ 永久性 K2C（63 至今在案）。

### 4.2 「消失期」可见性判定（为什么 09-29 后主列表看不到镜像行）

- `listSessions` 默认过滤：`parent_session_id IS NULL` + `source IN ('user', NULL)` + **`configuration.mirror != 1`**（E19 过滤器，`SessionService.ts:380-386`；已核当前构建产物 `out/main/index.js:129231` 在案）。回填行 `configuration = {"kind":"kernel-mirror","mirror":true}`（`SessionService.ts:995-996`）⇒ **主列表不可见**；`includeAllSources` 逃生门在渲染层无 UI 调用点（`useSessions.ts:36-43` 仅传 workspaceKey）。
- 而后台可见面照常：委派区 `listChildSessions`（无 mirror 过滤）——**子会话随父会话窗口在回填时"飞出"**；门控/blackbox 环为全谱消费面。
- 镜像行与 UI 行同 id 时走**合并仲裁**（`SessionMessageService.ts:572-664`：重指子行/消息后删除镜像行）——人类会话正常路径（今日日志 `mirror row merged into UI row` 对 ed617/ed6b0/ed9123ef 等 4+ 例，即时）。

### 4.3 次级通道（一并登记，非主机制）：E62 同仓远端行

- 跨实例「同仓一致」索引 `<workspace>/.eureka/sessions.index.jsonl`（`workspaceSessionIndex.ts`；实存 `D:\eureka_agent\.eureka\sessions.index.jsonl`，952 行，**当前仍有写入**；instanceTag 含 f17=391 / dev-default=357 等）。写侧 add-only + 墓碑（仅 2 条）；读侧**每进程惰性读一次**（:79-115 注释自认"同进程运行期内其他实例新增的远端行需下一进程周期可见"）。
- 消费语义 = `listSessions` 合并 remote 行（:443-473）——**列表面可见、内容面隔离**；**远程行绕过 E19 过滤**（合并发生在 where 之后）。当前 remote-only 行 **587 条**（主库无行）。
- 判定：该通道同样能产生「他实例会话在下次启动才出现在列表」（小时~半天级由重启时机决定）和「被本地镜像行顶掉后从列表消失（exclude→E19 隐藏）」两种时序；本批未找到指向某单一人类会话的确定性证据，**列为次级候选（未闭合）**。

### 4.4 一句话机制

**「消失半天后出现」= 核镜像登记的"在线才登记 + 冷启动一次性回填（仅核前 100 条）"机制：app 未在线期间（或出生事件窗口缺口，如 10-08 01:31 子案）创建的核会话在 cherry 登记簿缺席（消失期）；下次 app 核就绪回填时按批补登记（出现）；09-29 后补登记行为镜像行、主列表默认隐藏，可见面为委派区/远端行/（09-29 前为主列表）。**

---

## 五、器械自检与红先证（§4.13）

**器械自检（观测动作发生性）**：
- 核 DB 读命中：`session` 表 **2922→2927 行**（多次采样递增，读动作发生）；cherry `sessions` **2546→2551 行**；
- 日志扫描命中：cherry 主进程日志 **61 个文件全扫**，符合关键词行 `mirror_merge=10 / mirror_registered=25 / reconcile_done=40 / reconcile_fail=40 / reg_started=9 / healed=7`（>0）；
- 核日志窗口扫描：10-07 17:28–17:48Z 窗口 **3272 行 / 目标会话 78 行**；E62 索引 **952 行**均实读到内容。

**红先证（判据能红）**：
- RED-1：不存在 id `ses_DOESNOTEXIST_R16N1` 在**两库各返回 0 行**（期望为空 ⇒ 查询/判据非恒真）——`out/final_checks.json.redproof_nonexist`；
- RED-2（延迟判据区分力）：同一"延迟"计算对两真实样本产出显著不同值：人类样本 ed617 = **−0.46min**（UI 先行，负值）vs 延迟样本 ee894adf0 = **+822.99min** ⇒ 判据有区分力、非恒定值。

**纪律**：全部探针 = 单次 Python 只读脚本（内建 deadline 60~115s）；**未 spawn 任何常驻进程 / 未起浏览器 / 未重启 dev/核/桥 / 未杀任何进程**；无窗口弹出（脚本无子进程）。

---

## 六、未闭合项（如实登记）

1. **人类语料单点未钉死**：无法把「那一次」对应到具体会话 id —— 需人类补时间/标题线索（如为本人手聊主会话，则现有数据中不存在小时级延迟案例，提示那条记忆更可能是"内容缺席"族〔4.2 委派区/GetHistory/tab-switch 残余〕或更早时期〔09-29 前，镜像行直穿左栏时期〕）。
2. **10-08 01:31 出生事件 13min 缺口根因**：cherry 10-08 日志已轮转（现仅存 10-10/10-11），不可回查；旁证仅剩 dev-140 的 +0.2s 镜像行（证明核广播无恙）。
3. **回填 100 条上限**：`listKernelSessionsFromKernel` 无分页参数 ⇒ 63 例 10-04 K2C 永久残留 + 潜在未来残留（机制已在 §4.1 钉死，修复与否留批间裁决）。
4. **E62 远端行通道的消失/出现时序**：587 remote-only 行 + 惰性读一次缓存 + exclude→E19 组合效应未做活体复现（只读调查范围内未跑 UI 探针）。
5. 09-29 前「镜像行直穿左栏」时期是否与人类记忆对应（预-E19 主列表可见回填批）——历史窗口（09-25/09-26 批 8~18h 延迟在案：`out/scan3.json` top_delay）可作回溯支撑，但无人类观测记录互证。

---

## 七、证据文件索引（复算入口）

- 脚本：`n1_schema.py` / `n1_scan.py` / `2_probe.py` / `3_delay.py` / `4_creators.py` / `5_cherrylog.py` / `6_windows.py` / `7_boundary.py` / `8_classify.py` / `9_view.py` / `10_humanlike.py` / `11_kernelwin.py` / `12_kernelwin2.py` / `13_activity.py` / `14_e62.py` / `15_final.py` / `16_miss.py` / `17_instancedb.py`
- 产出 JSON：`out/schema.json` `out/scan1.json` `out/scan2.json` `out/scan3.json` `out/boundary.json` `out/windows.json` `out/late_classified.json` `out/missing.json` `out/creators.json` `out/cherrylog.json` `out/kernelwin.json` `out/kernelwin2.json` `out/activity.json` `out/humanlike.json` `out/e62.json` `out/final_checks.json`（+ 同名 .txt 摘要）
- 关键代码锚：`EurekaAgentService.ts:4831/4733/5299/4674`；`SessionService.ts:378-386/874`；`SessionMessageService.ts:572-664`；`workspaceSessionIndex.ts:79-115/164`；`useSessions.ts:36-43`
- 关键实证：`test_reports/instances/dev-120|140|160/userData/Data/agents.db`（多开实例各自独立登记簿；dev-140 对 ses_ee894adf0 镜像登记 +0.2s）；`D:\eureka_agent\.eureka\sessions.index.jsonl`（E62 索引 952 行）
