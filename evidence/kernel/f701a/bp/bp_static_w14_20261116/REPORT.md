---
timestamp: "2026-11-16 22:12:00"
issue_id: "模块0-20261116-W14"
status: "已完成（叶交付；未自闭合）"
related_files:
  - "d:/eureka_agent/modules/模块0_核适配层/u0_http_bridge.py"
  - "d:/eureka_agent/modules/模块0_核适配层/test_u0_bridge_compat_reconcile.py"
affected_modules: ["模块0"]
---

# F701-a BP-STATIC-W14 · 8c/8d/7b/7d 静态残余补强（叶交付报告）

> 叶：BP-STATIC-W14（BP-8 8c/8d + BP-7 7b/7d 静态残余）。日期：2026-11-16。
> 角色：**叶**（G0 已召回；每节点显式召回 G0；popper-sword + popper-sword-coding 已载入；红先证先行）。
> 组级契约：`.trae/documents/20261116_模块0_F701a_W8组级接口与写面清单.md`（BP-8 桥侧 additive 写面，W11 已追认）。
> 上游只读：`test_reports/f701a/bp/bp78_20261116/REPORT.md`、BP-78 复核 `ses_e1ba4c83affe4yarSPz6pwHr8a`（SOFT 1–8）。
> **边界句**：本报告只证「静态/契约级 + 现有桥回归 + 红先证 + 消融/器械自检」；不证真实核运行期行为、不证 BP 子支线/F701-a 闭合。**不跑 live、不重启共享面、不写 public/adapter/模块i。**

## 〇、写面合规（开工前 / 收尾）

| 项 | 值 |
|---|---|
| 改前 bridge | `u0_http_bridge.py` 355911 bytes / sha256 `5a30ce852e29e78c390bb7ee0950dd426a93167db45aea8647877b621924bd2b`（20:09:05） |
| 改后 bridge | 362086 bytes / sha256 `ddea35e4e9c562c85b1a6d0c34b747229c47bd172be0e960352d0dfb219f141f` |
| 改前测试 | `test_u0_bridge_compat_reconcile.py` 47357 bytes / sha256 `c322674cfc10161c13ad2bd4e16c3c91a677481363f02bf06e3ad291918980e3` |
| 改后测试 | 63670 bytes / sha256 `f461bdd133ab4251fc7830c4b12d94f3562f9df3f8441ad6e69fa22dac7a90cb` |
| 只读 adapter | 188615 bytes / sha256 `6157904b48f4274f206cff7edf28e9921666c851a1e4a69fee7bca2e59093708`（与 BP-78 一致，未改） |
| 冻结表 | `_ROUTES` **42** / `_BP2_NATIVE_ROUTES` **2** / `_dispatch` 未改（脚本机判） |
| 未写 | `public/**`、`u0_kernel_adapter.py`、`u0_bridge_standalone.py`、`modules/模块i_*`、dev/live、共享核/桥 |
| 是否触碰禁止写面 | **否** |

## 一、交付状态（file:line）

| 项 | 状态 | 实现 / 证据 |
|---|---|---|
| **8c** `cached_at_ms` | **完成（静态/契约级）** | `u0_http_bridge.py:3009` 缓存条目结构；`:3015` 有界审计；`:3019` 审计记录；`:3036` 读取（年龄只由实际 `cached_at_ms` 计算，时钟回退/过期即失效）；`:3065` 写入（`time.time()` at write 作为 `cached_at_ms`）；handler `:5120/:5132/:5145` 改用 helper。测试 `test_u0_bridge_compat_reconcile.py:886`（写入时刻/命中年龄）、`:933`（TTL 用 `cached_at_ms`）、`:952`（RED：未来时间戳不得伪造命中）。 |
| **8d** 冲突原文 + native 胜 | **完成（静态/契约级）** | `u0_http_bridge.py:3783` 原文深拷贝；`:3796` 视图身份；`:3876` 首个 terminal 保存 `descriptor/raw/view`；`:3892` 兼容旧描述符；`:3923` 冲突帧含 `first_raw/current_raw/first_view/current_view/winner/winner_source/winner_side/resolution` 且 `session_state=current_undecidable`；`:3986/:4021` 两流冲突分支。测试 `test_u0_bridge_compat_reconcile.py:1042`（native 先到）、`:1079`（native 后到仍 native 胜）、`:1099/:1110`（RED：缺原文 / 缺 native 胜必须红）。 |
| **7b** `ended` 全文口径 | **完成（现行 adapter 口径；spec 差异 UNDECIDABLE）** | 测试 `test_u0_bridge_compat_reconcile.py:578`：delta 只增量一次且不等于全文、started 不带 text、ended 承载最终全文；`:659` 附近 RED `legacy_text_ended_loses_full_text`。**注**：spec §3.3.1 原口径「ended 不带 text」与 adapter 现行 `u0_kernel_adapter.py:2152-2158`（ended 带全文）不一致；本叶禁写 adapter，登记 `7b_ended_text_spec_divergence=UNDECIDABLE`（交 TX/PL/INT）。 |
| **7d** 旧消息五键形状 | **完成（legacy 五键契约级；native model UNDECIDABLE）** | 测试 `test_u0_bridge_compat_reconcile.py:662`：legacy 源 `{id,type,content,time,model}` 五键齐、最新在前；`:692`：native 源四键 `{id,type,content,time}` 可钉，`model` 无桥侧数据源（adapter native 归一 `u0_kernel_adapter.py:1588-1597` 不映射 model），显式 `7d_model_native=UNDECIDABLE`，不补造。 |

## 二、F40 唯一入口执行（120/300/30/30）

### 2.1 红先证（改代码前，现行 bridge `5a30ce85…`）

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script modules/模块0_核适配层/test_u0_bridge_compat_reconcile.py `
  --script-arg --out --script-arg test_reports/f701a/bp/bp_static_w14_20261116/redfirst/W14-STATIC-RED `
  --case-id W14-STATIC-RED --evidence-dir test_reports/f701a/bp/bp_static_w14_20261116/redfirst `
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 `
  --approved-overrun --approval-ref W14-STATIC-20261116-whole300
```

| 项 | 值 |
|---|---|
| `run_id` | **`20261116T140729Z_21272`** |
| counts | `PASS=0 / FAIL=1 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`；exit 1；wall 4.205s |
| 期望红（7 条） | `KeyError: 'winner'` ×2（8d 新判据）；`TypeError: 'tuple' object does not support item assignment` ×2（8c 新判据/未来年龄 RED）；`entry is not dict` ×1（8c 写入结构）；`RED 反事实未触发` ×2（8d 原文/native 胜判据在旧实现上恒假） |
| 既有用例 | 28 条继续通过（35 = 28 + 7 新） |
| 预检拒绝（非证据） | `20261116T140723Z_30096` 因 `whole_timeout_s=300 > 120` 缺 `--approved-overrun` 被拒，未 spawn 测试；不作红/绿证据。 |

### 2.2 转绿（改代码后）

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script modules/模块0_核适配层/test_u0_bridge_compat_reconcile.py --script-arg --out --script-arg test_reports/f701a/bp/bp_static_w14_20261116/run_w14_01/W14-COMPAT-RECONCILE --case-id W14-COMPAT-RECONCILE `
  --script modules/模块0_核适配层/test_u0_bridge_terminal_routes.py --script-arg --out --script-arg test_reports/f701a/bp/bp_static_w14_20261116/run_w14_01/W14-BP2-ROUTES-REG --case-id W14-BP2-ROUTES-REG `
  --script modules/模块0_核适配层/test_u0_bridge_terminal_projection.py --script-arg --out --script-arg test_reports/f701a/bp/bp_static_w14_20261116/run_w14_01/W14-BP3-PROJECTION-REG --case-id W14-BP3-PROJECTION-REG `
  --script modules/模块0_核适配层/test_u0_http_bridge.py --case-id W14-BRIDGE-REGRESSION `
  --evidence-dir test_reports/f701a/bp/bp_static_w14_20261116/run_w14_01 `
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 `
  --approved-overrun --approval-ref W14-STATIC-20261116-whole300
```

| 项 | 值 |
|---|---|
| `run_id` | **`20261116T141004Z_34644`** |
| counts | **`PASS=4 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`**；exit 0；total wall **55.37s** |
| `W14-COMPAT-RECONCILE` | PASS；4.181s；**35 tests（21 GREEN + 14 RED）**；`red_non_tautological=true` |
| `W14-BP2-ROUTES-REG` | PASS；4.696s；31 tests OK |
| `W14-BP3-PROJECTION-REG` | PASS；3.672s；24 tests OK |
| `W14-BRIDGE-REGRESSION` | PASS；42.77s；`test_u0_http_bridge.py` **79 tests OK** |
| 资源 | child RSS max ≤109.7MB；avail min ≥11674.1MB；四 case `orphans=[]` |
| 器械自检 | `status_request_seen` / `state_request_seen` / `message_request_seen` / `live_event_request_seen` / `scan_target_has_message_cache` **全 true** |
| 消融 | 既有 `ablation_conflict_helper_is_load_bearing` 继续通过（冲突 helper 承重） |

### 2.3 W14 证据快照（`bp78_assertions.json.w14_evidence`）

```json
{
  "8c_cache": {
    "cached_at_ms": 1794838207279,
    "write_audit": {"event": "write", "source": "kernel", "cached_at_ms": 1794838207279, "age_ms": 0, "ttl_ms": 5000, "data_count": 1, "observed_at_ms": 1794838207279},
    "hit_audit": {"event": "hit", "source": "kernel", "cached_at_ms": 1794838207279, "age_ms": 4, "ttl_ms": 5000, "data_count": 1, "observed_at_ms": 1794838207283},
    "ttl_ms": 5000
  },
  "8d_conflict": {
    "session_state": "current_undecidable",
    "winner": "native", "winner_source": "kernel", "winner_side": "first",
    "resolution": "native_wins",
    "first_view": "native", "current_view": "compat",
    "first_raw_type": "session.terminal", "current_raw_type": "session.idle"
  },
  "7d_legacy_keys": {"first_item_keys": ["content", "id", "model", "time", "type"], "model": {"id": "deepseek-flash", "providerID": "deepseek"}},
  "7d_native_keys": {"item_keys": ["content", "id", "role", "seq", "time", "type"], "model_source": "absent", "verdict": "UNDECIDABLE"}
}
```

## 三、残余 / 未闭合（如实）

| # | 残余 | 类型 | 去向 |
|---|---|---|---|
| 1 | 8c 仅离线证明「`cached_at_ms`=实际写入时刻 + TTL 只读该字段 + 时钟回退失效」；真实并发读/系统时钟跳变的运行期年龄未 live 采样 | 未观测 | INT / 通道 B |
| 2 | 7b：spec §3.3.1「ended 不带 text」与 adapter 现行「ended 带全文」不一致；本叶禁写 adapter | 契约/口径 | TX adapter owner + PL 裁决；INT 真实旧消费者回归 |
| 3 | 7d：native 投影 `model` 无桥侧数据源（adapter 不映射）；fake 无 model 时按 UNDECIDABLE 处理，未伪造 | 未观测/设计 | TX adapter owner / INT |
| 4 | 8d 冲突升级在真实 TX-MAP 单发路径上的运行期可达性（adapter 先抑制 post-terminal） | 未观测 | INT / 通道 B |
| 5 | S3（`observed_at_ms/stale` 真实缓存年龄）、S4（真实核 terminal 的 status.type） | 未观测 | INT / 通道 B |
| 6 | 无 live、无通道 B；未重启共享核/桥；未写 public/adapter/module i | 范围 | 交父层/INT |
| 7 | `rules-6` 正式变更档不在本叶写面；本报告为同构替代 | 流程 | M2/PL 归档 |

## 四、三段交接

- **(1) 工程过程**：读 BP spec §3/§4 + tasks BP-8 + checklist FC-BP-8 + BP-78 报告/复核 SOFT → 记录改前 bridge/test sha → 先写新判据测试并在旧 bridge 上跑红（7 条期望失败）→ 实现 8c（`cached_at_ms` + 有界审计 + TTL 只读该字段）与 8d（双方完整原文 + native/kernel 胜 + `current_undecidable`）→ 补 7b/7d 断言 → F40 四套件全绿（run `20261116T141004Z_34644`）。
- **(2) 交接状态**：本叶交付 **已完成（未自闭合）**；BP-8 8c/8d、BP-7 7b/7d 静态残余 **PASS（契约级）**；BP 子支线 / F701-a **未闭合**；S3/S4/7b 差异/7d native model/8d 运行期可达性 = **UNDECIDABLE**。
- **(3) 最终结果**：bridge `ddea35e4…`（362086B）；test `f461bdd1…`（63670B）；F40 `20261116T141004Z_34644` **PASS 4/4**（35/31/24/79 tests）；红 `20261116T140729Z_21272`（3F+4E，期望红）；冻结表 `_ROUTES` 42 / `_BP2_NATIVE_ROUTES` 2 未改；禁止写面 **未触碰**。

## 五、证据清单

| 文件 | 内容 |
|---|---|
| `redfirst/` | 改前红跑（`W14-STATIC-RED` 九件套 + `bp78_assertions.json`） |
| `green_try1/` | 新测试单独转绿（可选过程证据） |
| `run_w14_01/` | 正式 4 case 证据九件套（`summary.json` + 每 case result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans + 断言 JSON） |
| 本文件 | 叶交付报告（写面 / 状态 / 红绿 / 残余 / 三段交接） |
