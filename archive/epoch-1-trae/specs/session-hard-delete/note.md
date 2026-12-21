# session-hard-delete · 交接（note.md）

> **状态**：最终收口完成（D1–D12 + ND1–ND5）｜真实核 HTTP 冒烟 31/31 PASS｜2026-12-14。**不宣称产品全绿**；通道 B（真实点击端到端）与远端备份真实连通归人类活测座签。
> **四锚已读**：spec.md / topology.md / tasks.md / checklist.md（`.trae/specs/session-hard-delete/`，2026-12-14 全原文逐份读取）。
> **元纪律**：本节点已显式加载 `G0-zero-mask-meta-discipline-ritual`（lelouch）；本层为中层 group lead，三叶并行（写面隔离），本层不自闭合。

---

## 一、做到哪了

| 阶段 | 内容 | 三值 |
|---|---|---|
| H0 | 2 变更档 + 四锚落盘 | 已闭合 |
| H1-K | 核 purge（event/gateway/port/session/cold/terminal_txn） | 已闭合（新用例 17 passed；静态守卫红先证） |
| H1-W | 桥 kernel-first + Cherry 物理删/墓碑/广播/子链 + 消息按钮 | 已闭合（桥 4 + 主进程 76 + 渲染 21 passed） |
| H1-B | 备份清理服务 + Files best-effort | 已闭合（含在主进程 76 内） |
| H2 | 整合 + 聚焦测试 + 交叉校验 + 残差 | 已闭合 |
| 复核修复 | D1–D12（冷面/附件/远端备份/跨 shard/partial/zip/只读/缺列/幂等/secure_delete） | 已闭合（新用例：K 25、主进程 96、渲染 29、桥 4） |
| 最终收口 | ND1/ND5（桥 partial/404 语义）、ND3（cold stop/reopen 锁）、ND4（跨 shard 附件并集） | 已闭合（K 39/27、桥 35、主进程 98、渲染 29） |
| 真实冒烟 | 临时目录/DB/端口起真核 HTTP DELETE 端到端 | **31/31 PASS** |
| G2 | 主线程 current-note 七字段 | **待主线程** |

三叶 task_id：K=`ses_d8be981b5ffeenImG8asQOmFsG`；W=`ses_d8be9483cffe1EoDCoX8kgyxnk`；B=`ses_d8be9110bffeJ4aQVGFWlGnCIG`。

## 二、为什么（关键决策）

- **级联优先**：人类裁决 #2（级联删全部子会话）优先于「有子即 409」；仅当子会话 busy / terminal_txn in-flight / 预检失败 / 跨 shard 分段无法安全推进才 409。spec §三-D 已回灌此口径。
- **受控双删除落点**：`DELETE FROM event` 仅 `rewind.py` + `purge.py`；`EventStore.purge_session` 不写 SQL；`DELETE FROM cold_event` 仅 `cold/purge.py`。
- **冷面墓碑优先**：`ingest` 先查 `cold_purged`，再走去重，否则迟到 ingest 会先命中 duplicate 从而漏防复活。
- **W4 静态 import**：并行期 B 未落盘时 W 用动态 load；H2 已改为静态 import（B 已就绪，消除打包期解析风险）。
- **Files 附件**：核侧收集 `attachments[].file_id` 后交注入式 client / 桥 best-effort；失败不阻断真相 purge。

## 三、未闭合项 / 残差

- **R1** U1 治理日志保留不删（人类裁决）。
- **R2** 冷归档 `archive/*.db.gz` 本波不重写（历史归档可能仍含已删会话）。
- **R3** SSD/OS/文件系统残留（`secure_delete=ON` + `wal_checkpoint(TRUNCATE)` 已尽力；介质层如实告知）。
- **R4** 备份整份删除波及其他会话（人类裁决接受）。
- **R5** 跨 shard 级联无法单事务 → 分段 + 残差。
- **R6** 归档会话核 id 缺失 → 跳核删本地 + 残差。
- **R7** 远端/自选备份配置已接线（D3：renderer settings→DELETE body→handler deps）；**远端真实连通未活测**（WebDAV/S3 仍为注入假实现单测）。
- **R8** 既有测试 `event/test_rewind.py::test_rewind_is_single_transaction` 陈旧断言（`rm_terminal==1` vs 复合键按 run 实为 2），**与 purge 无关**；本波不擅自改测试，作为独立修复项登记。
- **R9** **fork 非子会话**：fork 子会话账本 `session.created.parentID=None`（fork 锚在 `metadata.fork_parent_session_id`），不属 parentID 子链 → 本波级联**不删** fork 子会话；如需删须显式单独删除。
- **R10** **跨 shard 未知子**：router 仅按 `_meta.parent_id` 已知子孙分组；已逐出/更深跨 shard 子孙可能不可见 → 归 R5 分段+残差，不静默。
- **R11** **新建未跑会话持有 create 期 active 租约** → `purge_session` 判 busy 409（真实冒烟观测：仅 `session.created` 的会话 DELETE=409 `EUREKA_PURGE_BUSY`）；既有 lease 语义、非本波引入；冒烟改用「驱动到 terminal（lease 释放）」验证；fresh-idle 是否应可删待人类/后续裁决。

## 四、接续入口

- 主线程 G2：更新 `current-note.md` 七字段（做到哪了 / 为什么 / 未闭合项 / 接续入口 / 四锚读取 / 交接状态 / 残差）。
- 若继续收口：可先修 R8 陈旧断言（独立小改，需先文档）；R7 需先确定主进程备份配置来源（渲染层持有 → IPC/设置存储）。
- 人类活测座签：真实核 + Cherry 点击删除端到端（通道 B）。

## 五、测试证据（中层独立复跑，最终收口轮）

- K（ND3/ND4）：`pytest ... -k "purge or cold or rotate"` → **39 passed**；K 聚焦 **27 passed**。
- 桥（ND1/ND5）：`pytest test_u0_session_delete_bridge_w1.py ...` → **35 passed, 4 skipped, 67 subtests**。
- 主进程：`vitest --project main <4 files>` → **98 passed**。
- 渲染：`vitest --project renderer <4 files>` → **29 passed**。
- **真实核 HTTP 冒烟**：临时目录/DB/端口 + `e2e_harness`（shards=1,turn_steps=3）+ 手工 cold；DELETE A→200 purged=[C,A]、GET A 404/B 200、truth A/C 0/B 不变、rm_* A/C 0、cold A/C 0、terminal_txn 0、重启 A 404/B 200 → **31/31 PASS**。
- 全仓 typecheck/lint 未跑（时间墙，如实登记）。

## 六、闸门包（呈主线程 / 人类）

1. **G2 closeout**：需主线程写 `current-note.md`。
2. **R7 远端真实连通**：WebDAV/S3 真实服务连通活测归人类活测座签/后续接线。
3. **R8 陈旧断言**：是否作为独立修复项改判（不属本波 K 契约）。
4. **R9 fork 非子会话 / R10 跨 shard 未知子**：是否接受本波边界，或后续用账本全量扫描补全。
5. **R11 fresh-idle 可删性**：新建未跑会话因 create 期租约被判 busy；是否调整（create 后释放租约 / purge 识别 idle-only）待人类裁决。
