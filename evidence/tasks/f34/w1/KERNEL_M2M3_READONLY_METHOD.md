# 运行中核 M2/M3 运行期只读确认方法（可照做 · 本叶不执行）

> 性质：**方法文档**（不执行）。本档由 GL-S5-W1-INFRA / f34 叶于 2026-11-02 全离线产出：**未连接 4096/8770、未启停任何核/桥/guard/dev、未跑 live、未做 git 写**；sqlite 一律 `file:...?mode=ro` 只读。
> 用途：给**窗口执行叶**一套「先确认跑的是哪个核构建 → 再用运行期记录判 M2/M3 是否生效」的只读流程；避免「源码在位 = 生效」「版本号 = 生效」两种假闭合。
> 交付判据正本：`checklist.md §七 §7.4-③` + `test_reports/f34/w1/LIVE_PREREQ.md §3`。本档不新增判据，只操作化。

---

## 0. 结论先行（本叶 2026-11-02 20:10–20:20 只读实测）

| 问题 | 结论 | 依据 |
|---|---|---|
| 当前在跑的核是哪个构建？ | **`0.0.0-dev-202610240406`（M13 构建）** | 进程 cmdline 指向 dist 目录 + 该 dist `package.json` version 逐字一致 + exe 尺寸/mtime 与 M13 部署记录一致（§1.2） |
| 该核是否在服务本工程？ | **是** | 4096 LISTEN owner 34132；lease `state=ready` / `actualPort=4096` / `pid=34132`（§1.1/§1.3） |
| M2（human terminate terminal 帧）运行期是否生效？ | **当前不可判定** | **抽样**只读扫描 **0 条**结构化样本（§1.6：21 个最近会话 4316 parts + 21 个 terminate/cancel 主题会话 ≤800 parts/个）；不得据版本号/源码判绿 |
| M3（task-result continuation 带 frameId）运行期是否生效？ | **当前不可判定** | 同上；无 `metadata.taskResult=true` 记录可核对 frameId 同值 |

**版本号 ≠ 含 M2/M3 生效**：版本号只说明构建身份；M2/M3 是否生效必须由**真实 terminate 产生的运行期记录**证明。查不到 = **当前不可判定**（不是红，也不是绿）。

---

## 1. 步骤 A：只读定位「当前在跑的核」（四类证据源）

### 1.1 证据源①：端口 + 进程（只读，不建连）

```powershell
# A1 监听行（IPv4/IPv6 全收，禁 -First 1）
Get-NetTCPConnection -LocalPort 4096 -State Listen -ErrorAction SilentlyContinue |
  Select-Object LocalAddress, LocalPort, OwningProcess

# A2 owner 进程身份（cmdline / 父子 / 启动时间）
$pid4096 = (Get-NetTCPConnection -LocalPort 4096 -State Listen -ErrorAction SilentlyContinue).OwningProcess | Sort-Object -Unique
Get-CimInstance Win32_Process -Filter "ProcessId=$pid4096" |
  Select-Object ProcessId,ParentProcessId,CreationDate,Name,CommandLine | Format-List
```

**实测（2026-11-02 20:1x）**

```
4096  127.0.0.1  owner=34132
34132 opencode.exe  parent=8348  created=2026/11/1 20:00:52
      cmdline = d:\eureka_agent\opencode\packages\opencode\dist\opencode-windows-x64\bin\opencode.exe serve --port 4096
8348  python.exe -m 模块0_核适配层.kernel_guardian   （= lease.guardPid，父子关系闭合）
```

### 1.2 证据源②：构建身份（只读文件元数据，**不启动、不查询核**）

```powershell
$exe = "D:\eureka_agent\opencode\packages\opencode\dist\opencode-windows-x64\bin\opencode.exe"
Get-Content "D:\eureka_agent\opencode\packages\opencode\dist\opencode-windows-x64\package.json" -Raw
Get-Item $exe | Select-Object Length,LastWriteTime,
  @{n='FileVersion';e={$_.VersionInfo.FileVersion}},
  @{n='SHA256';e={(Get-FileHash $exe -Algorithm SHA256).Hash}}
```

**实测**：`package.json` → `"version": "0.0.0-dev-202610240406"`；exe `Length=176447488`、`LastWriteTime=2026-10-24 12:07:24`。
与 `.trae/documents/20261024_模块0_密钥侧M13部署协同通告.md` 的部署记录（"更新后 176447488B / sha256 `46838b0c…`"）尺寸一致 ⇒ **运行中的 exe 就是该 M13 构建**。
（`FileVersion=1.3.14` 是 Electron 打包元数据，**不是**核版本，不得引用为核版本。）

### 1.3 证据源③：lease（文件只读，最权威的「谁在跑、跑在哪口」）

```powershell
Get-Content "D:\eureka_agent\modules\模块0_核适配层\data\logs\kernel_instance.json" -Raw
```

**机判**：`kind=="kernel_lease"` ∧ `state=="ready"` ∧ `actualPort==4096` ∧ `pid==A1 的 owner` ∧ `guardPid==A2 的 parent`；`asOf` 距今 < 5min 视为新鲜，否则标「lease 可能陈旧」并回退 A1/A2 事实面。

**实测**：全部命中（`pid=kernelPid=34132`、`guardPid=8348`、`adopted=false`、`fallback.used=false`、`generation=2`、`asOf=2026-11-02T20:13:34+08:00`）。

### 1.4 证据源④（可选，**仅窗口内允许**）：只读 HTTP 端点

本构建**没有** `/doc`、`/version` 端点；可用的只读端点（源码核对，`src/server/routes/instance/httpapi/groups/`）：

| 端点 | 返回 | 用途 |
|---|---|---|
| `GET /global/health` | `{ healthy: true, version: string }` | **运行期版本**（`global.ts:11-14`） |
| `GET /config` | 配置对象 | 只读，不触发回合 |
| `GET /permission` | 待裁决列表 | 只读 |
| `GET /session/:id/children` / `/messages` | 会话结构/消息 | 只读；**深查消息属取证，不导出** |

```powershell
# 窗口内执行（本叶禁止执行；--max-time 必须有）
curl.exe -s --max-time 5 http://127.0.0.1:4096/global/health
```

> ⚠️ 本叶按红线**未连接** 4096；A4 仅登记为执行叶可用手段。若执行叶取得 `version` 与本档 §1.2 不一致 ⇒ 以运行期读数为准，重新走 M2/M3 判定（旧证据作废）。

### 1.5 核库落点（**关键环境事实**）

运行中核写的是 **`%USERPROFILE%\.local\share\opencode\opencode.db`**，不是 `opencode-dev.db`：

| 库 | 大小 | 最后写入 | 最新会话 | 判定 |
|---|---|---|---|---|
| `opencode.db` | ~16 GB | 实时（本会话在库内） | 2026-11-02（本会话） | **运行期真相源** |
| `opencode-dev.db` | ~673 MB | 2026-11-01 18:29 | 2026-10-29 | 陈旧，**查它 = 假阴** |

> 这与 `AGENTS.md §4.7.1`「核 sqlite = opencode-dev.db」的默认口径不同——**以运行期实际写入为准**；本档只登记事实，不改规则。

### 1.6 本叶抽样扫描口径（结论的覆盖边界）

| 抽样 | 范围 | 结果 |
|---|---|---|
| 批 1：最近会话 | `session` 按 `time_created DESC` 取前 40，实际扫到 **21 个**（命中达上限即停）；共 **4316 parts** | 关键词（`frameId`/`cancelReason`/`taskResult`/`human_terminated`/`terminal`）命中 **20 条，全部为 agent 文本或 grep 输出**，**0 条结构化记录** |
| 批 2：terminate/cancel 主题历史会话 | 标题含 `terminate`/`终止`/`stop`/`cancel` 的 **21 个**会话，各取前 ≤800 parts | 关键词命中 **1 条**（为 grep 工具输出片段），**0 条结构化记录** |

**边界（必须随结论引用）**：这是**抽样**，不是全库扫描；**全库扫描是窗口内动作**（全表 `LIKE` 在 16GB 库上有耗时风险，须带 deadline + `LIMIT`，见 §2.2）。抽样为 0 只能支撑「**当前未发现样本 → 当前不可判定**」，**不能**推出「运行期必然不含 M2/M3」。

---

## 2. 步骤 B：M2 判据（human terminate 的 `cancelReason.terminal`）

### 2.1 判据（五字段 + 三值闭集 + 真实来源，缺一不成立）

| # | 判据 | 机判表达式 |
|---|---|---|
| M2-a | 记录存在且来自真实 terminate | 同一 `session_id` 在 terminate 时间窗（±60s）内存在 `part`/`message` 行，且其 `data` 含 `"cancelReason"` 且含 `"terminal"` |
| M2-b | 五字段齐全 | 解析后 `terminal` 同时含 `frameId`、`state`、`cause`、`actor`、`confirmedAt`，**任一缺失即不成立** |
| M2-c | 形态合法 | `frameId` 匹配 `^trm_` 前缀（字符串前缀，不做模糊匹配） |
| M2-d | 三值闭集 | `actor=="human"` ∧ `state=="cancelled"` ∧ `cause=="human_terminated"`（`cancel-reason.ts:66-71` 闭集） |
| M2-e | 时间戳可读 | `confirmedAt` 为非空时间（ISO8601 或 epoch ms），且 ≥ terminate 发起时刻 |
| M2-f | 非伪造 | 记录来自核写入（库行 `time_created` 落在窗口内 + 有对应 session/part 链），**禁止**手工 `INSERT` 造样本 |

> 驱动方式必须先声明：若由 guard 仲裁驱动，合法三元组是 `guard / failed / (timeout|arbitrated)`；此时套 `human/cancelled/human_terminated` = **判据错误（器械假红）**。

### 2.2 只读 SQL 模板（Python 走 `mode=ro`；Windows 下 sqlite3 CLI 不一定在 PATH）

```powershell
$py = @'
import sqlite3, os, json, sys
db = os.path.expanduser(r"~\.local\share\opencode\opencode.db")   # 运行期库；不是 opencode-dev.db
c = sqlite3.connect("file:%s?mode=ro" % db.replace("\\","/"), uri=True, timeout=10)
sid = sys.argv[1]
rows = c.execute(
  "SELECT id, message_id, time_created, data FROM part "
  "WHERE session_id=? AND (data LIKE '%\"cancelReason\"%' OR data LIKE '%\"frameId\"%') "
  "ORDER BY time_created DESC LIMIT 200", (sid,)
).fetchall()
out=[]
for pid, mid, ts, data in rows:
    try: d = json.loads(data)
    except Exception: continue
    out.append({"part":pid,"msg":mid,"ts":ts,"snippet":data[:600]})
print(json.dumps(out, ensure_ascii=False, indent=1))
c.close()
'@
$tmp = "$env:TEMP\m2_probe.py"; Set-Content -LiteralPath $tmp -Value $py -Encoding UTF8
python $tmp "<TARGET_SESSION_ID>"
```

```sql
-- 等价 SQL（任何只读客户端；先 attach 只读连接）
SELECT id, message_id, time_created, substr(data, 1, 800)
FROM part
WHERE session_id = :sid
  AND (data LIKE '%"cancelReason"%' OR data LIKE '%"frameId"%')
ORDER BY time_created DESC
LIMIT 200;
```

### 2.3 日志侧旁证（只读检索，不当唯一判据）

```powershell
$log = "$env:USERPROFILE\.local\share\opencode\log\opencode.log"
Select-String -Path $log -Pattern "cancelReason|human_terminated|trm_" |
  Select-Object -Last 40 | ForEach-Object { $_.LineNumber.ToString() + ": " + $_.Line }
```

> 日志 400MB+：**必须**加 `-Pattern` 收窄并用 `Select-Object -Last N`；禁止无过滤全读。日志只作旁证（可能被轮转/截断），**判据以库行为准**。

---

## 3. 步骤 C：M3 判据（task-result continuation 与父级 terminal 同帧）

| # | 判据 | 机判表达式 |
|---|---|---|
| M3-a | task 工具产出 part 存在 | 父会话 `part` 中 `tool=="task"`，`state.status=="completed"`，且 `state.metadata.taskResult === true`（严格布尔真，非 "true" 字符串） |
| M3-b | 带 frameId | `state.metadata.frameId` 为非空字符串 |
| M3-c | **与 M2 同值** | `metadata.frameId == M2 的 terminal.frameId`（**字符串完全相等**；禁止前缀/包含/大小写归一） |
| M3-d | 同一父会话 | M3 part 所在 `session_id` == M2 terminal 的 `parentSessionId` |
| M3-e | 零裸 prompt | 同时间窗内桥 `/prompt`（parent 目标）调用计数 == 0（配套 `LIVE_PREREQ.md §9-c`） |

```powershell
# M3 检索（只读；父会话）
python $tmp "<PARENT_SESSION_ID>"      # 同一脚本，关键词已含 frameId/taskResult 路径
```

```sql
SELECT id, session_id, message_id, time_created, substr(data,1,800)
FROM part
WHERE session_id = :parent_sid
  AND data LIKE '%"taskResult":true%'
ORDER BY time_created DESC
LIMIT 50;
```

> M2 与 M3 **必须成对取证**：只有 M2 无 M3 = 父级投影缺失（部分达成，不得判绿）；只有 M3 无 M2 = 来源不成立（不得判绿）。

---

## 4. 步骤 D：查不到历史样本时，最小代价制造一条（**窗口内动作，本叶不执行**）

> 前提：已获窗口授权（D5 第二段）+ 跨线 ack + 资源门通过。**不需要重启核**——当前 4096 跑的已是 `0.0.0-dev-202610240406`，重启只会扩大影响面。

| 步 | 动作 | 判据/注意 |
|---|---|---|
| D-1 | 领 offset（建议 **24**：5197/9357/23557，本叶实测 FREE）并登记 `OFFSET_REGISTRY.md` | 三口实测 FREE + 登记行 append；**不用 baseline 9333** |
| D-2 | 起 offset 实例（无窗旗标，串行启动），attach 共享核 4096 | `runtime_ports_dev-24.json` 三口与计划一致；**不起核、不动桥** |
| D-3 | 在该实例内发起 1 个真实 `task` 子会话（真实 provider） | 子会话出现在 `session.parentID`；记录 `childSid` / `parentSid` |
| D-4 | 对该子会话执行**一次真实 terminate**（UI 人点；或用 executor 的 M4 路径） | 这是唯一「动作」；必须留发起时刻 `t0` |
| D-5 | 只读读回：先 M2（`childSid`），再 M3（`parentSid`），断言 `frameId` 同值 | §2/§3 判据全项；`t0±60s` 窗外不采纳 |
| D-6 | 证据落盘 + 收尾 | `test_reports/f34/w1_live/01_kernel/m2m3_{m2,m3}.json`；按 PID 精确停自有 dev 实例，**不碰 4096/8770** |

**代价**：1 个 offset 实例（≈2.6GB）+ 1 个真实回合；单轮 ≤5min；**核重启 0 次、桥动作 0 次**。
**若 D-3/D-4 无法完成**（provider 不可用 / 无法产生真实 terminate）⇒ 判 **当前不可判定**，**不得**用 fake provider 或手工写库代替（`checklist.md §7.1` fake 不代）。

---

## 5. 诚实边界（必须随证据一起引用）

1. **版本号 ≠ 生效**：`0.0.0-dev-202610240406` 只证明构建身份；不得作为 M2/M3 通过的证据。
2. **源码在位 ≠ 运行期生效**：`opencode/packages/schema/src/cancel-reason.ts:47-71` 与 `opencode/packages/opencode/src/tool/task.ts:292-293` 在位只说明"应该有"，不说明"走过"。
3. **查不到 = 当前不可判定**：不是产品红，也不是绿；登记原因与已扫范围（会话数 / part 数 / 时间窗）。
4. **库落点敏感**：`opencode-dev.db` 自 2026-10-29 起无新数据；在错误的库上查 = **假阴**（不是产品缺证据）。
5. **不许造样本**：手工 `INSERT`、fake provider 注入、改库补字段一律为假闭合（红线）。
6. **本叶未执行**：§1 的实测为**只读文件/进程/端口/库**采集；§1.4 的 HTTP 只读端点与 §4 的造样均为**窗口内动作**，本叶一律未做。
