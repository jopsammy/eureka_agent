# B1.1 R1 独立复核（snapshot 诊断字段修复）

> 角色：lelouch/Zero 下 **B1.1 独立复核叶**（已逐字召回 `G0-zero-mask-meta-discipline-ritual`）。
> 范围：**只核 R1**；只读，未改产品/数据/测试/H14/state44/oracle/snapshot。写入仅限
> `test_reports/f37/hsg/verification/b1_1_independent/**` + F40 证据。自起 8779 并已关闭；8781 仅只读 GET，未启停。

## 0. 结论

**`R1_VERDICT = PASS`**

| 项 | 独立复核结果 |
|---|---|
| snapshot SHA | `sha256:83ce1a63e031f6466f073909987b26205748724fcb52734b58904a3db6a2fa14` |
| pre-R1 快照 SHA | `sha256:1c4b1a65…68322a8`（rollback preimage，重算一致） |
| root | `sha256:6db48b4e…524fc793`（**不变**；独立重算 = snapshot = state44 = oracle expected） |
| `oracle.status` | **match**（diff `[]`） |
| `audit_crosscheck.status` | **match**（diff `[]`，rows 44） |
| `oracle_drift.status` | **match**（diff `[]`） |
| 结构 diff | 恰好 7 条，全部为诊断/generated_at；members/counts/state/relations/views/provenance/document_root/clusters **全同** |
| 关键 SHA | state44 `1a9e8f67…`、oracle `f15b802a…`、f37 `37c4df2a…`、spec `2be96757…`、tasks `6c92256a…`（均未变） |
| F40 新证据 | 主跑 `20261119T114520Z_8064` 5/5 PASS；R1 终跑 `20261119T114720Z_19052` 3/3 PASS |
| probe_ui_snapshot | **PASS**（snapshot.root=`6db48b4e…`、members 44、counts 30/13/1、relations 3） |
| probe_v3 | **PASS 467 checks / 0 failed / 33 red-first** |
| 红先证 | `oracle.status` 与 `audit_crosscheck.status` 各一条，喂错期望进真实断言路径均 **RED** |
| 器械自检 | 8779 自起、page 200、served snapshot 锚点命中、bridge 8781 `/healthz` 只读 GET 200（PID 26080），自身 PID 已关闭 |
| 是否碰产品 | **否** |

## 1. 判据 1：snapshot 实际字段

直接读取 `ui/data/real_snapshot.json`（未使用 B1.1 自述值）：

- `root` = `6db48b4e…`（与 pre-R1 相同）
- `oracle.status` = `match`，`oracle.diff` = `[]`
- `audit_crosscheck.status` = `match`，`audit_crosscheck.diff` = `[]`
- `audit_crosscheck.rows` = 44
- `oracle_drift.status` = `match`，`oracle_drift.diff` = `[]`
- `generated_at` = `2026-11-19T11:36:31Z`（pre-R1 `11:04:03Z`）

## 2. 判据 2：pre-R1 → 当前的结构化 diff

preimage：`test_reports/f37/hsg/migration_v2/b1_1/rollback/20261119_pre_r1/real_snapshot.json`
（SHA 重算 = `1c4b1a65…`，bytes 692624）。

递归 diff 得到**恰好**以下 7 条：

```
/audit_crosscheck/diff
/audit_crosscheck/status
/generated_at
/oracle/diff
/oracle/status
/oracle_drift/diff
/oracle_drift/status
```

与 `B1_1_R1_REPAIR.json.changed_paths` 完全一致；不在允许集合内的路径 **0 条**。逐项相等确认：

- `members` 完全相同（44）
- `counts` 完全相同（30/13/1）
- `state` 完全相同（`open(1)`）
- `relations` 完全相同（3 条 depends_on）
- `views` 完全相同（结构/内容/root 均同，46/47、47/46、101/228、46/87、50/95）
- `provenance`、`document_root`、`clusters` 完全相同
- 文件字节变化仅来自两个 diff 数组清空（692624 → 691066）

## 3. 判据 3：关键 SHA 与三方 root

| 对象 | SHA / root | 结论 |
|---|---|---|
| state44 | `sha256:1a9e8f67…b92e0f` | 未变 |
| oracle | `sha256:f15b802a…9c13b9` | 未变 |
| f37 H14 | `sha256:37c4df2a…8b499b55` | 未变 |
| spec.md | `sha256:2be96757…051b933` | 未变 |
| tasks.md | `sha256:6c92256a…86518fa8` | 未变 |

独立重算根（自写 header 解析 + body/content hash + RFC 6962，不 import producer）= `6db48b4e…`；
`snapshot.root == 独立重算 == state44.root == oracle.expected.root`。state44 rows 44、counts 30/13/1。
**未发现任何未声明变化。**

## 4. 判据 4：F40 新证据（不复用 B1.1 旧结论）

| 运行 | run id | 用例 | 结果 |
|---|---|---|---|
| R1 主跑 | `20261119T114520Z_8064` | R1 green + 2 red + probe_ui + probe_v3 | **5/5 PASS** |
| R1 终跑（干净 detail） | `20261119T114720Z_19052` | R1 green + 2 red | **3/3 PASS** |

- `probe_ui_snapshot`：PASS；`snapshot.root=6db48b4e…`、members 44、counts 30/13/1、relations 3。
- `probe_v3`：**467 checks / 0 failed / 33 red-first**（本次无 flake）。
- 所有运行经 `test_reports/_harness/test_entry_adapter.py`；case 120s / whole 300s（主跑，`--approved-overrun`）与 60s/120s（R1 终跑）。
- 证据：`evidence/f40_r1_recheck/`、`evidence/f40_r1_static_final/`、`evidence/r1_probe_v3/`。

## 5. 判据 5：红先证

| 红例 | 做法 | 结果 |
|---|---|---|
| oracle.status | `require_status(cur, "oracle", "drift")`（真实断言路径） | `CheckFailure("oracle.status expected 'drift' got 'match'")` → **RED** |
| audit.status | `require_status(cur, "audit_crosscheck", "drift")` | `CheckFailure("audit_crosscheck.status expected 'drift' got 'match'")` → **RED** |

证据：`evidence/r1_red_oracle.json`、`evidence/r1_red_audit.json`。未改产品。

## 6. 判据 6：器械自检

- 8779：由本叶自起（PID 24220 / 17620），`GET /` = **200**（31211 bytes），`GET …/ui/data/real_snapshot.json` = **200**（691066 bytes，root `6db48b4e…`，members 44）。
- bridge 8781：只读 `GET /healthz` = **200**，`pid=26080`；未启停，复核结束时仍 LISTEN。
- finally：按 PID 文件中的**字面值**调用 `taskkill /PID <n> /T /F`，8779/8783 已释放；无遗留测试进程。

## 7. 是否碰产品

复核前后 SHA 一致（`evidence/r1_no_product_touch.json`）：

| 文件 | SHA |
|---|---|
| snapshot | `sha256:83ce1a63…a2fa14` |
| state44 | `sha256:1a9e8f67…b92e0f` |
| oracle | `sha256:f15b802a…9c13b9` |
| f37 H14 | `sha256:37c4df2a…8b499b55` |
| spec | `sha256:2be96757…051b933` |
| tasks | `sha256:6c92256a…86518fa8` |

## 8. 残余

- **无 R1 阻断残余**。`generated_at` 刷新与文件字节减少（两个 diff 数组清空）均在声明的诊断变化集内。
- 前一轮 R1 报告中观测到的 8781 中断已恢复：本次 `/healthz` 200、PID 26080，且复核后仍 LISTEN。
- H-14f 人类签收仍未发生；本复核不宣称 H-14 闭合。

## 9. 三段交接

**(1) 工程过程**：读 R1 append + REPAIR/FINAL_CHECK + pre-R1 preimage → 自写解析/哈希/Merkle → 结构化 diff + 38 项断言 → 红先证 → F40 主跑/终跑 → 器械自检 → 无产品触碰核对。

**(2) 交接状态**：**已闭合**（R1 复核范围内）；`R1_VERDICT=PASS`。

**(3) 最终结果**：snapshot `83ce1a63…`、root 不变、oracle/audit `match`、结构仅 7 条诊断路径变化、关键 SHA 未变、F40 新跑 probe_ui PASS + probe_v3 467/0、红先证与器械自检成立、产品未触碰。

## 10. 证据索引

```
test_reports/f37/hsg/verification/b1_1_independent/
  R1_RECHECK.md
  R1_RECHECK.json
  tools/b1_1_r1_recheck.py
  evidence/
    r1_recheck_green.json      # 38 checks / 0 failed / changed_paths / instrument
    r1_red_oracle.json         # RED via require_status
    r1_red_audit.json          # RED via require_status
    r1_probe_v3/probe_v3_result.json     # 467 / 0
    r1_probe_v3/probe_v3_redfirst.json   # 33 / 33
    f40_r1_recheck/            # run 20261119T114520Z_8064（5/5）
    f40_r1_static_final/       # run 20261119T114720Z_19052（3/3）
    r1_no_product_touch.json
```
