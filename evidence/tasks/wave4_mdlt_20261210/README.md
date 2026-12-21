# wave-4B · MDLT 案卷与 P0 预检报告

> 角色：核鲁棒性根修 wave-4B 验证叶（MDLT 案卷/预检）。
> 纪律：只读探针 / 预检；**未重启 / 未 kill / 未构建 / 未跑整机 live**。
> 证据目录：`test_reports/wave4_mdlt_20261210/`。生成日：2026-12-10。

## 一、skill 加载证据（硬要求）

本叶执行 MDLT 前**已显式加载** `.opencode/skills/mdlt-machinery/SKILL.md`（路由页 → rules-MDLT 义务层 + runbook 操作层），并已读取 `references/recipes.yaml` 与 `references/runbook.md` 头部版本（runbook v1.4.1，由适配器 `runbook_version_source=runbook_head` 实测解析）。同时按强制召回块执行 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）与 `popper-sword-coding`（红先证）。

## 二、recipe 判定（是否已有适配 recipe）

- 目标场景：**终态错误语义 / 错误码透传 / 激活握手**（R1+R2+R6 end-to-end live）。
- 检索 `references/recipes.yaml` 全表：**无**匹配本场景的既有 recipe。
  - 最接近者 `f702_q17` 为「error_code 与 public/schema/terminal 草案错配 = **静态 schema 对比**」，非 live 透传/握手，不可复用。
- 结论：**不伪造**。已写候选 recipe/manifest **草案（DRAFT / 未注册）**：
  - `test_reports/wave4_mdlt_20261210/wave4b_terminal_error_activation.manifest.md`（`recipe_id=wave4b_terminal_error_activation`，`version=0.1.0`，标注 DRAFT）
  - `test_reports/wave4_mdlt_20261210/case_probe_stub.py`（case 载体占位；未注册时不执行）

> ⚠️ 该 manifest **未**登记进 `recipes.yaml`（登记 = 单写者 G-B lead 权限 + 人类授权；本叶不越权）。因此 `--mdlt-gate hard` 预期 `BLOCKED(recipe_unknown)`。

## 三、P0 预检（四值 = BLOCKED；具体 reason=recipe_unknown）

**执行入口（唯一正本）**：`python .opencode/skills/mdlt-machinery/scripts/mdlt_runner.py`（默认 `--mdlt-gate hard`）：

```
python .opencode/skills/mdlt-machinery/scripts/mdlt_runner.py \
  --recipe wave4b_terminal_error_activation \
  --manifest test_reports/wave4_mdlt_20261210/wave4b_terminal_error_activation.manifest.md \
  --script test_reports/wave4_mdlt_20261210/case_probe_stub.py \
  --case-id wave4b-p0-preflight \
  --evidence-dir test_reports/wave4_mdlt_20261210/run-20261210T131911Z-p0
```

**结果**（证据：`p0_preflight.out.txt` + `run-20261210T131911Z-p0/summary.json`）：

| 项 | 值 |
|---|---|
| P0 preflight | **BLOCKED** |
| reason | **recipe_unknown**（`recipe_unknown:wave4b_terminal_error_activation`） |
| P1 drive | SKIPPED（`preflight_blocked`） |
| P2 judge | BLOCKED（adapter_status=BLOCKED，case_verdict=null） |
| P3 closeout | DONE（orphans=[]） |
| 资源门 | avail=11335.6MB ≥ 6144MB；adapter RSS 极低 |
| 适配器 exit_code | 2（**过程返回码，不当作产品结论**） |
| 四值归并 | **BLOCKED**（非 PASS / 非 FAIL） |

> 判据纪律：`rc=2` 是适配器过程返回码，**不是**产品结论；四值由账本记录 = `BLOCKED`（`counts={BLOCKED:1}`）。未把 `recipe_unknown` 写成产品红/绿。

## 四、「旧码运行栈」独立只读证据（说明 live P1–P3 待重启）

当前运行栈 = 旧码（R6 activation 未加载），由只读 GET 探针实测（`probe_live_stack.py` → `probe_live_stack.out.json`）：

| 目标 | status | keys（摘） | contract_version | build | kernel_handshake |
|---|---|---|---|---|---|
| 核 `:23336/healthz` | 200 | counters, instance, lease, ok, pid, pool, ready, role, uptime_ms… | **null** | **无** | — |
| 桥 `:8770/healthz` | 200 | `data`（envelope） | **null** | **无** | **无** |

含义：即使上述候选 recipe 被登记，其 P0「activation 握手门（`/healthz` 必含 `contract_version`+`build`）」也会因运行栈为旧码而 **BLOCKED（实例版本/契约版本未加载）**。⇒ **live P1–P3 必须由人类重启加载新码（核/桥/Cherry 三侧）后再跑**；本叶不重启、不注入、不伪造。

> 说明：本轮实际适配器 P0 先命中 `recipe_unknown` 结构闸门（未进入实例版本检查）；「实例版本/契约版本」维度由上述独立只读探针佐证，不宣称发生过第二次适配器 BLOCKED。

## 五、live P1–P3 待重启清单（人类动作）

1. 运行栈重启以加载：核 `session/activation.py` + `http_api.py`/`server.py` 注入；桥 `u0_http_bridge.py`/`u0_kernel_adapter.py`；Cherry `activationHandshake.ts`/`EurekaAgentService.ts`。
2. 重启后核验：`GET :23336/healthz` 与 `GET :8770/healthz` 应含 `contract_version`+`build`+`contracts`（桥另含 `kernel_handshake`）。
3. 由具备 recipe 登记权限者（G-B lead，人类授权）将 `wave4b_terminal_error_activation` 登记入 `recipes.yaml` 后，方可 `--mdlt-gate hard` 进入 live P0–P3。

## 六、四值声明（本叶不越权）

- MDLT live：**BLOCKED**（P0 `recipe_unknown`；且旧码栈未加载 R6）。
- **未宣称** MDLT PASS；**未把** rc/needle 当四值。
- 红队单测（通道 A）结论见 `test_reports/wave4_redteam_20261210/README.md`。
