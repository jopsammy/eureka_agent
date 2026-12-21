# L1-g 拆分复证（GB1 静默窗复证叶 · 2026-11-16）

> 叶角色：f24 GB1 静态批 · 静默窗复证叶。写面仅 `channelA_static/**`。
> **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 点闭合。

## 一、切片语义（不改 `run_l1_gb.py`）

`run_l1_gb.py --only L1-g --slice a:b`：先取 `L1-g-*` 子片（= renderer-browser 的 real 文件列表，
1-based），再截 `gsel[a-1:b]`；顶层 `--only L1-g` 命中整族。**本次只用 CLI 参数，未改脚本。**

## 二、登记结果（`run_static_shards.py` SHARDS 新增 3 个 sub-shard）

| sub-shard | slice | 文件数 | est_wall_s | 六值 | 是否 spawn | 证据 |
|---|---|---|---|---|---|---|
| `L1-g-s1` | `1:45` | 45/135 | 600 | **BLOCKED(needs_human_approval_gt300)** | 否 | `evidence/L1-g-s1/blocked_preflight.json` |
| `L1-g-s2` | `46:90` | 45/135 | 600 | **BLOCKED(needs_human_approval_gt300)** | 否 | `evidence/L1-g-s2/blocked_preflight.json` |
| `L1-g-s3` | `91:135` | 45/135 | 600 | **BLOCKED(needs_human_approval_gt300)** | 否 | `evidence/L1-g-s3/blocked_preflight.json` |

估时按比例：整片 1800s × 45/135 = **600s/片 > whole 300s**。
`redirect_policy` 对 `est_wall_s > 300` 一律 `allowed=false` → `BLOCKED(needs_human_approval_gt300)`，
**不 spawn、不申请 >300s 豁免**（§4.13 v46 + 本叶委派约束）。

## 三、结论：3 等分不成立，最小可行切分 = 7 片

- 3 等分（45 文件/片）**无法落在 300s 墙内**；按 300s 反推上限 ≈ 22 文件/片。
- **最小可行拆分 = 7 片 × 20 文件 ≈ 267s/片**（≈1800s/7，留 ~33s 余量；6 片 × 22.5 文件≈300s 贴墙无余量，不推荐）。
- 即使切成 7 片，renderer-browser 仍需 **1536MB 重载例外审批**（历史峰值 1014~1668MB；本批 `R0/Fva-6tests`
  在 1536 下仍 1639MB → BLOCKED），故 L1-g 的放行条件是**两个**：①≥7 片切分 ②RSS 例外。

## 四、未执行项与原样保留

- 本次**未**执行任何 L1-g 真实切片（无 spawn、无 case 级证据，只有 `blocked_preflight.json`）；
  不得据此判 PASS / FAIL，也不得把 BLOCKED 写成「产品红」。
- 原 `L1-g` 整片条目（est 1800s）在 `execution_status.json` 保持 `BLOCKED(needs_human_approval_gt300)` 不变。
- 163 条既有 L1-g 历史证据（R4/R5/R9/129 复用）未触碰。

## 五、复算命令

```powershell
python test_reports/f24gb/gb1_static_20261116/channelA_static/run_static_shards.py --plan
python test_reports/f24gb/gb1_static_20261116/channelA_static/run_static_shards.py --execute L1-g-s1 --approval-ref GB1-QUIET-20261116
```

（`--plan` 仍断言 34 片事实源一致性：sub-shard 不计入 `plan_ids`，单列 `sub_shards`。）

---

# 六、本批执行结果（2026-11-18，batch `f24-L1G-20261116` · L1-g 7 片执行叶）

> **s1–s3 已被 p1–p7 取代**：s1/s2/s3（3×45 文件、est 600s/片）因 `>whole 300s` 全部 BLOCKED 未 spawn，
> 其记录原样保留于 `execution_status.json.l1g_split.previous_batches.GB1-QUIET-20261116_s1_s3`；
> `SHARDS` 中不再注册 s1–s3。父 `L1-g` 整片条目（est 1800s）保留且**顶层 verdict 仍为 BLOCKED**。

## 6.1 执行口径

- 每片经 F40 唯一入口（`run_static_shards.py --execute L1-g-pN` → adapter）；
  墙 = case 300s / whole 300s / step 30s / stall 30s（est≤300 自动 case=300，带 `--approved-overrun`）。
- **1536MB 重载例外**：`--rss-limit-mb 1536 --approval-ref f24-L1G-20261116 --evidence-tag l1g`；
  运行期 child RSS >1536 即 `BLOCKED(resource_rss_high)`，**保留证据、不升高上限**。
- 六值原样；单片失败不中断其余片。

## 6.2 逐片结果

| # | sub-shard | slice | 文件数 | 六值 | wall_actual | child RSS max | 已完成/应有 | 证据 |
|---|---|---|---|---:|---|---:|---:|---|
| 1 | `L1-g-p1` | `1:20` | 20 | **FAIL** | 240.6s | 1405.5MB | 20/20 | `evidence/L1-g-p1_l1g` |
| 2 | `L1-g-p2` | `21:40` | 20 | **BLOCKED** | 154.9s | **1592.4MB** | 13/20 | `evidence/L1-g-p2_l1g` |
| 3 | `L1-g-p3` | `41:60` | 20 | **BLOCKED** | 12.5s | **1566.5MB** | 0/20 | `evidence/L1-g-p3_l1g` |
| 4 | `L1-g-p4` | `61:80` | 20 | **BLOCKED** | 24.6s | **1667.3MB** | 1/20 | `evidence/L1-g-p4_l1g` |
| 5 | `L1-g-p5` | `81:100` | 20 | **BLOCKED** | 20.9s | **1586.2MB** | 1/20 | `evidence/L1-g-p5_l1g` |
| 6 | `L1-g-p6` | `101:120` | 20 | **PASS** | 188.0s | 1244.1MB | 20/20 | `evidence/L1-g-p6_l1g` |
| 7 | `L1-g-p7` | `121:135` | 15 | **FAIL** | 117.4s | 1081.6MB | 15/15 | `evidence/L1-g-p7_l1g` |

计数：**PASS 1 · FAIL 2 · BLOCKED 4 · UNDECIDABLE 0 · STALL 0 · TIMEOUT 0**（7 片）。

## 6.3 红 / 阻塞归因

| sub-shard | 文件级事实 | 归因（候选，未定） |
|---|---|---|
| p1 FAIL | 19/20 files green；`AgentChat.test.tsx`（32 tests，1 failed）：场景4 `interruptGovernanceChild` **expected 1 got 0**；stderr `[f27] agentSessionStream cluster actions unavailable（preload 未加载或版本过旧）` | 测试宿主 preload mock 缺 cluster actions（D-T2/D-T3 候选）或源码调用面变更未同步（D-T5 候选）；**不据此断言产品红** |
| p7 FAIL-1 | `Fva2B3UnknownRunningEdge.test.ts`：FV-2a/FV-2b 断言红 | **已知 intentional red**（与 final 证据登记一致） |
| p7 FAIL-2 | `R3GovernanceGroup.r3.test.ts`：成员字段形状 `7 fields` vs 期望 `6 fields` | 源码/契约新增字段未同步测试（D-T5 候选） |
| p2/p3/p4/p5 BLOCKED | p2：13 files 绿后越线；p3：首文件即越线；p4/p5：1 file 绿后越线 | **资源事实**：child RSS 1566.5~1667.3MB > 1536；未升高上限、未硬跑 |

## 6.4 覆盖与资源

- 文件覆盖：**70/135 实际执行**（p1 20 + p2 13 + p4 1 + p5 1 + p6 20 + p7 15）；**65 未执行**（p2 7 + p3 20 + p4 19 + p5 19）。
- wall：单片最大 **240.6s**（p1）≤300；无 >300s、无 TIMEOUT/STALL。
- RSS：峰值 **1667.3MB**（p4，>1536 → BLOCKED）；其余越线片见上表。
- orphans：**7/7 片均 `[]`**；avail 最小 **8176.1MB**（≥6144）。
- 源码核对：`modules/模块14_*` 零变化；`cherry-studio-v1.9/src` `changed_total=3`
  （2 为本批 vitest 浏览器模式失败截图装置产物、1 为他线在途新增测试文件），详见 `l1g_source_check.json`。

## 6.5 结论边界

- `L1-g` **整片仍未跑**（顶层 BLOCKED 不变）；7 片段结果**不构成** L1-g 整片 PASS/FAIL。
- 4 片 RSS 阻塞需更低内存测试方案或更高上限的人类裁决（本叶不申请、不升高）。
- **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 点闭合。

---

# 七、p2–p5 @2048 例外复跑（2026-11-18，batch `f24-L1G-2048-20261118`）

> 人类**永久批准 2048MB**（renderer-browser）。本批只跑 p2–p5；p1/p6/p7 未重跑（沿用 1536）。
> 证据 `evidence/L1-g-pN_l1g2048/**`；1536 旧证据 `_l1g` 未覆盖。

## 7.1 逐片（2048）

| sub-shard | 六值 | wall(s) | child RSS max | 已完成/应有 | reason |
|---|---|---:|---:|---:|---|
| L1-g-p2 | **FAIL** | 296.6 | 1804.8MB | 19/20 | `nonzero_exit:4`（inner runner 295s shim 超时） |
| L1-g-p3 | **FAIL** | 297.2 | 1913.0MB | 18/20 | 同上 |
| L1-g-p4 | **PASS** | 251.2 | 1993.7MB | 20/20 | completed_exit_0 |
| L1-g-p5 | **PASS** | 232.9 | 1674.2MB | 20/20 | completed_exit_0 |

2048 计数：**PASS 2 · FAIL 2 · BLOCKED 0 · UNDECIDABLE 0 · STALL 0 · TIMEOUT 0**。

## 7.2 最新可用（p1/p6/p7=1536，p2–p5=2048）

**计数（7 片）：PASS 3 · FAIL 4 · BLOCKED 0 · UNDECIDABLE 0 · STALL 0 · TIMEOUT 0**

覆盖 **132/135**（p2 余 1、p3 余 2）；单片 wall 最大 **297.2s**；orphans **4/4=[]**；avail 最小 **6758.4MB**。

## 7.3 结论

- 2048 足够覆盖内存（峰值 1993.7MB @p4，余量 ~54MB），**本批 0 片 RSS BLOCKED**；未升上限。
- p2/p3 的 FAIL 是**时间**：20 文件需 ~310s > inner runner 295s shim 墙；未写成 PASS/TIMEOUT，保留 FAIL + `reason_detail`。
- p4/p5 全绿；`l1g_split` 以 `attempt_1536` + `attempt_2048` 双记录，`counts`/`files_per_slice` 取最新。
- 父 `L1-g` 整片仍 **BLOCKED**；归因（p1/p7）见 `P1_P7_ATTRIBUTION.md`。
- **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 点闭合。

