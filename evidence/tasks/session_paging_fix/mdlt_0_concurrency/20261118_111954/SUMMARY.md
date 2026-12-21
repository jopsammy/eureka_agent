# B governance three-family stability rerun (parentCherry rebuild) — 20261118_111954

## Premise / craft reads
- kernel **9712 @23336**, bridge **21836 @8770**, electron 12936 / api 23391 / cdp 9391, vite 33308 / 5231; 4096 FREE; human Cherry 23333 running (untouched).
- `out-offset-58/main/index.js`: `parentCherrySessionId` ×11, `parentCherryId` ×17.
- craft_read_6 recorded: `10_机器活测与对账手册.md` L1582–1621 (B-85..B-89) + L1894–1968 (B-101..B-108) re-read; `AGENTS.md` §4.13/§4.16.

## Runs
| run | verdict | kernel children | local child (parent=new root) | parentCherry mirror | left panel families | budget | AEP 409 | spawn 503 | SSE drop | elapsed |
|---|---|---|---|---|---|---|---|---|---|---|
| B_run1 | **FAIL** | 3 | 3 ✓ | 0 mirror rows | 3 ✓ | 0 | false | **true** | false | 7.2s |
| B_run2 | **PASS** | 3 | 3 ✓ | 0 | 3 ✓ | 0 | false | false | false | 7.0s |
| B_run3 | **PASS** | 3 | 3 ✓ | 0 | 3 ✓ | 0 | false | false | true | 7.3s |

**Stability = 2/3 PASS.**

- **run1 FAIL (503)**: Geass child session created (`dispatch_started`), then `prompt_async` returned **HTTP 503 `EUREKA_NOT_READY`** — write channel `/internal/lease/acquire`, `[WinError 10048]` transient_exhausted, at 11:20:12.976/.977; submission `execution_failed`; the Geass child never ran. All three family rings were visible, but per instruction any 503 ⇒ FAIL. Evidence: `B_run1/spawn_503_timeline.json`.
- **run2**: clean PASS (no 503, no SSE drop, no mirror).
- **run3**: PASS with an SSE drop at 11:21:14; local rows were canonical (`parent_session_id=root`, `mirror=false`), left panel still showed 3 family badges. SSE drop alone did not empty the panel.

## parentCherry 自愈评估
- **未触发 / 当前不可判定**：三次运行 `local_mirror_rows = 0`，本地行均直接以 `parent_session_id = 新 root` 登记（`mirror=false`），没有任何 mirror 回落，因此 `parentCherrySessionId` 自愈路径未被验证。
- run3 的 SSE drop 没有导致左栏为空，但由 canonical 行解释，**不能归因于 parentCherry**。要证明自愈需故障注入强制 mirror 路径（父回合先终止 → 无订阅 → mirror 登记）。

## 预算 / AEP
- `budget-rejected = 0`（整个 dev-58 ledger）；AEP capacity 命中 0；无 409 预算拒绝。
- 环境未动：未重启 dev/bridge/core、未清理；4096 未监听、23333 人类 Cherry 未触碰。

## 闸门包
- 证据：`B_run1/spawn_503_timeline.json`、`B_run1/script_result.json`（`rings.bridge_scan.spawn_503_samples` / `rings.ledger.submissions`）、`B_run3/script_result.json`（SSE drop + canonical rows）。
- 根因：并发治理 spawn 后，prompt 投递走内核写通道 lease；`/internal/lease/acquire` 端口瞬时耗尽（WinError 10048），`prompt_async` 503 → submission `execution_failed`（child 存在但未执行）。
- 修法建议：内核 lease 写入通道串行化/池化 + 对 WinError 10048 有界重试；bridge 对 `EUREKA_NOT_READY` 的 prompt 投递做 lease 释放后重试；另需专门故障注入验证 parentCherry mirror 自愈。

## 证据根
`test_reports/session_paging_fix/mdlt_0_concurrency/20261118_111954/`
`SUMMARY.json` / `SUMMARY.md` + `B_run1/` `B_run2/` `B_run3/`（各含 adapter 证据、`script_result.json`、`mdlt_run.json`、`red_first.json`、`selfcheck.json`）。
