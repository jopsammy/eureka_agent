# B1.1 独立复核报告（f37 evidence refresh）

> 角色：lelouch/Zero 下 **B1.1 独立复核叶**（已逐字召回 `G0-zero-mask-meta-discipline-ritual`）。
> 边界：**只读**复核；未改 H14/state44/oracle/snapshot/UI/f37 四锚/public/current-note/B2/B3/W2 产物。写入仅限
> `test_reports/f37/hsg/verification/b1_1_independent/**` 与 F40 证据；测试服务仅自起 8779/8783，未触碰 8781/R17/Cherry/核/桥/dev。

## 0. 结论（先给答案）

| 项 | 独立复核结果 |
|---|---|
| root | `sha256:6db48b4e3e1c42fceda1559592b8fd216f897d14707de27e054b4ba2524fc793` |
| f37 H14 SHA | `sha256:37c4df2a8716c5c2fdf5cb7e5d579f64f24958915f4db1b5da1844578b499b55` |
| changed fields | 恰为 `claims[0].evidence[0].hash` / `claims[0].evidence[1].hash` / `claims[0].valid_until.dependency` |
| body_hash 44/44 | **未变**（44/44 与 pre-refresh manifest 一致；declared==recomputed 44/44） |
| header v2 44/44 | **PASS**（schema=`anchor-header/v2`、carrier=header、position_ok 44/44） |
| state44 | rows=44，status=30/13/1，file SHA `1a9e8f67…`，root 与重算一致 |
| oracle | file SHA `f15b802a…`，expected.root 与 snapshot/state44 三方一致 |
| 独立重建 | 45 项断言全 PASS；根与 snapshot/state44/oracle 一致；members 44、counts 30/13/1、relations 3、views 结构不变 |
| F40 probe_ui_snapshot | **PASS**（run `20261119T112541Z_22932`） |
| F40 probe_v3 | **PASS 467 checks / 0 failed / 33 red-first**（run `20261119T112635Z_14532`；首跑 flake，见 R2） |
| UI 三态 MDLT | 默认 8779 静态 44 / `?source=prokaryon` 确认空 0 / 503 fallback（mock）/ 真实代理 502 fallback，**全 PASS** |
| 红先证 | root + f37 hash 两条均 **RED**（喂错值进真实断言路径）；UI 4/4 RED |
| 是否碰产品 | **否**（snapshot/state44/oracle/f37/spec/tasks SHA 全部保持复核前值） |
| 总判定 | **PASS_WITH_CAUTION**（数据与探针判据全过；R1–R4 为残余/披露，见 §7） |

> 说明：本报告不是 H-14f 签收；不宣称 H-14 闭合。

## 1. 独立方法（不 import 生产代码）

`tools/b1_1_independent_verify.py` 自行实现，未 import `real_snapshot.py` / `core.merkle` / extractors：

- **header 解析**：` ```anchor-header ` 首个 fence、fence 内 JSON；position 规则复算（可选 front matter / 至多一个 H1 / 空行）。
- **body_hash**：LF 归一化后删除所有声明块（含 fence 行）再 sha256；与 claim 的 `body_hash` 对照。
- **content_hash**：文档原始字节 sha256。
- **Merkle**：RFC 6962；leaf=`sha256(0x00 || canonical_json{content_hash,generation,scope,status})`，node=`sha256(0x01 || l || r)`，按 `(anchor_id,generation)` 排序。
- **state44 行**：逐行比对 `document_bytes_sha256` / `content_hash` / `recomputed_body_hash` / `declared_body_hash`。

运行入口（F40 唯一入口）：
```
test_reports/_harness/test_entry_adapter.py
  --script test_reports/f37/hsg/verification/b1_1_independent/tools/b1_1_independent_verify.py
  --script-arg --mode green|red ...
  --case-timeout-s 60 --whole-timeout-s 120
```

## 2. 判据 1：spec/tasks + f37 定向改动

- `spec.md` = `sha256:2be967571715fe919b407ef8634ad23fc906f9fdec40eceb8dba832a8051b933`（与 B1.1 一致）
- `tasks.md` = `sha256:6c92256a49a95669b69ba3753d7b8d39f8a354e4d98448506a3a0acf86518fa8`（一致）
- f37 evidence 5 条 ref/hash **全部重算通过**（spec、tasks、inventory、classification、MIGRATION_RECORD）。
- 与 rollback preimage 的 claim 做结构化 diff，差异路径**恰为**：
  ```
  claims[0].evidence[0].hash
  claims[0].evidence[1].hash
  claims[0].valid_until.dependency
  ```
- f37 全文件 SHA：`b98573a7…48cbec` → `37c4df2a…499b55`；**其余 43 篇 full SHA 与 pre-refresh 完全一致**（changed=`["f37-homura-s-gun"]`）。
- body_hash：`7737e673…6fc3` 前后一致。

## 3. 判据 2：44 篇守卫

| 检查 | 结果 |
|---|---|
| 44 篇 body_hash vs manifest recomputed | 0 drift |
| 44 篇 declared `body_hash` vs 独立重算 | 0 drift |
| header v2 / carrier / position | 44/44 PASS |
| 只有 f37 full SHA 变化 | PASS |

## 4. 判据 3：snapshot 独立重建

独立重算根 = `6db48b4e…4fc793`；与 `ui/data/real_snapshot.json` 一致：

- schema `hsg-real-snapshot/v2`、members **44**、counts.status **30/13/1**、state `open(1)`、relations 声明边 **3**。
- 五个 view 的 node/edge 计数全同（46/47、47/46、101/228、46/87、50/95）。
- 与 preimage snapshot 对比：**结构不变**；仅 evidence view 中 3 个节点属性随本次刷新变化（2 个 evidence hash + valid_until.dependency），已被独立断言显式掩码校验（C27b）。
- 文件 SHA = `1c4b1a65…68322a8`（与 B1.1 FINAL_CHECK 一致）。

## 5. 判据 4：state44 / oracle

- `state44.json`：schema `state44/v2`、`files=44`、`rows=44`、counts `{closed:30, declared:13, unverified:1}`；`root == recomputed_root == 6db48b4e…`。
- 每行 `document_bytes_sha256` / `content_hash` / `recomputed_body_hash` / `declared_body_hash` 与独立重算 **44/44 一致**。
- `oracle_frozen.json`：`expected.root=6db48b4e…`、`documents=44`、status `30/13/1`、state 一致；文件 SHA `f15b802a…`。
- **三方一致**：snapshot / state44 / oracle expected 根完全相同。

## 6. 判据 5：F40 新证据 + UI MDLT

| 运行 | run id | 结果 |
|---|---|---|
| probe_ui_snapshot + probe_v3（首跑） | `20261119T112541Z_22932` | ui PASS；probe_v3 **FAIL（flake）** |
| probe_v3 重跑 | `20261119T112635Z_14532` | **PASS / 467 checks / 0 failed / 33 red-first** |
| 独立静态复核（green + 2 red） | `20261119T113222Z_26228` | 3/3 PASS |
| UI MDLT（green + red） | `20261119T112923Z_8844` | 2/2 PASS |

UI MDLT（自起 8779 静态 + 8783 代理指向死端口 18799；Playwright headless）：

| 场景 | 观测 | 判定 |
|---|---|---|
| 默认 8779 | claims **44**，sourceMode=`static`，badge hidden；HTTP snapshot root=`6db48b4e…` | PASS |
| `?source=prokaryon` + 200 确认空 | claims **0**，sourceMode=`prokaryon`，badge/空态含「确认空（0）」 | PASS |
| `?source=prokaryon` + 503 mock | claims **44**，sourceMode=`static-fallback`，badge 含 `static fallback`/`非 live`/`503` | PASS |
| 8783 `?source=prokaryon` 真实代理失败 | claims **44**，`static-fallback`，badge 含 `static fallback`/`非 live`/`502` | PASS |

- 全程未 POST `/api/refresh`；`ui/data/real_snapshot.json` SHA 前后完全相同（`1c4b1a65…`）。
- 服务 PID 由脚本自身精确终止，8779/8783 端口均已释放；`8781` 未被连接。

## 7. 判据 6：红先证（非 JSON 纸面）

| 红例 | 做法 | 结果 |
|---|---|---|
| root | 把错误 root 喂进同一 `run_green(expected_root=wrong)` 真实断言路径 | `CheckFailure: C20.recomputed_root` → RED |
| f37 hash | 把错误 f37 hash 喂进 `run_green(expected_f37=wrong)` | `CheckFailure: C10.f37_full_sha` → RED |
| UI | `--mode red` 反转 4 个场景期望 | 4/4 均抛 `AssertionError` → RED |

证据：`evidence/verify_red_root.json`、`evidence/verify_red_f37.json`、`evidence/ui_mdlt_red.json`。

## 8. 残余 / 披露

### R1（CAUTION）持久化 snapshot 内嵌 oracle/audit 诊断仍是「drift」

- 磁盘 `real_snapshot.json` 的 `oracle.status` 与 `audit_crosscheck.status` 均为 **drift**，记录的是构建时旧值（root `3af74ba9…`、f37 `b98573a7…`）。
- 时间序：snapshot `generated_at=11:04:03Z` → state44 采用 `11:05:31Z` → oracle 重钉 `11:05:57Z`。即**快照先重建、后重钉，未再回写**。
- B1.1 的 `--selfcheck`（`written=null`）确实报 `match`；但**持久化快照内部的诊断子块未被刷新**。B1.1 §5「随后按顺序消除」若被理解为「持久化快照已无 drift」，则与磁盘不符；B1.1 §11 未把此列为残余。
- 影响面：根的权威链不受影响（root/members/counts/state44/oracle 全部一致）；UI 源码不消费 `snapshot.oracle`/`audit_crosscheck`，probe_v3 467/0。
- 建议（不阻塞）：重钉后重跑一次 producer 使诊断子块归零（root 不变，文件 SHA 会变），或在 B1.1 残余中显式声明 `snapshot.oracle/audit_crosscheck` 为**构建时点诊断**。

### R2（CAUTION）probe_v3 首跑 flake

- 首跑在 `Page.wait_for_function` 10s 超时（4 checks / 1 failed），无 console/pageerror；随后同一命令重跑 43.7s PASS（467/0/33）。
- 人工复载：`data-load-state=ready` 在 ~0.5s 达成。判为冷启动/负载时序 flake（D-T4），**不判产品红**；两跑证据均保留。
- 影响：不能以首跑 FAIL 作为产品结论；也不能把重跑绿当作「无 flake」。建议后续观察 10s page wall 是否偏紧。

### R3（INCIDENT 披露）一次清理命令误用 PowerShell 自动变量 `$pid`

- 在停止自起 8779 时，`$pid=Get-Content …` 赋值失败（`$pid` 只读，值为当前 shell 1776），随后 `taskkill /PID $pid /T /F` 终止了 **工具 shell 树 1776/22872**，而非目标 8779（27632）。
- 8779（27632）未受影响，随后按**字面 PID** 精确终止；所有探针/证据无失败可归因于该操作。
- 同一时间窗内观测到 **8781** 由 LISTEN 变为 free；**未向 8781 发出任何 HTTP 请求或 kill**，归因不明，按纪律披露。
- 未再使用变量传 PID；后续仅用字面 PID 或脚本自身 `proc.terminate()`。

### R4（CAUTION）表述精度

- B1.1 §5「五个 view 的 nodes/edges 全同」按**计数/边集**成立；但 evidence view 中 3 个节点属性随刷新改变（2 个 evidence hash + valid_until.dependency），非「全同」。独立复核以掩码方式确认**仅此 3 项**变化，不构成数据缺陷。

## 9. 是否碰产品（核对）

复核前后 SHA 完全一致：

| 文件 | SHA |
|---|---|
| `ui/data/real_snapshot.json` | `sha256:1c4b1a65…68322a8` |
| `state44.json` | `sha256:1a9e8f67…d619b92e0f` |
| `oracle_frozen.json` | `sha256:f15b802a…bac9c13b9` |
| `f37-homura-s-gun.md` | `sha256:37c4df2a…8b499b55` |
| `spec.md` | `sha256:2be96757…051b933` |
| `tasks.md` | `sha256:6c92256a…86518fa8` |

证据：`evidence/no_product_touch.json`。

## 10. 三段交接

**(1) 工程过程**：读 B1.1 四份产物与 rollback → 独立实现解析/哈希/Merkle → 45 项断言 → F40 probe_ui_snapshot/probe_v3 → UI 三态 MDLT → 红先证 → 无产品触碰核对 → 本报告。

**(2) 交接状态**：**已闭合**（独立复核范围内）；残余 R1–R4 已显式列出，未静默吞掉。**不**声称 H-14f 闭合。

**(3) 最终结果**：root/f37 SHA/改动面/44 篇守卫/state44/oracle/snapshot/探针/UI 三态全部与 B1.1 自述一致（除 R1–R4 的精度/时序披露）。总判定 **PASS_WITH_CAUTION**。

## 11. 证据索引

```
test_reports/f37/hsg/verification/b1_1_independent/
  REPORT.md
  INDEPENDENT_RESULT.json
  tools/b1_1_independent_verify.py
  tools/b1_1_ui_mdlt.py
  evidence/
    verify_green.json            # 45 checks / 0 failed / observations
    verify_red_root.json         # RED via run_green(expected_root=wrong)
    verify_red_f37.json          # RED via run_green(expected_f37=wrong)
    ui_mdlt_green.json           # 4 scenarios PASS
    ui_mdlt_red.json             # 4/4 RED
    no_product_touch.json        # 前后 SHA
    probe_v3/probe_v3_result.json        # 467 / 0
    probe_v3/probe_v3_redfirst.json      # 33 / 33
    probe_v3/screens/                    # 10 张
    f40_probes/                  # run 20261119T112541Z_22932（含首跑 flake 原文）
    f40_probes_retry/            # run 20261119T112635Z_14532
    f40_static_final/            # run 20261119T113222Z_26228
    f40_ui/                      # run 20261119T112923Z_8844
```
