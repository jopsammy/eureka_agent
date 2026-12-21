# L-STAT —— 本工程「git 式回滚」用量统计与 ROI（纯只读研究）

- 叶角色：L-STAT（只提供数据，不下战略结论；不宣称闭合）
- 采集时间：2026-11-02（本地时区 UTC+8）
- 写入范围：仅本文件。未改任何产品代码 / 未启停 dev / 未 kill 进程 / 未写 public/ 与 rules / 未对任何仓执行写操作。
- 数据面：
  - 主库 `C:\Users\jopsa\.local\share\opencode\opencode.db`（15.15GB，`file:...?mode=ro` + `PRAGMA query_only=1`）
  - 副库 `opencode-dev.db`（673MB）、`opencode-local.db`（553KB）
  - 日志 `C:\Users\jopsa\.local\share\opencode\log\opencode.log`（422,748,515 B；UTC 时间戳，报告中已 +8 折算为本地口径说明）
  - 影子仓 `~/.local/share/opencode/snapshot/global/ee07c444da3ef7d99067a020116bfa8f3c5793da/objects`
  - 文档/证据 `D:\eureka_agent\.trae\documents\`、`D:\eureka_agent\test_reports\`

## 0. 术语切分（组级契约，严格执行）

| 术语 | 判定依据（源码） | 本报告口径 |
|---|---|---|
| **快照调用** | `snapshot.track()` / `snapshot.patch()` / `snapshot.cleanup()`（`opencode/packages/opencode/src/snapshot/index.ts:768` 导出面） | 每步高频，**不计入回滚** |
| **回滚（git 式）** | `snapshot.restore()`（`index.ts:382`/`785`）、`snapshot.revert()`（`index.ts:788`），以及外部手工 git 回滚 | **本报告统计对象** |
| **patch** | `git diff --cached` 生成展示用 diff（part `type="patch"`，写入消息树） | **不是回滚** |

回滚的会话级入口：`POST /session/:sessionID/revert` → `SessionRevert.revert()`（`session/revert.ts:38-88`），内部 `snap.restore(session.revert.snapshot)`（仅当已存在 revert 快照，L71）+ `snap.revert(patches)`（L72）；`unrevert` L90-98 再 `snap.restore` 一次；`cleanup` L100-134 只删消息/清 revert 列，不再回滚文件。
**关键副作用（可作为历史证据源）**：revert 时写 `storage.write(["session_diff", sessionID], diffs)`（`revert.ts:76`）。全仓生产代码中该 key 的唯一写入点即此处（Q8 扫描 55 处引用，`packages/opencode/src` 内唯一写 = `session/revert.ts:76`；其余为 app/tui 读取、share 导出、测试）。⇒ `~/.local/share/opencode/storage/session_diff/*.json` 文件 = 历史 revert 调用产物。

---

## 1. 总步数（loop step）

| 项 | 值 | 查询 |
|---|---|---|
| 日志总行数 | 1,528,226 | Q9 |
| 日志时间跨度（UTC） | 2026-06-23T13:11:30 ～ 2026-11-01T18:26:01 | Q9 |
| 折算本地（+8） | 2026-06-23 21:11:30 ～ 2026-11-02 02:26:01 | 推断（+8 固定偏移） |
| `message=loop` 行（全部项目） | **117,027** | Q11 |
| `message=loop` 且 `session.id ∈ eureka 会话集` | **97,141** | Q12 |
| eureka 步数覆盖日 | 2026-10-04 ～ 2026-11-01（每日 873 / 7181 / 8081 / 9196 / 3849 / 2284 / 2061 / 5528 / 2189 / 1223 / 24 / 938 / 1360 / 3852 / 3481 / 3603 / 4564 / 4285 / 4040 / 3864 / 4596 / 2120 / 2704 / 2698 / 2687 / 1823 / 4138 / 1546 / 2353） | Q12 |

- 单行 `message=loop session.id=ses_xxx step=N` = 一次 step 完成（`step` 为会话内计数，非全局序号，故不能用 `max(step)` 求和）。
- **当前不可判定**：2026-10-03 之前 eureka 的步数（日志中无这些 session.id 的 loop 行；2026-08-15/16 仅见 40 次 track，会话或已删除/ID 不可回溯）。

## 2. 改文件工具调用数（part 表，按实际 schema 解析 data JSON）

表结构（Q3）：`part(id, message_id, session_id, time_created, time_updated, data)`，`data` 为 JSON 文本（`"type":"tool"` + `"tool":"<name>"`）。

| 工具 | 全部项目（主库 437,156 part） | **仅 eureka**（Q6） |
|---|---|---|
| edit | 21,355 | **20,240** |
| write | 8,069 | **7,762** |
| **edit+write 小计** | **29,424** | **28,002** |
| bash（总，含非写） | 58,889 | 55,894 |
| 其它（read/grep/glob/task/todowrite/skill/question/…） | — | 见 Q6 明细 |
| part `type="patch"`（展示 diff，非回滚） | 1,097 | 1,089 |

- part 时间范围（ms，主库）：1791090378462 ～ 1793557331215。
- **当前不可判定**：bash 中真正写文件的次数（data JSON 无统一“写”标记，无法可靠判定；55,894 为上限口径）。

## 3. 快照调用总数

| 指标 | 次数 | 查询 |
|---|---|---|
| `message=tracking hash=` 行（全部项目） | 169,751 | Q10 |
| **其中 cwd 命中 eureka_agent** | **169,378**（99.78%） | Q10 |
| `removing gitignored files from snapshot`（全部项目） | 175,914 | Q10 |
| eureka 细分的 gitignored 移除 | **当前不可判定**（该日志行不含 cwd/project 字段，无法切分；按 track 占比推断 ≈175,9xx） | Q10 |
| `patch()` 产出（part type=patch） | 1,089（eureka） | Q6 |

> 观测比例：169,378 track ÷ 97,141 step ≈ **1.74 次/步**（设计模型为 3 次/步，实际日志只捕获 `track` 的 INFO 行，`patch/cleanup` 无同口径计数）。

## 4. restore / revert 次数（核心）

| 指标 | 次数 | 证据 |
|---|---|---|
| `snapshot.restore()` 日志行（`message=restore commit=…`，`index.ts:385`） | **1**（2026-10-15T04:42:56Z = 本地 12:42:56，commit `9d0b5272…`） | Q11 |
| `snapshot.revert()` 单文件回滚行（`message=reverting file=…`，`index.ts:426`） | **5**（其中路径命中 eureka 的 **3**） | Q10 |
| 批量 revert 行（`reverting {hash, files}`，`index.ts:494`） | **0** | Q10（`reverting` 非 `file=` 的其他形式计数为 0） |
| `unreverting`（`revert.ts:91`） | 5（**eureka 0**） | Q10 |
| **会话级 revert 调用（历史代理指标）**：`storage/session_diff/*.json` | 总 48；**eureka 42** | Q8 |
| 当前仍处 revert 待决态（`session.revert IS NOT NULL AND != ''`） | 主库 **3**（均为 `directory='D:/eureka_agent'`, `agent='build'`；dev 库 0，local 库 0）；时间 2026-10-05 12:22 / 2026-10-25 00:19 / 2026-11-01 20:02；其中 2 条 `"snapshot":""` | Q4 |
| 事件表 `event` 中 revert 类事件 | **0**（`type LIKE '%revert%'` 无行；event 共 1,690,381 行） | Q7 |

**“能否断言 restore/revert 历史为极低/为零”的查询覆盖面（四路都查过）**：
1. `session.revert` 列（仅存“当前未清理”的 revert，cleanup/unrevert 会置 NULL → 不能当历史总数）——Q4；
2. part 表（无 revert 类型 part，revert 不是 tool，工具名清单无 `revert`）——Q5/Q6；
3. 日志（restore / reverting file= / reverting batched / unreverting 四类 pattern 全扫）——Q9/Q10/Q11；
4. 持久化产物 `storage/session_diff/*.json`（revert 唯一写入点）——Q8。

⇒ **可断言**：`snapshot.restore()` 仅 1 次、单文件 `snapshot.revert()` 仅 3 次（eureka）、批量 revert 0 次；**会话级 revert 调用 42 次（eureka）**（由 session_diff 产物代理，见“当前不可判定”#2）。

## 5. 失败 / 空 hash 比例

| 指标 | 值 | 查询 |
|---|---|---|
| `tracking hash=""`（空 hash） | **156,395** | Q10 |
| eureka track 总数 | 169,378 | Q10 |
| **空 hash 比例（eureka）** | **92.34%** | 计算 |
| 空 hash 比例（全部项目） | 156,395 / 169,751 = **92.13%** | Q9/Q10 |
| `failed to add snapshot files`（WARN，`index.ts:156`） | 156,423（全项目；**eureka 细分当前不可判定**，行内无 cwd；与空 hash 数同量级，推断 ≈156,395） | Q10 |

**分界点**：2026-10-17 之前空 hash 占少数（如 10-12：53/4,931 = 1.07%）；2026-10-18 起连续为 100%。与「新 slug `index.lock`（0B, 2026-10-17 14:46:06）导致 add/write-tree 100% 失败」的既有归因一致（见 `.trae/documents/20261102_模块0_快照锁的一阶原理与复杂度评估.md` §5.3，Q15）。

## 6. 按周（ISO week）/ 按日分布（eureka 口径）

| 周 | track | 空 hash | 空 hash 率 |
|---|---|---|---|
| 2026-W33 | 40 | 0 | 0% |
| 2026-W41 | 40 | 0 | 0% |
| 2026-W42 | 33,883 | 20,989 | 61.9% |
| 2026-W43 | 81,928 | 81,919 | 99.99% |
| 2026-W44 | 53,487 | 53,487 | 100% |
| **合计** | **169,378** | **156,395** | **92.34%** |

按日（eureka，track/empty）：10-11 40/0；10-12 4931/53；10-13 2501/23；10-14 34/0；10-15 1795/0；10-16 2650/0；10-17 11096/10037；10-18 10876/10876；10-19 10631/10622；10-20 13874/13874；10-21 13333/13333；10-22 11974/11974；10-23 11393/11393；10-24 14006/14006；10-25 6717/6717；10-26 8157/8157；10-27 8702/8702；10-28 7928/7928；10-29 5320/5320；10-30 12142/12142；10-31 4538/4538；11-01 6700/6700；08-15 39/0；08-16 1/0。（Q12）

> restore/revert 按周分布：样本量 1 + 3，无统计意义；**当前不可判定**（不给周分布，避免伪精度）。

## 7. 回滚类型分类

| 类别 | 计数 | 依据 / 性质 |
|---|---|---|
| 撤销某步（会话内 messageID/partID 级） | **42** | `session_diff/*.json` 产物（eureka）；`RevertInput` 必带 `messageID`（`revert.ts:13-17`）⇒ 全部为“回滚到某条消息/part”级（Q2/Q8）。**推断**：均为 messageID 级（无 partID-only 证据） |
| 撤销整会话 | **0（无记录）** | revert API 无“整会话”入口；日志 0；session_diff 无对应形态（Q2/Q10） |
| 用户手动 git（reflog/checkout/reset --hard/stash） | **0（无记录）** | 真实仓 `git -C D:\eureka_agent reflog` → **rc=128**，`fatal: your current branch 'main' does not have any commits yet` ⇒ 该通道结构性不存在（Q14）。文档/证据面 grep `回滚|revert|restore` 命中 6,570 次/2,040 文件，未发现针对主仓的手动回滚事件（**推断**，未逐条人工核） |
| agent 自助（agent 直接调用回滚） | **0（无记录）** | 工具名清单（Q5/Q6，123,648 个 eureka tool part）**无 revert/restore 工具** ⇒ agent 无直接自助回滚通道；日志亦无 eureka 的 unrevert/revert 自助调用（Q10） |
| 补充：单文件 `snapshot.revert`（revert(patches) 内部动作） | 3（eureka，日志行） | Q10 |

## 8. 成本–收益 ROI

### 8.1 成本：累计快照挂钟

参数（既有实测，Q15 / 文档 §5.1 表格）：单次快照 **2.4s（健康，D≈7,000 / F≈70,000）**、**3.87s（坏锁实测）**；设计模型 **每步 3 次**（track/patch/cleanup，§5.1 “每步 = K×单次操作，K=3”）。

| 口径 | 调用数 | ×2.4s | ×3.87s |
|---|---|---|---|
| 设计模型：97,141 步 × 3 | 291,423 | **699,415s = 194.3 h** | **1,127,807s = 313.3 h** |
| 观测：eureka track 行数 | 169,378 | **406,507s = 112.9 h** | **655,493s = 182.1 h** |

⇒ 累计快照挂钟区间：**悲观 313.3 h ／ 中性 194.3 h ／ 乐观 112.9 h**（另：观测-上界 182.1 h；全部按串行不回填，实际并发下墙钟会摊薄，故为“串行等价挂钟”口径）。

### 8.2 收益：成功回滚次数 × 单次挽回人工

| 回滚次数口径 | 值 | 说明 |
|---|---|---|
| 保守（仅日志直接证据：restore=1） | **1** | Q11 |
| 中性（session_diff 产物 = 会话级 revert 调用） | **42** | Q8（**推断**：1 文件 = 1 次调用；cleanup 不重写该文件，重 revert 会覆盖为 1 个文件 ⇒ 42 为“不同会话数”，可能低估同一会话多次 revert）⇒ **42 是下界口径** |
| 上界参考（若同会话多次覆盖） | 当前不可判定 | 无调用计数日志 |

单次挽回人工成本敏感性：5 / 15 / 30 分钟。

### 8.3 ROI 三元组（收益 h ÷ 成本 h）

| 档位 | 收益假设 | 成本假设 | ROI |
|---|---|---|---|
| **悲观** | 1 次 × 5 min = 0.083 h | 313.3 h | **0.00027 = 0.027%** |
| **中性** | 42 次 × 15 min = 10.5 h | 194.3 h | **0.054 = 5.4%** |
| **乐观** | 42 次 × 30 min = 21 h | 112.9 h | **0.186 = 18.6%** |

补充（若只认日志直接证据 3 次单文件回滚）：收益 0.25～1.5 h，ROI **0.08%～0.48%**。

> ROI 说明：收益侧“回滚节省人工”为外部假设（本工程无“回滚前/后人工耗时”实测），成本侧为串行等价挂钟；两者口径不对称，故只给区间，不下战略结论。附注：92.34% 的 track 发生在坏锁期（空 hash），其“成本已付、能力未生效”，若按“有效快照”折算，成本侧应排除空 hash 段（有效 track ≈ 12,983 次 → 8.7 h～14.0 h），届时 ROI 变为 0.6%～242%（区间过宽，仅供参考，**不作为结论**）。

---

## 9. 查询清单（可复算）

| # | 内容 | 语句 / 命令 |
|---|---|---|
| Q1 | 列全部 DB | `Get-ChildItem $env:USERPROFILE\.local\share\opencode\*.db \| Select Name,Length,LastWriteTime` |
| Q2 | 回滚调用方 | `grep -n "snapshot\.(restore\|revert)\|\.revert(\|revert:" opencode/packages/opencode/src/**`；读 `session/revert.ts` 全文（146 行） |
| Q3 | schema | `select name from sqlite_master where type='table'`；`PRAGMA table_info(session/part/message/event)` |
| Q4 | revert 列 | `select count(*) from session where revert is not null and revert!=''`；`select id,parent_id,directory,agent,time_created,revert from session where revert is not null and revert!=''` |
| Q5 | part 分类（全库） | `select data,time_created from part` 单遍 Python 流式（`'"type":"tool"'` + 正则 `"tool":"([^"]+)"`；`'"type":"patch"'`） |
| Q6 | part 分类（eureka） | `select session_id,data from part where session_id in (select id from session where directory like '%eureka_agent%')` |
| Q7 | event | `select type,count(*) from event where type like '%revert%' group by type`；`select max(rowid) from event` |
| Q8 | session_diff 产物 + 写入点 | `Get-ChildItem ~/.local/share/opencode/storage/session_diff`（48 文件，eureka 42）；全 `opencode/packages/**/*.ts(x)` 扫 `session_diff`（55 处，生产写仅 `session/revert.ts:76`） |
| Q9 | 日志 pass1 | 流式 count：`loop step` / `tracking hash=` / `tracking hash=""` / `removing gitignored files` / `failed to add snapshot files` / `revert` / `restore` / `unrevert`；首末 `timestamp=` |
| Q10 | 日志 pass2（eureka 切分） | 同上 + `'eureka_agent' in line` 切分；`message=reverting file=` / `message=restore` / `message=unreverting`；`message=(\S+)` 词频 |
| Q11 | loop / restore | `message=loop` 计数 + `step=(\d+)` 分布 + `message=restore commit=` 原始行 |
| Q12 | loop eureka 归集 | 先 `select id from session where directory like '%eureka_agent%'`（1,401 个），日志中 `session.id=(ses_\w+)` 命中该集合计数；session_diff mtime 清单 |
| Q13 | 周聚合 | 对 Q12 日表按 `datetime.date.isocalendar()` 聚合 |
| Q14 | 真实仓 / 影子仓 | `git -C D:\eureka_agent reflog` → rc=128；`os.walk(objects)` 计文件数/字节 |
| Q15 | 成本参数 | `Select-String .trae/documents/20261102_模块0_快照锁的一阶原理与复杂度评估.md`（§5.1：2.4s / 3.87s；K=3） |

## 10. 「当前不可判定」清单

1. 2026-10-03 之前 eureka 的步数与快照数（日志无对应 loop 行；如 08-15/16 仅 40 次 track）。
2. 会话级 revert 的**精确调用总次数**——无直接日志，只能用 `session_diff` 产物 42 作代理（**下界**；同一会话多次 revert 会覆盖同名文件）。
3. 回滚**成功与否**——`revert` 无成功日志；42 个 session_diff 内容均为 `[]`（2 B），无法区分“空改动回滚”与“回滚未生效”。
4. bash 写文件的真实次数（55,894 仅为 bash 总调用上限）。
5. `removing gitignored files` / `failed to add snapshot files` 的 eureka 细分（行内无 project 字段；按 track 占比推断 ≈99.8%）。
6. 42 次回滚的触发源（用户 / UI / 其它客户端）——无 actor 字段；仅知 `agent='build'`。
7. 每次回滚实际节省的人工时间（无实测，ROI 收益侧为假设）。
8. `snapshot.cleanup()` 的精确调用次数（日志 `message=cleanup` 1,323 行含其它语义，未做细分）。

## 11. 明示声明

- 本文件只提供数据与可复算语句，**不下战略结论、不宣称闭合**。
- 所有“推断”已标注；未标注者为直接查询/扫描结果。
- 未对任何仓库执行写操作（git add/commit/restore 一律未执行；仅 `git reflog` 只读查询，rc=128）。
