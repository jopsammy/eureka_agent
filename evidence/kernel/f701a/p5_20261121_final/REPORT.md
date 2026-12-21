# P5 child-stop n≥21 · 终局（dev-77，2026-11-21/22）

> 角色：P5 KPI 终局 lead。纪律：G0（lelouch）→ popper-sword / popper-sword-coding →
> mdlt-machinery；F40 唯一入口；`--mdlt-gate hard`；四值；run-scoped。
> 证据根：`test_reports/f701a/p5_20261121_final/`（`samples.jsonl` 唯一追加流）。
> 未改产品/契约/public/current-note；未重启 kernel/bridge/vite/Cherry。

## 0. CDP 状态核对与恢复（只读 + 页面级）

| 检查 | 结果 |
|---|---|
| `/json/version` | 200（37ms） |
| `/json/list` | 200（2ms），page `DA1D7C3F…`，url `http://127.0.0.1:5250/#/agents` |
| TCP 9410 | connect 1ms |
| websocket eval | `1+1=2`，117ms；`readyState=complete` |
| electron 34184 | RSS 225MB；端口 owner 正常 |
| kernel / bridge | `23349`（pid 25408，`healthy/ready`）/ `8788`（pid 29824，`kernelChannel=up`） |

**结论**：CDP/browser 进程未死，初始 page 可应答；此前 `opening handshake timed out` 是
**renderer 主线程间歇阻塞**（长会话列表 + 大树提示词渲染）导致 `/json/list` 与 ws 握手超时。
**未杀进程**；只用 `Page.reload`（renderer 重同步，非栈重启）恢复，add-button 由 disabled→enabled。

## 1. harness 稳定性修改（本支线；非产品）

1. CDP 连接：`/json/list` 3 次重试 + **缓存 page ws** 兜底（目标 id 跨 reload 稳定）。
2. preflight UI 自愈：composer/madoka 缺失时 `Page.reload` 一次并重读（避免被上一 case
   遗留 reload 误判 BLOCKED）。
3. 建树提示词改**紧凑版**（减少渲染阻塞）；gate 要求 ≥2 子（1 子作 bounded fallback）。
4. 树复用：`agent_session_id` 空（登记缺口）不再强制重建；仅当有 kernel 映射且不在 runtime 时重建。
5. 样本循环异常隔离：单次 CDP 超时 → 记 invalid + 一次自愈，不中断整批。
6. `--batch-samples` 多批；每批开始 `--force-fresh-tree`；样本循环预留 35s，避免被适配器
   SIGKILL 中断 CDP（被杀的握手会拖死下一 case）。

## 2. 5 样本 smoke（恢复后，单批）

`smoke5`：5/5 valid，D = 229.2 / 213.6 / 171.6 / 196.6 / 178.9；A_main = 108.4 / 97.2 / 63.1 /
91.3 / 64.2；B_render = 120.8 / 116.4 / 108.5 / 105.3 / 114.7；identity 5/5 ok。
→ 满足「B p50≤191、D p50<300、identity 成立」。

## 3. n≥21 采样（串行多批，F40 hard）

批：b1 3 valid（另有 1 个非 child-stop 样本被分母设计排除）、b2 6、b5 6、b7 6；
其余批次因 CDP 握手/页面卡顿作废（记录在 runs/）。最终 `samples.jsonl` = 22 行。

## 4. 终局（`--finalize`，rc=0）

```
verdict = PASS
reason  = p50_p95_below_300ms(p50=207.3, p95=258.6)
valid_n = 21   invalid_n = 0   denominator_n = 21   samples_total = 22
D_total(ms): min=156.6  p50=207.3  p95=258.6  max=488.3   <300 计数 = 20/21
excluded_other_n = 1（未进入 child-stop 流程的样本，结构排除）
identity = 21/21 ok（|D_total-(A_main+B_render)| ≤ 2ms）
百分位 = nearest-rank(inclusive)
```

分层（如实）：
| 分量 | min | p50 | p95 | max | <300 |
|---|---|---|---|---|---|
| **A_main**（主进程 settle） | 47.4 | **80.3** | 143.9 | **381.8（单点离群）** | 20/21 |
| **B_render**（渲染层） | 103.8 | **119.3** | 128.6 | 156.3 | 21/21 |
| **D_total** | 156.6 | **207.3** | 258.6 | 488.3 | 20/21 |

离群分层：唯一 `D=488.3` 对应 `A_main=381.8`（主进程 settle 慢），`B_render=106.5` 正常
⇒ **归 A（main），不归 renderer**。renderer 全部 <300。

## 5. 终局判据与 R17 门

- 判据：`D p50<300 且 p95<300` ⇒ **PASS**（207.3 / 258.6）。
- `valid_n=21 ≥21`；非 `BLOCKED/UNDECIDABLE`。
- **「可再次重跑 R17」：满足**（P5 PASS）。重跑时建议沿用本目录命令与 `--tree-children 3`。

## 6. 复算

```powershell
# 单批（示例）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/r17_add_r17/_harness/r17add_case_child_stop.py `
  --script-arg --out-dir --script-arg test_reports/f701a/p5_20261121_final/runs/<b>/p5-<b> `
  --script-arg --batch-samples --script-arg 10 --script-arg --batch-id --script-arg <b> `
  --script-arg --samples-file --script-arg test_reports/f701a/p5_20261121_final/samples.jsonl `
  --script-arg --tree-children --script-arg 3 --script-arg --force-fresh-tree `
  --script-arg --tree-gate-s --script-arg 20 --script-arg --sample-budget-s --script-arg 14 `
  --case-id p5-<b> --evidence-dir test_reports/f701a/p5_20261121_final/runs/<b> `
  --case-timeout-s 110 --whole-timeout-s 120 --mdlt-gate hard `
  --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_dtotal_child_stop_n21.md

# 终局
... --script-arg --finalize --script-arg --samples-file --script-arg test_reports/f701a/p5_20261121_final/samples.jsonl ...
```

## 7. 附：作废批次（仪器，不计 KPI）

`runs/b1-20261121T194354`（1 个非流程样本 + 1 次 case timeout）、`b3-*`（CDP 握手超时）、
`b4-*`（preflight UI 未就绪，自愈前）、`b6-*`（CDP 握手超时）。
`smoke*` 与 `selftest*` 为仪器自检，不计 KPI。
