# F3-A 剩余收口 —— GN-004 direct 终审结论

- **日期**：2026-11-08
- **审查方式**：`task(subagent_type="GN-004")` direct（不经 governance_submit 链）
- **GN-004 task_id**：`ses_e48360c30ffemgaLyvr5wj7aeG`
- **审查对象**：`test_reports/f26/f3_ui_only_20261107/closeout_final/**` + 四锚/note + 变更档/残余裁决包
- **KIND**：**警示放行**（非通过、非阻断）

## SUMMARY

contract 回滚 SHA、8770 令牌门/重启、F40 时间墙与清理均经独立核对成立；但 token tmp 启动 sweep 的「PASS」建立在一次真实 FAIL 之后改码/改探针再跑绿、且缺少 `ensure_token()` 级 legacy ACL 证据；A–M 闭合与 13 项残余裁决包、回归 36P/37P、dev-45/dev-47 状态、current-note G2 之间存在多处可证伪矛盾。不得按当前锚点宣告全绿。

## FINDINGS

| 级别 | 项 | 结论 | 证据 |
|---|---|---|---|
| SOFT_BLOCK | token tmp | 04:51 `adapter_probes2` 真实 FAIL（PermissionError WinError 5）+ 02:29 新桥 sweep WARN；04:52 改码后复跑绿。最终文件确已删除，但「启动 sweep 清 legacy `(R)`」未做 `ensure_token()` 级独立观测 → 证据链须补/披露 | `adapter_probes2/**`、`8770_new_bridge.err.log`、`token_tmp_cleanup.json`、`u0_mode_control.py:215-239`、`test_u0_mode_control.py:577-596` |
| SOFT_BLOCK | A–M 闭合口径 | 与残余裁决包冲突：E 回滚测试盲区、closeout_c D-T2 未登记、回归计数 36/37、active.md 无改前快照、contract 直删 public、preflight 三源证据 | `.trae/documents/20261108_模块0_F3A残余裁决包.md §二`、`test_u0_mode_control.py:345-382`、`closeout_c` stderr |
| SOFT_BLOCK | 回归计数 | `36P/5S` 实为失败首跑；PASS 运行 = `37P/5S` | `channel_a_fix/adapter_closeout_regression`（1F/36P）vs `adapter_closeout_regression2`（37P/5S） |
| SOFT_BLOCK | dev-45 / dev-47 口径 | 「dev-47/48 FREE、唯一在飞 = dev-45」错误；04:43 dev-47（W6-G1d2）IN-USE、04:46 dev-45（W5-L5c）IN-USE；`5678` 属 dev-47 残留 | `OFFSET_REGISTRY.md:217-221` |
| SOFT_BLOCK | G2 / current-note | current-note 仍写 8770 BLOCKED / pid 11180；本叶正确未写（子代理只读），但主线程 closeout 必须更新，未更新不得全局闭合 | `current-note.md`（mtime 2026-11-07 11:28:55） |
| INFO | contract SHA | **PASS**：当前/pre/post = `186b40f3…d0a0`（7）；mid = `df75441d…2e5fc`（8）；算法与 `contract_live.py::dir_sha` 同构，mid 可精确复现 | `contract_rollback_verify.json`、`mdlt_r3/evidence/contract_live.json` |
| INFO | 8770 令牌门 | **PASS**：GET 200、无/错令牌 403、模式与审计 44→44、sidecar + token + ACL `(R,W,D)`、未发送正确令牌 | `8770_verify/probe_result.json`、`8770_verify.py` |
| INFO | 8770 重启 | **PASS**：11180→12960、healthz ready、cherry 16492 / kernel 9892 未动；锚点旧 11180 现场需标注「02:29 前」 | `8770_restart.json`、当前 netstat |
| INFO | 8770 b7 | 02:29 快照 failed（旧 worker 7460 已死）；**当前 running**（pid 27128、integrity ok；lag 随采样波动，终检 153.7s；persistentInconsistencies=13 仍在） | `GET /healthz` |
| INFO | F40 | **通过**：本轮探针/测试均经适配器；case/whole ≤120s、stall 30s、RSS ≤1024MB、avail ≥6144MB；清理按 PID 树 | `adapter_probes3`、`adapter_token_tmp_tests3`、`8770_verify/summary.json` 等 |
| INFO | GN-004 final 落盘 | 本文件；原 §8.6 悬空指针已由本文件承接 | 本文件 |
| INFO | f24gb pid 18952 | 当前 `tasklist` 无匹配，登记「当前不可判定」，不触碰 | `tasklist /FI "PID eq 18952"` |

## INDEPENDENTLY_VERIFIED

四锚原文关键段；两份变更/裁决档；token tmp 文件实查 + `u0_mode_control.py` sweep/retry 原文 + 测试原文；contract 目录 SHA 独立复算（pre/mid/post）与 `dir_sha` 同构；8770 restart/verify/probe 证据 + 当前 `GET /healthz`/`GET /api/governance/mode`/netstat/tasklist；MDLT B1 重试/contract/cleanup 证据；F40 各 summary/result/time_wall/resources/orphans；`OFFSET_REGISTRY.md` dev-45/47 行；`current-note.md` mtime 与 F3-A 段。

## NOT_INDEPENDENTLY_VERIFIED（诚实边界）

- 未重跑任何探针/测试、未启 dev、未重启/杀任何进程。
- 未在原始 legacy `(R)` ACL 状态下亲自复现 04:52 sweep 删除；PASS 依赖既有证据。
- 未读取 04:52 修改前文件快照（文件未纳入 git），无法逐字证明改动范围。
- 未读取运行中 8770 进程内存，只能由 PID start time + 文件 mtime 推断未加载 02:57/04:52 编辑。
- 未验证生产 8770「正确令牌 → 200 → 应用 → 审计」正向路径（刻意未发送；仅 SI MDLT 28770 覆盖）。
- 未独立运行 5 个 red-first（adapter 运行 skip 了它们）。
- 未验证 13 项残余包每一项最新状态；未验证 b7 `persistentInconsistencies=13` 根因。
- 未写 `current-note.md`、未改锚点；落盘由拉起方执行。

## REQUIRED_ACTIONS（已在锚点中处置/登记）

1. token tmp：锚点已如实登记 `adapter_probes2` FAIL、02:29 启动 WARN 与「修复后复跑」；`ensure_token` 调用点静态断言 + 同一 sweep 真实删除；`ensure_token()` 专属 legacy ACL 端到端复现**不可判定**（临时目录 FILE_DELETE_CHILD 使其不可复现，已撤回该测试）。
2. A–M 闭合口径：note §31 / checklist §21 已改为逐项「已证 / 仍开」，不再一句全绿。
3. 回归计数：已改 **37P/5S**，并注明首跑 1F/36P 原因。
4. dev-45/dev-47：已按 `OFFSET_REGISTRY.md` 更正。
5. G2：本叶未写 `current-note.md`；主线程 closeout 必须更新七字段后才可宣称全局闭合。
6. GN-004 final：本文件已落盘；checklist 记 **警示放行**，不改 PASS。

## 终审立场

按 SOFT_BLOCK 口径为 **警示放行**：须将本文件与已更正的锚点一并送人类裁定。若人类要求「交付前零假引用/零未证闭合」，则应按 **阻断** 处理，直至上述 1–6 全部完成并重新独立复核。
