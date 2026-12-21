# 模块i_EurekaProkaryon · eureka prokaryon

## 这是什么

F701 支线的 clean-room 新核落点（`i` = 虚数 i / 独立族，人类裁决 2026-11-10）。四平面设计：

| 面 | 目录 | 职责 |
|---|---|---|
| 执行面（AEP） | `session/` + `aep/` | HTTP 面、session 生命周期、interrupt、lease/fencing、扩缩与迁移 |
| 真相热面 | `event/` | append-only 事件账本、`seq`/`event_id`、终态恰好一次、显式 fencing |
| 真相冷面 | `reconcile/` | A0 `N/A`；A1 起异步对账/闭合/审计 |
| 读模型 | `readmodel/` | 只读派生投影，可重建，非权威 |

## 当前状态（A0-ARCH 交付，非可用内核）

- **已有**：`contracts/` 下 9 份契约 + `A0_ARCH_PACKAGE.md`。
- **没有**：任何可运行实现（`session/` `aep/` `event/` `readmodel/` `reconcile/` `compat/` 由 A0-EXEC / HOT / READ / COLD / COMPAT 落地）。
- **不可宣称**：新核可用 / 替代旧核 / 8GB 承载 100 concurrent（均未实测）。

## 如何跑（计划形态，待 A0-EXEC 落地）

```powershell
# 计划入口（尚无实现，执行会失败；仅供参考接口形状）
python "modules\模块i_EurekaProkaryon\session\server.py" --config .\prokaryon.json --host 127.0.0.1 --port 23336
```

配置键（A0 为 env/JSON，无 UI）：`mode`（adaptive|manual|fixed）、`min_shards`、`max_shards`、
`target_sessions_per_shard`、`mem_watermark_mb`、`scale_cooldown_ms`、`scale_deadband_pct`。

## 如何测

1. **契约静态校验**（现在就能跑，无实例）：

```powershell
python -c "import json,glob;[json.load(open(p,encoding='utf-8')) for p in glob.glob('modules/模块i_EurekaProkaryon/contracts/*.json')];print('json ok')"
```

2. **下游包契约测试**：`event/`（T-HOT-1..10）、`readmodel/`（T-READ-1..6）、`session/`（HTTP + AEP-1..5）—— 各自按契约跑，全部先 RED 后 GREEN。
3. **任何正式执行**（单测/集成/MDLT/红队）必须经唯一入口：

```powershell
python test_reports/_harness/test_entry_adapter.py --script <your_probe.py>
```

时间墙：`case ≤120s / whole ≤300s / step ≤30s / stall ≤30s`；六值状态；九件证据。

## 读契约的顺序

1. `A0_ARCH_PACKAGE.md`（总览 + 交接清单）
2. `contracts/architecture_contract@0.md`（四平面 + AEP + 契约增量 + 回滚 + 可实验性）
3. 按角色读：`execution_contract@0.md`（A0-EXEC）/ `truth_hot_contract@0.md`（A0-HOT）/ `metrics_contract@0.md`（A0-METER）/ `compat_proposal@0.md`（A0-COMPAT）/ `readmodel_contract@0.md`（A0-READ）
4. `authority_layers.md` / `permanent_bill.md` / `redlines.md`（FC-05/06 口径）

## 边界

- 不改 `opencode/`、`public/`、`.trae/rules/**`、`.opencode/rules/**`、`.eureka/rules/**`、共享核/桥。
- 契约变更（含改名）只能走 **s0601 + Geas + 人类 V2**；本模块只出提案，不直写 `public/`。
- `process-per-agent` 不是默认执行面，也不在红线内；它是 V4 门后的有界隔离层。
