# GB-RUN（初版）· 三通道可复跑入口 + 审批门

> **定位**：f24 黄金基线支线「可复跑入口」的**初版（静态面）**。live 面待 GB2 刷新。
> **唯一入口**：`test_reports/_harness/test_entry_adapter.py`（F40）。本文件只定义**调用模板与纪律**，不产生任何 PASS。
> **状态**：GB-RUN 初版 = **未闭合（静态入口模板完成）**；不宣称 GB1 / CP-GB-B / CP-GB-final 闭合。

---

## 一、唯一入口与基本调用

```powershell
# 单案（脚本 = .py 探针）
python test_reports/_harness/test_entry_adapter.py ^
  --script <abs_or_rel_script.py> ^
  --script-arg <ARG> ^
  --case-id <CASE_ID> ^
  --evidence-dir test_reports/f24gb/<your_evidence_dir> ^
  --case-timeout-s 120 --whole-timeout-s 300 ^
  --step-timeout-s 30 --stall-s 30

# 多 case（每次 --script 开一个 case）
python test_reports/_harness/test_entry_adapter.py --parallel 2 ^
  --script a.py --script b.py ^
  --case-id A --case-id B --evidence-dir <dir>
```

**offset 传参（适配器无 `--offset`）**：
```powershell
python test_reports/_harness/test_entry_adapter.py ^
  --script <probe.py> ^
  --script-arg --offset --script-arg 47 ^
  --case-id <id> --evidence-dir <dir> ^
  --case-timeout-s 120 --whole-timeout-s 300
```

> 直跑 `run_l*.py` / `b0*.py` / `vitest` / playwright / `python probe.py` **只能作为**适配器内 `--script` **或**非测试静态证据；**不得产生闭合/委派/审查证据**。

---

## 二、审批门（强制）

| 生效墙 | 必须具备 | 缺省行为 |
|---|---|---|
| `<=120s` | 无 | 允许 |
| `>120s` 且 `<=300s` | `--approved-overrun` **+** 非空 `--approval-ref` | **拒绝**（exit 2，`BLOCKED`，不 spawn） |
| `>300s` | `--human-approved` **+** 非空 `--approval-ref` | **拒绝**（exit 2，`BLOCKED`，不 spawn） |
| `>5min` 单轮 | **跑前**人类显式授权该特定轮次 | 禁跑（适配器参数不替代人类授权） |

`case_timeout_s` 与 `whole_timeout_s` **分别**校验；任一越级缺审批 → 整轮拒绝。审批信息写入每 case `time_wall.json` 与 run 级 `summary.json`。

**资源例外（1536）**：`--rss-limit-mb` 默认 1024；**仅 cherry renderer-browser / web typecheck** 因进程树 RSS 超 1024MB 被 `BLOCKED(resource)` 时，可经人类审批 `--rss-limit-mb 1536 --approval-ref <ref>` 复跑；仍须 `avail≥6144MB`、记录实际 RSS 与引用；**不得再高**；不得把 `BLOCKED` 改写成 PASS。

---

## 三、三通道入口（静态面）

| 通道 | 入口 | 证据落点 | 说明 |
|---|---|---|---|
| A（静态） | `python test_reports/f24gb/gb1_static_20261116/channelA_static/run_static_shards.py --list/--plan/--execute <shard>` | `channelA_static/evidence/<shard>/**` | 执行型一律经适配器；默认 dry-run |
| B（静态审计） | `--script test_reports/f24gb/channelB/registry/audit_points.py` 或 `b1_chain/audit_bidirectional.py` | `b1_chain/**` | 静态骨架；不产 PASS |
| RT（静态 schema） | `--script test_reports/f24gb/gb1_static_20261116/rt1_schema/audit_rt_schema.py` | `rt1_schema/**` | 不执行攻击 |
| M（映射） | `--script test_reports/f24gb/gb1_static_20261116/mapping/audit_mapping_static.py` | `mapping/**` | append-only + 哈希断言 |
| WALL（闸门校验） | `--script test_reports/f24gb/gb1_static_20261116/run_wall/audit_wall_template.py --script-arg --evidence-dir --script-arg <dir>` | `run_wall/**` | 结构断言，不改证据 |

> 纯静态 JSON 解析脚本允许直跑，但必须在证据里写明 `adapter_required=false` + 理由（不执行产品/测试代码、不 spawn）。

---

## 四、六值与退出码

- 六值（冻结）：`PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`（`SKIP` 不计 verdict）。
- 退出码：`0` 全 PASS；`1` 非 PASS（非内部错误、非 UNDECIDABLE）；`2` 参数/审批/preflight 拒绝；`3` 适配器内部错误；`4` 非内部 `UNDECIDABLE`。
- **禁止**把 `TIMEOUT/STALL/BLOCKED/UNDECIDABLE` 落成空 / `None` / `False` / 空数组。

---

## 五、分片与墙（当前口径）

- 通用整轮 ≤5min；MDLT 单案 ≤120s；step ≤30s；stall 30s。
- vitest 逐文件/分组 ≤300s/片；不得一次全量。
- 资源：`avail ≥ 6144MB`、本进程 RSS <1GB；spawn 门前 `FreePhysicalMemory ≥ 7,500,000 KB`。
- 无可见窗：py `creationflags=0x08000000`；node `windowsHide`。
- 清理：只按适配器记录的 PID 树 `taskkill /PID <pid> /T /F`；**禁按名/端口模糊杀**；`finally` 落 `orphans.json`。

---

## 六、多窗口（live 刷新时）

- 每窗口独立 offset（45/46/47…），CDP 只连本窗口；探针参数化 offset，禁硬编码 9333/5173/23333。
- 共享核 4096 / 桥 8770 **只读 attach**；不重启、不替换。
- 同文件/同锚点写面令牌；不同写面/不同 offset 可并行。
- 本次 GB-RUN 初版**不启动 live**；多窗口模板待 GB2 实测刷新。

---

## 七、复算

```powershell
# 组级总校验（纯静态）
python test_reports/f24gb/gb1_static_20261116/static_verify.py

# 单 WP 审计
python test_reports/f24gb/gb1_static_20261116/mapping/audit_mapping_static.py
python test_reports/f24gb/gb1_static_20261116/b1_chain/audit_bidirectional.py
python test_reports/f24gb/gb1_static_20261116/rt1_schema/audit_rt_schema.py
```

> GB-RUN 初版只证明「入口模板 + 审批门 + 护栏」结构成立；**不证明通道通过**。
