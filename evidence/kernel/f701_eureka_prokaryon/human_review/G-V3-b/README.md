# G-V3-b 人类门交付物 · 复算说明

> 只读产品代码；**未修改 `modules/**`，未修任何产品缺陷**。本目录是 F701 FULL-REGRESS 的证据包，不是 V6 裁决。

## 文件

| 文件 | 作用 |
|---|---|
| `G-V3-b.html` | 单页自包含报告（内嵌 CSS；图表走 `charts/*.png` 相对路径，离线可看） |
| `make_gv3b_charts.py` | 8 张 PNG 生成器（matplotlib；CJK 字体 Microsoft YaHei） |
| `charts/gv3b_*.png` | 图 1–8 |
| `EVIDENCE_INDEX.json` | 机读结论索引（claim → verdict → 证据 sha256/bytes → source） |
| `README.md` | 本文件 |

## 一键复跑图表

```powershell
cd D:\eureka_agent\test_reports\f701_eureka_prokaryon\human_review\G-V3-b
python -W ignore make_gv3b_charts.py
```

脚本从证据 JSON 读取数字；若证据缺失会直接报错，不会用占位值补图。图中未跑的项只在脚注写明，不画柱。

## 章节 → 输入 → 判据 → 已知偏置

| 章节 | 输入路径（相对 `test_reports/f701_eureka_prokaryon/`） | 判据 | 已知偏置 / 边界 |
|---|---|---|---|
| 摘要 / 边界 | 本报告 + 各节证据 | 只陈述证据可支持的内容 | 不宣称世界级 / SOTA / 可替代旧核 / FULL 完成 / 全绿 |
| 1 全核架构 | `full/build_a/REPORT.md`、`full/build_b/evidence.json`、`full/build_c/REPORT.md`、`full/build_c/ui_smoke.json`、`full/build_c/trace_samples.json` | 各平面有可复算读数；outbox/cold/reconcile 的 `ok=true`；读模型只读拦截；trace 4/4 | 构筑自检不等同独立证明；冷面重建依赖 consumer 已消费 |
| 2 接线矩阵 | `modules/模块i_EurekaProkaryon/wire/MANIFEST.json`、`full/build_c/manifest_check.json` | 19 点唯一 id；17 个本模块路由命中；0 mismatch；2 个核侧消费者适配 | `ui-settings` 为全新路由（`old_name_kept=false`）；核侧仅登记未联调 |
| 3 兼容 | `full/regress/channelA/compat.json`、`channelA/scan_product_terms.json`、`modules/模块i_EurekaProkaryon/compat/README.md` | compat 23 passed；scan count=8 与基线一致；rename 全 proposal | 8 是替换前基线，不是目标 0；未写 `public/`，未提交 governance_submit |
| 4 四指标 | `full/regress/capacity/summary.json`（N=20 四格）、`e2b/verdict.md`、`e2b/threshold_manifest.json` | fixed 3/3 达标即该格 PASS；E2b 原判定只转述 | M3/M4 本轮未重跑；E2b W2 无 M3/M4；样本量见 E2b L4 |
| 5 容量点 | `full/regress/capacity/summary.json`、`capacity/CAPACITY.md`、`capacity/model_policy.json` | N=50/100 为描述性测量，不施 A 门；UNDECIDABLE 不当 0/通过 | D-T2 污染；b3/b4 为下界；b6 0.0222 不是产品值；W2 fixed N=50/100 无 run |
| 6 MDLT | `full/regress/mdlt/result.json`、`wall.json`、`preflight.json`、`cleanup.json`、`step1..8.json` | 8 步逐项 status=PASS；总 wall ≤110s case 墙 | 产品路径脚本；两处 D-T1 判据修正（product_defect=false）；5 个 run 目录只引用最后一轮 |
| 7 回归矩阵 | `full/regress/channelA/{result,pytest_full,compat,scan_product_terms,rebuild_compare,reconcile_live,reconcile_redfirst,modules_untouched}.json` | pytest 231；compat 23；scan 8；rebuild 4 hash 全等；reconcile ok=true；红先证缺口非空；modules 变更 0 | 首轮 s4 为脚本缺陷已复跑；pytest 有写面副作用已按字节还原 |
| 8 账单 | `full/regress/capacity/model_policy.json`、`capacity/summary.json`、`mdlt/result.json`、`channelA/result.json`、`full/build_b/wall.json` | `v4pro_hits=0`；真实调用面有 assistant/日志/usage 证据 | 无 token 汇总、无 provider 账单 → “未计量金额”；日志提及数不是 token 数 |
| 9 残余 | `capacity/client_10048_audit.json`、`capacity/CAPACITY.md`、`capacity/anchor_check.json`、`full/build_c/REPORT.md`、`capacity/summary.json`、`e2b/verdict.md` | 只登记，不修产品；D-T2 从产品失败归因中剔除 | 四锚声明已于 `CAPACITY.md §9` 更正（产品侧四锚存在；D-T3 检索缺陷；未重跑、未改数值） |
| 10 未闭合 | 上述证据 + `channelA/reconcile_live.json` | 未跑 / 不可判定一律 UNDECIDABLE；V6 由人类裁 | 不把 BLOCKED / UNDECIDABLE 写成产品红/绿 |

## 关键复算命令

### 通道 A（F40 唯一入口）

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f701_eureka_prokaryon/full/regress/channelA/s1_pytest_full.py `
  --script test_reports/f701_eureka_prokaryon/full/regress/channelA/s2_compat.py `
  --script test_reports/f701_eureka_prokaryon/full/regress/channelA/s3_scan_terms.py `
  --script test_reports/f701_eureka_prokaryon/full/regress/channelA/s4_rebuild_compare.py `
  --script test_reports/f701_eureka_prokaryon/full/regress/channelA/s5_reconcile_live.py `
  --evidence-dir test_reports/f701_eureka_prokaryon/full/regress/channelA/adapter_run `
  --case-timeout-s 300 --whole-timeout-s 300 `
  --approved-overrun --approval-ref E2b-human-preauthorized-20261111
```

### MDLT（产品路径 8 步）

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f701_eureka_prokaryon/full/regress/mdlt/mdlt_product_path_probe.py `
  --evidence-dir test_reports/f701_eureka_prokaryon/full/regress/mdlt/adapter_run `
  --case-timeout-s 120 --whole-timeout-s 120
```

### 直接核对数字（无需重跑）

```powershell
python -c "import json; d=json.load(open(r'test_reports/f701_eureka_prokaryon/full/regress/capacity/summary.json',encoding='utf-8')); print(len(d['runs']), round(sum(r['f40']['wall_actual'] for r in d['runs']),3))"
# 30 890.284

python -c "import json; d=json.load(open(r'test_reports/f701_eureka_prokaryon/full/regress/channelA/result.json',encoding='utf-8')); print([(i['id'],i['status']) for i in d['items']]); print(d['adapter_total_wall_s'])"
```

### 校验 EVIDENCE_INDEX 的 sha256

```powershell
python -c "import json,hashlib,pathlib; r=pathlib.Path(r'D:\eureka_agent'); idx=json.load(open('EVIDENCE_INDEX.json',encoding='utf-8')); bad=[]; [bad.append(e['path']) for c in idx['claims'] for e in c['evidence'] if hashlib.sha256((r/e['path']).read_bytes()).hexdigest()!=e['sha256']]; print('claims',len(idx['claims']),'hash_mismatch',bad)"
```

## 已知偏置 / 不可当作结论的点

1. **D-T2（client 10048）**：客户端临时端口耗尽，导致 b2/b3/b4/b6 的观测丢失；这些 cps 只作参考/下界，不作产品容量上限。
2. **P1 shard 就绪窗口**：N=50/100 出现真实 `409 SHARD_DOWN` / `503 NOT_READY`；登记为产品侧观察，未修，未定性。
3. **M3/M4 未重跑**：本轮只重跑 M1/M2 的 W1/W2 四格；E2b 的 M3/M4 判定沿用，不因本轮证据变化。
4. **W1 为 fake provider**：W1 只证核架构，不证真实模型语义；W2 才是 real deepseek-flash。
5. **UI 无像素证据**：headless Chromium 不可用；只做静态断言 + 真实 HTTP 冒烟 + 结构文本。
6. **金额未计量**：证据中没有 provider 账单或 token 聚合；只有 assistant 消息数、日志提及数和单条 usage 读数。
7. **四锚声明已更正**：`capacity/CAPACITY.md §9` 已更正原“四锚缺失”表述——四锚确实存在于产品侧 `.eureka/specs/F701_eureka-prokaryon/{spec,topology,tasks,checklist}.md`；`capacity/anchor_check.json` verdict=`FOUR_ANCHORS_PRESENT`；`summary.json` 仅新增 `anchor_correction`，未重跑、未改数值。原声明保留为留痕（D-T3 点目录检索缺陷）。
8. **V6 未裁**：本报告不替代人类门；所有“通过”仅指本节证据范围内的受控读数。
