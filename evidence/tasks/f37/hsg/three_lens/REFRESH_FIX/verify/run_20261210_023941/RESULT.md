# 独立复核报告 — REFRESH_FIX（锚点星轨更新被拒绝 → 解耦冻结计数）

- 复核角色：独立验证叶（与修复叶身份隔离；只读 + 本 verify 目录）
- 运行目录：`test_reports/f37/hsg/three_lens/REFRESH_FIX/verify/run_20261210_023941/`
- 时点：2026-12-10 02:39 ~（本地） / 生成时间戳见各 json
- 结论：**修复可判成立（PASS）**，但有两处“程序性”差异需记录（不作为产品红绿）：
  1. 任务书指定 `--whole-timeout-s 300` 且禁用 `--approved-overrun`，适配器会在 preflight 以 `approval_required` 拦截（4×BLOCKED，不 spawn）；故另跑 `--whole-timeout-s 120`（≤120，无需审批，属收紧非放宽）取得真实套件结果，全部 PASS。
  2. 任务书 item 2 设想的“旧快照 member.content_hash”字段在 `hsg-real-snapshot/v3` members 中**不存在**；改用 mtime + status/generation 相等 + header 自证 `body_hash` 证明 F701 未误伤。

## 一、逐项判定

| # | 复核项 | 判定 | 关键证据 |
|---|---|---|---|
| 1 | 独立复算（不 import producer） | **PASS** | `recompute_result.json`：documents 135；by_status closed32/declared16/archived86/unverified1；rings 32/16/1；archive 118；unclosed 17；band 86；members 逐条 status/lens/document_ref 全一致 |
| 2 | 未误伤语料（F701 / public / .anchors） | **PASS**（带观察项） | `f701_check.json`：5 篇 mtime ≤ 2026-11-24（早于本轮 12-10）、body_hash 全部可验、spec/topology/checklist 仍 declared/gen17 与旧快照一致、note/tasks closed/gen18（2026-11-24 触发）；F701 未被本轮触碰。观察：`public/schema/terminal/*`（02:21-02:23）与 `.eureka/.anchors/specs/eureka-promo-9films/*`（01:45-01:49）为**并行无关支线**，不在 REFRESH_FIX 写面（其相关文件清单不含 public/、.anchors/） |
| 3 | 闸门未被过度削弱（反事实仍能红） | **PASS** | `gate_counterfactual.json`：5 例全 RED 正确 + GREEN 通过 + `EXPECTED_FULL`/`EXPECTED_CORPUS_DOCUMENTS` 常量已不存在 |
| 4 | 重跑正式套件（F40 唯一入口） | **PASS**（真实结果）/ 指定参数 **BLOCKED** | 指定 120/300 无 overrun → 4×BLOCKED(approval_required)；允许态 120/120 → 4×PASS：producer 12/12、run_node_tests 3/3、test_serve_summary 17(red 3)、probe_three_lens 39/0 |
| 5 | 真实端点独立驱动 | **PASS**（live probe，非正式 MDLT） | `live_http.json`：POST 202→state ok；gen 18:33:51Z→18:46:01Z；root/counts/lens 不变；summary↔快照一致。`live_ui.json`：点击 `#refreshBtn` state=ok、label `已更新 · …`、`#refreshHint` hidden；截图 `ui_refresh_ok.png` |
| 6 | 文档与变更档核对 | **PASS** | 变更档存在且 CreationTime 02:21:11 早于首个代码写 02:22:27；含关联文件/回滚；CONTRACT §十 13 行纯 append（0 删除），§一/§二未改；README 冻结计数段改为推导口径；MANIFEST 15/15 备份命中且 sha256 可用、重生成三件全含 |
| 7 | 禁止面抽查 | **PASS** | 6 个 UI 源码/测试新增行 `active/current/fixed/asserted_status` 命中数 0；快照 schema `hsg-real-snapshot/v3`，顶层无 `state/state_counts/clusters/views/settled` |

## 二、独立复算数字（旧 → 新）

| 项 | 旧（2026-11-20T10:40:07Z） | 新（独立复算，= 快照） |
|---|---|---|
| documents / claims | 135 / 135 | 135 / 135 |
| by_status | closed 30 / declared 18 / archived 86 / unverified 1 | closed 32 / declared 16 / archived 86 / unverified 1 |
| rings | 30 / 18 / 1 | 32 / 16 / 1 |
| archive lens | 116 | 118 |
| unclosed lens | 19 | 17 |
| archive band | 86 | 86 |
| by_corpus | f701 5 / legacy 86 / h14 44 | 同 |
| root | sha256:d7c02b25… | sha256:75411d93f9cd48307d0b36c06c3221496a78537546b5ac402c36ae780d8354e1 |

差异来源：F701 `note.md`/`tasks.md` 于 2026-11-24 由 declared→closed（gen17→gen18），属修复前既有事实，非本轮误伤。

## 三、反事实 RED / GREEN

| 例 | 期望 | 实际 | 结果 |
|---|---|---|---|
| member lens≠status | COUNT_MISMATCH | COUNT_MISMATCH | RED ✓ |
| counts.documents≠members | COUNT_MISMATCH | COUNT_MISMATCH | RED ✓ |
| root_leaf_count 错一 | ROOT_LEAF_COUNT | ROOT_LEAF_COUNT | RED ✓ |
| by_status 和不等于 documents（附加） | COUNT_MISMATCH | COUNT_MISMATCH | RED ✓ |
| duplicate identity（附加） | DUPLICATE_IDENTITY | DUPLICATE_IDENTITY | RED ✓ |
| 真实快照 build/validate（GREEN） | 无异常 | 无异常 | GREEN ✓ |

## 四、套件四值

| 套件 | 指定参数(120/300,无overrun) | 允许态重跑(120/120) | 自报 checks |
|---|---|---|---|
| PRODUCER/test_producer_v3.py | BLOCKED(approval_required) | PASS | 12/12 |
| UI/run_node_tests.py | BLOCKED(approval_required) | PASS | suites 3/3 (rc0) |
| UI/test_serve_summary.py | BLOCKED(approval_required) | PASS | checks 17 / red 3 |
| UI/probe_three_lens.py | BLOCKED(approval_required) | PASS | checks 39 / failed 0 |

## 五、残余与风险（三值）

- **已证实**：上述全部机器判据成立；live HTTP 与 UI 点击均恢复 ok；F701 未被本轮触碰。
- **推断**：无。
- **当前不可判定**：`ui/README.md` 中历史数值仍保留作为“批次证据”，若不看上下文可能被误读为 live 门（已加推导口径说明，判定为文档表述风险、非缺陷）。
- **设计取舍风险（非缺陷，供人类知悉）**：去掉时点计数后，若语料发生“部分文档被移动/漏扫”（如 135→134 且结构自洽），live 刷新**不会**再以计数不符拒绝；结构闸门只覆盖空语料/非法头/重复 id/非归档 legacy/status 不支持/root 自洽等。此与人类裁决“实时重扫、不得以时点计数拒绝”一致，属接受残差。

## 六、与修复叶报告的一致性

- REPORT 声明的计数、root、live 结果、套件 PASS 全部**复现一致**。
- 唯一差异：REPORT 用 `--approved-overrun` 跑 300s 墙；本复核按任务书禁用 overrun，故 300s 参数下为 BLOCKED（程序性），改用 120s 允许态复跑取得同结果。
- 任务书 item 2 的 `content_hash` 方法前提不成立（v3 members 无该字段），已用等价证据替代。
