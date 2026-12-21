# prewarm_timing · MDLT 接线验证证据（第四波，未跑 live）

- 时间：2026-12-04
- 角色：组级中层（group lead）
- 本波性质：测试设计资产 + dry-run/selftest（**未跑 live 静默窗**）

## 资产

| 项 | 路径 |
|---|---|
| recipe 注册（append-only） | `.opencode/skills/mdlt-machinery/references/recipes.yaml`（`prewarm_timing` v1.0.0） |
| manifest | `.opencode/skills/mdlt-machinery/references/manifests/prewarm_timing.md` |
| 测量脚本 | `test_reports/prewarm_opt/mdlt/measure_prewarm_mdlt.py` |
| 变更档 §七 | `.trae/documents/20261204_模块0_prewarm暖机加速.md` |

## 1. 结构闸门（`--mdlt-gate hard` 同一校验器 `validate_mdlt_manifest`）

```
ok=true / reason=null / problems=[]
recipe_id=prewarm_timing / recipe_version=1.0.0 / registered_version=1.0.0
phases=[P0,P1,P2,P3]
```

## 2. runner dry-run（默认 hard + manifest 成对）

```
python .opencode/skills/mdlt-machinery/scripts/mdlt_runner.py --recipe prewarm_timing --dry-run
→ rc=0
argv = python test_reports/_harness/test_entry_adapter.py --mdlt-gate hard \
       --manifest .../references/manifests/prewarm_timing.md --case-timeout-s 120.0 --whole-timeout-s 120.0
```

## 3. 红先证（两跑制，overlap 判据）

```
python test_reports/prewarm_opt/mdlt/measure_prewarm_mdlt.py --red-first \
       --evidence-dir test_reports/prewarm_opt/mdlt/selftest
→ [red-first] RED=FAIL GREEN=PASS ok=True
```

- RED：合成串行（kernel [15,11204] → bridge [11205,17314] 无重叠）→ FAIL。
- GREEN：合成并发（kernel [15,11204] 与 bridge [0,6109] 重叠）→ PASS。
- 产物：`test_reports/prewarm_opt/mdlt/selftest/red_first.json`（`ok=true`）。

## 4. 测量脚本 dry-run

```
python test_reports/prewarm_opt/mdlt/measure_prewarm_mdlt.py --dry-run
→ rc=0，打印 mode=cold/tag=dev-236/offset=236/n=1/env/start-stop argv/runtime_dir，不 spawn。
```

## 5. 独立验证叶一行命令（静默窗）

```
python .opencode/skills/mdlt-machinery/scripts/mdlt_runner.py --recipe prewarm_timing \
  --script test_reports/prewarm_opt/mdlt/measure_prewarm_mdlt.py \
  --case-id prewarm_timing_cold --evidence-dir test_reports/prewarm_opt/mdlt/runs/<runid> \
  --case-timeout-s 120 --whole-timeout-s 300
```
（env：`PREWARM_MDLT_MODE=cold`、`PREWARM_MDLT_OFFSET=<N 避开 1~10>`、`PREWARM_MDLT_N=1`；n≥3 用多个单轮 case。）

## 6. 未做 / 残差

- 未跑 live（本波职责边界）；真实冷机端到端收益待独立验证叶执行。
- 不碰共享核 23336 / 共享桥 8770；清理只经 `start_dev.py --stop` 按自身 PID。
