# Stage1 测试体系新层 —— PLAN

> owner：Stage1 建层中层。元纪律 `G0-zero-mask-meta-discipline-ritual`（别名 Zero/lelouch）与 `mdlt-machinery` 已显式逐节点召回。
> 依据：`test_reports/f702/f/_recon/REFLECTION_test_system_structural.md`（主诊断：缺「整机会话状态完整性」层）。
> 判定值口径：`PASS / FAIL / BLOCKED / UNDECIDABLE`（不压扁；超时/器械自检不成立不写产品红绿）。
> 唯一入口：一切判据 case 经 `test_reports/_harness/test_entry_adapter.py`（§4.13）；重头 infra（起机/重启/停机）由编排 `run_stage1.py` 自带 code-level 预算与精确自清理。

---

## 1. 要建的「缺的那一层」

反思的结论：测试体系不缺更多用例，缺的是**整机会话状态完整性**这一层。本层补三件：

| # | 名称 | 文件 | 回答什么问题 |
|---|------|------|--------------|
| 1 | **clean-env 默认路径硬门** | `case_gate.py`（+ `case_gate_ablate.py` 真机消融红先证） | 在不设任何回退 env（如 `EUREKA_LEGACY_BRIDGE_GUARD`）的**默认路径**上，桥/核/渲染/DB 是否真绿？断了「靠绕路通过」。 |
| 2 | **L4-G 最小整机黄金路径 e2e** | `case_e2e.py`（旅程）+ `case_e2e_restart.py`（重启重载） | 真核+真桥+真渲染+真 DB 同跑，走完「起→建会话→发消息→历史持久→多会话隔离→各会话裁决→桥存活→重启→历史重载」。 |
| 3 | **会话不变量套件 INV** | `case_inv.py` | INV-1 一 session 一历史(不串) / INV-2 一 session 一裁决中心(不堆) / INV-3 桥存活(默认路径) / INV-4 重启 mapping 不丢·死指针不毒化 / INV-5 一 session 一登记。每条 red-first。 |

共享驱动库：`layer_lib.py`（offset 领用/解析、clean-env full 隔离起停、prokaryon 方言感知 kernel/桥/DB 读取、CDP 复用、四值+证据落盘、两跑制 red-first、资源门/精确清理）。

## 2. 拓扑与隔离（组级契约）

- 三件共享同一组级基线（clean-env、red-first、四值、full 隔离 offset）与**同一装置窗口**（一个整机实例）→ 由本条中层持组级契约；**live case 串行**（§4.15/§4.16：逐台起停，禁盲启）。
- 实例：`EUREKA_ISOLATION=full` + 领用 offset（vite/cdp/api/kernel/bridge/hsg = base+offset 全分置），**每实例独立核/桥/账本/truth DB**；零回退 env。
- 不碰共享核 4096/23336、共享桥 8770、他路实例（baseline offset 0、dev-11）；**只按本实例 `start_dev --stop` 收口**，不按名杀。
- provider 真实（读 `~/.config/opencode/opencode.json`，key 不落盘/不打印）；模型 = `deepseek-flash`。

## 3. 编排与判定（`run_stage1.py`）

```
preflight(clean env / avail≥6144 / 领 offset)
  → clean-env 起 full 隔离实例（bringup，56s 量级）
  → 静置到 avail≥7700（build 瞬时内存回收，避免适配器资源门被瞬时低值误挡）
  → [adapter] gate_default_path   （硬门：不过则整轮不继续）
  → [adapter] e2e_golden_path     （旅程 R1–R7）
  → [adapter] inv_suite           （INV-1..5，**重启之前**判，避免被重启缺陷污染）
  → 重启（start_dev --stop + 重新 clean-env 起机）
  → [adapter] e2e_restart_reload  （XR1–XR5 / INV-4 重启面）
  → 精确收口（start_dev --stop）
  → RUN_SUMMARY.json（逐 case 四值 + default_path_green + 断点登记）
```

- 阻断重试：case 返回 `BLOCKED` 时，资源类等待内存回落后单次重试；eureka 冷启抖动等待 8s 单次重试（换新证据子目录）。
- `default_path_green = (gate==PASS ∧ e2e==PASS)`（反思 §C 的 clean-env 硬门口径）。

## 4. 红先证（两跑制，必须能红）

| 判据 | RED（合成/消融，必须 AssertionError） | GREEN（live） |
|---|---|---|
| clean-env gate 四健康 | 每条各给「Stage0 修复前 / 回退路径」合成观测（桥 eventsPath=全局+degraded、核 code=0、渲染无 store、DB 只读） | 当前 clean 实例 |
| **clean-env 真机消融**（`case_gate_ablate.py`） | monkeypatch `u0_bridge_standalone.resolve_ledger_env→{}`（消融 D1 回注 = Stage0 修复前行为）→ 桥回落**全局**账本 → `eventsPath≠本实例` 必 RED | 还原后 `eventsPath==本实例` |
| INV-1..5 | 各给反事实观测（串入他会话 / legacy fail-open 跨会话 / 桥 down / mapping 丢 / K2C≠0） | live 观测 |
| e2e 旅程 | INV-1/2/3 内嵌 red-first | live 旅程各环 |

## 5. 复跑

```powershell
cd d:\eureka_agent
$env:PYTHONUTF8='1'
# 全生命周期（自动领空闲 full 隔离 offset；跑完自动收口）
python test_reports\f702\release\stage1_layer\run_stage1.py
# 指定 offset：
python test_reports\f702\release\stage1_layer\run_stage1.py --offset 168
# 只跑判据（attach 已运行实例，跳过起机/重启/收口）：
python test_reports\f702\release\stage1_layer\run_stage1.py --offset 168 --reuse
# Piece1 真机消融 red-first（经唯一入口 adapter；scratch offset 自选空闲）：
python test_reports\_harness\test_entry_adapter.py `
  --script test_reports\f702\release\stage1_layer\case_gate_ablate.py `
  --script-arg --scratch-offset --script-arg 171 `
  --script-arg --out-dir --script-arg <ev>\script `
  --case-id gate_live_ablation --evidence-dir <ev>\adapter `
  --case-timeout-s 120 --whole-timeout-s 120 --mdlt-gate off
```

## 6. 证据落点

- 主案卷：`runs/run-20261128T162131Z/`（gate / e2e / inv / restart 各 `<case>/script` 与 `<case>/adapter`；`RUN_SUMMARY.json`）。
- Piece1 真机消融：`runs/run-20261128T162131Z/gate_live_ablation_171/`。
- 真断点详证：`STAGE1_FINDINGS.md` + `_dev/probe_157.py`、`_dev/query_truth*.py`、`_dev/repro_restart.py`、`_dev/query_index.py`（dev-only 诊断，非正式证据）。

## 7. 阶段定位

- 本层为**通道 A（机械化测试，经唯一入口 adapter）**；三件 case 未注册为 MDLT `recipe`（`--mdlt-gate off`），**不冒充 MDLT 正式证据**。若需升为正式 MDLT，注册 `references/recipes.yaml` + manifest 属 Stage2（见 FINDINGS）。
- 本层只建层、只取证；**不改产品代码**。
