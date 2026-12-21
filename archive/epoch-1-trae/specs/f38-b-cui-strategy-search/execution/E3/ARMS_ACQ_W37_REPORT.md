# f38-b · W37-A/B · 补采 + ETA —— **BLOCKED（资源门）+ ETA（基准估算）**

> 执行叶：f38-b W37-A/B（叶；G0 点名锚定 #1）。run 根：`test_reports/f38/f38b_w37_arms_20261126T104502Z/`。
> 真核 prokaryon + 真 provider deepseek-flash；私端口 24814/24815；产品默认 off/S0；producer sha `6b61d411…ab7df`（只读未改）。
> **桥账本已修复**（W36 的做了隔离）：本次 kernel+bridge **均 PASS 起栈**（kernel 36568 / bridge 36016）→ 通道恢复。

## 1. 一句话状态

**采集 BLOCKED（resource_avail_low，非产品红）**：preflight `avail_mb=6026.4 < 6144`（后续降至 5672/5999）→ 适配器拒绝 spawn（红线：avail<6144 不得 spawn）。**0 子 case 采集**；S2/S3/S2k3 无新增、V9 未变（S2=40、S3=14、S2k3=22）。**ETA 用既有同驱动实测基准给出**（见 §3）。

## 2. 采集表（本波）

| 臂 | case | 结果 | 原因 |
|---|---|---|---|
| S2 dense×2（s2h1,s2h2 起跑） | — | **BLOCKED** | preflight avail 6026<6144（资源门） |

- 证据：`adapter/s2h1/summary.json`（`reason=resource_avail_low, avail_mb=6026.4, avail_floor_mb=6144`）、`adapter/s2h2/summary.json`。
- 短等复测 avail=5672 → 仍低；释放本叶栈后 avail=5999（他支线占用，非本叶）。
- 未产生 raw_replay/window_keys/new_split_assignment（0 case）。

## 3. ETA（必给；基准 = 同驱动既有实测）

**实测基准（同 `w14_driver` + adapter，私栈）**：
- 每 S2 dense case 时长：W35B2 `s2f1`=241s、`s2f2`=202s；W33 8 case 207–275s ⇒ **均 ≈ 235s ≈ 3.9min/case**。
- 每 S2 case 产出 V9-holdout 窗：W35B2（2 case→4 holdout 窗）=2.0/case；W33 有效（7 case→12 holdout）=1.71/case ⇒ **≈1.85 holdout 窗/case**（floor(.45N) 分层效应）。
- S3 case 灾点（W29 s3_o..t：4,1,4,3,7,9）≈4.7/case，holdout 子集 ~45% ⇒ **≈2.1 holdout 灾点/case**。
- S2k3 case 灾点（W25 s2k3_1..5：4,2,8,2,6）≈4.4/case，holdout ~45% ⇒ **≈2.0 holdout 灾点/case**。

**目标 A：S2 V9-holdout 窗 40 → 150（+110 窗）**
- 需 S2 窗：**+110**；子 case：110 / 1.85 ≈ **60 case**；批数（10 case/批）：**6 批**；时长（串行 3.9min）：60×3.9 ≈ **234min ≈ 3.9h**。

**目标 B1：S3 V9-holdout 灾点 14 → 30（+16）**
- 子 case：16 / 2.1 ≈ **8 case**；时长 ≈ 8×3.9 ≈ **31min**（+1 批）。

**目标 B2：S2k3 V9-holdout 灾点 22 → 30（+8）**
- 子 case：8 / 2.0 ≈ **4 case**；时长 ≈ 4×3.9 ≈ **16min**。

**合计（全目标，串行）**：≈ 60+8+4 = **72 case ≈ 6 批 ≈ 4.6h**。

**⚠️ ETA > 3h（S2 主项 3.9h）⇒ 明确标出；降本方案**：
1. **每 case 增 turn**：driver PLAN 5 turn → 8–10 turn，S2 每 case 窗数 ~1.6–2.0× 且 holdout 窗/case 随之升 ⇒ case 数 ~60→**~30–38**，时长 ~3.9h→**~2.0–2.5h**；
2. **并行度↑**：资源允许时 ≤2 并发（本叶已按需可用），串行时长 **÷~1.8** ⇒ ~2.0h（单靠并行）或 **~1.2h（并行+增 turn 合并）**；
3. **case 加量/批**：批大小 10→按资源上调（如 12–16/批），批间不空转。
> 注意：以上仍受**资源门 avail≥6144** 硬约束——本波即因该门 BLOCKED；把并行度拉到 2 与「他支线占用」会互相挤压，需**跨支线协同**（TSL）分配内存窗口，否则 ETA 会因反复 BLOCKED 而劣化。

## 4. Provenance + 闸门 + 剩余

- producer sha `6b61d41101dcff4ff86f26c9a44b926c57d10a6f5c170cc23792f7b7208ab7df`（只读未改）。
- 闸门：`test_entry_adapter --mdlt-gate hard --manifest …/f38b-trace-acq.md`；**manifest ok=true**，但 2 case **BLOCKED(resource_avail_low)** before spawn（未进入被测路径，非 rc 结论）。
- 清理：kernel 树(36568,35484,35816,36648)、bridge 树(29356,36016,34160,34308) 精确 kill；**24814/24815 FREE**；23333 pid32644 未动；默认 off/S0；avail 释放后 5999（仍受他支线占用）。
- **剩余**：A/B 全部未推进（0）；解除需 avail≥6144 的稳定窗口（跨支线协同/等占用下降）。

## 5. 召回记录（逐节点三项点名）

- 启动/检测：M4=叶（不建代表/不裁定）｜TSL#detect+I-7｜lelouch#role=叶（上级指定 #1）。
- 起栈（桥已修复）：M4=叶｜TSL#I-7｜lelouch#仅自身 PID、无窗 spawn。
- 采集→BLOCKED(resource)：M4=叶｜TSL#I-7（不抢他支线资源）｜lelouch#资源门硬约束、超即停不叠负。
- ETA 估算：M4=叶交付（基准来自既有实测，非本波）｜TSL#I-7｜lelouch#标注>3h+降本、不自审升级 independent 结论。
- 收尾/报告：M4=叶产物=本报告｜TSL#（呈报，未涉争）｜lelouch#不自闭合、返回闸门包（需资源窗口/协同）。
