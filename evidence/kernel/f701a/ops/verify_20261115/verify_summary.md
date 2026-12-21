# F701-a ops 独立核验摘要（fresh 独立叶，非恢复作者）

- **核验叶**：F701-a ops INDEPENDENT verification leaf（fresh；非 `restore_20261115` 作者）
- **核验时间**：2026-11-15T20:05:41 ~ 20:05:48 +08:00
- **模式**：只读审计（read-only audit）。未重启/停止任何服务，未改产品/契约/public/`.anchors`/`current-note`，未按名杀进程，未触碰 23333。
- **方法**：G0 元纪律（leaf）+ popper-sword 六步（coding 域）+ popper-sword-coding；本产物 = 对岸声明之外置独立复核。
- **原始证据**：`verify_result.json`（含每条工具的 argv / rc / 原始 stdout / 时间戳）、`verify_stdout.log`、`verify_ops_independent.py`（只读脚本）。

---

## 1. 三源现值（逐字）与一致性

| 源 | 现值（原始） | 时间戳 |
|---|---|---|
| 租约 `modules/模块0_核适配层/data/logs/kernel_instance.json` | `state=ready` `actualPort=4096` `kernelPid=13844` `guardPid=30236` `asOf=2026-11-15T20:05:41.073661+08:00` `guardSeq=2082` `leaseId=62c0b125-0bde-403e-819e-60e2b47074fa` | 20:05:41 |
| 守卫 `test_reports/kernel_standalone_guard.json` | `pid=30236` `state=ready` `seq=2082` `asOf=2026-11-15T20:05:41.075221+08:00` `leaseId=62c0b125-…` | 20:05:41 |
| 实际 LISTEN owner（IPv4+IPv6 去重） | `4096 → 13844`（仅 127.0.0.1）; `8770 → 13364`（仅 127.0.0.1） | 20:05:45 |
| health `4096 /api/health` | `status=200 body={"healthy":true}` | 20:05:47 |
| health `8770 /healthz` | `status=200 data.pid=13364 data.kernelChannel=up data.kernel_backend.state=up health=true b7.state=running integrity=ok persistentInconsistencies=0` | 20:05:47 |

**一致性结论**：三源一致。租约 kernelPid(13844)==4096 owner(13844)；租约 guardPid(30236)==守卫 pid(30236)==kernel 13844 的父进程(30236)；8770 owner(13364)==8770 health data.pid(13364)。租约/守卫的 `asOf` 与 `seq` 在两次采样间持续推进（seq 2076→2082），**证明为活心跳而非陈旧静态值**。

## 2. 血缘

| 关系 | 值 | 判定 |
|---|---|---|
| kernel 13844 `.ParentProcessId` | 30236 | == lease.guardPid(30236) ✔ |
| `kernel_standalone_guard.json.pid` | 30236 | == lease.guardPid(30236) ✔ |
| guard 30236 `.ParentProcessId` | 16396（launcher，已退出 alive=false） | guard 现为脱离父进程的常驻看护 ✔（符合 standalone 设计） |
| bridge 13364 `.ParentProcessId` | 1800（恢复驱动，已退出 alive=false） | 桥为驱动 spawn 后脱离、仍在服务（见限制 §7） |

## 3. 副作用

- **23333 owner 仍 27940**（Cherry Studio）——`23333_owners=[27940]`，与恢复前一致 ✔（未触碰）。
- **dev 端口现况**：5229 / 9389 / 23389 有监听，但**均属他路**，**非** ops 恢复谱系：
  - owner `22440` = `node.exe … electron-vite.js dev`，父 `22292` = `python start_dev.py --no-kill`，创建 **2026-11-15 20:04:34**（`/Date(1794744274332)/`）。
  - owner `14836` = `electron.exe … out-offset-56\main\index.js`，创建 **2026-11-15 20:04:41**（`/Date(1794744281171)/`）。
  - 端口模式 = spectrum **offset 56**（5173+56 / 9333+56 / 23333+56）。
  - `restore_startedAtMs=1794733872633`（= 17:11:12），上述 dev 实例于 **20:04:34/41** 启动，**晚于恢复约 2h53m**，且由 `start_dev.py` 而非 `restore_shared_stack.py` 拉起 → **§4.15「他路」，不归因于 ops 恢复**。
  - 归属判定：`dev_ports_owned_by_ops_lineage=[]`；`dev_ports_attributed_other_way=[5229,9389,23389]`。
- **注**：初始判据「dev 端口应为空」在我核验时产生了一次**器械假红**（他路实例恰在 20:04:34 启动）。已按 §4.15 重定判据为「无 dev 监听属于 ops 恢复谱系」→ 通过。原始误判与本更正均留痕于 `verify_result.json`（见 `checks` 与 `side_effects`）。

## 4. 证据完整性

- **九件套（F40 §4.13 证据契约）**：`result.json` ✔ / `time_wall.json` ✔ / `preflight.json` ✔ / `cmd.json` ✔ / `stdout.log` ✔ / `stderr.log` ✔ / `progress.txt` ✔ / `resources.json` ✔ / `orphans.json` ✘。
  - **`incomplete = ["orphans.json"]`**（缺 F40 九件套中的 `orphans.json`；且恢复未走 `test_entry_adapter.py`，为自定义 `restore_shared_stack.py`，见限制 §7）。
- **sha256 重算 vs 索引**：`evidence_index.json` **不含任何 sha256 字段**（`sha_baseline_fields_in_evidence_index = 0`）→ **无法与索引比对**（mismatch = **N/A，非 0**）。本轮已对全部 36 个证据文件重算并记录 sha256（见 `verify_result.json.observations.restore_sha256`），可作为**新基线**。
  - `bridge.stdout.log` 为空文件（sha256 = `e3b0c442…b855`，即空内容标准值）。
  - `bridge.stderr.log` 为**实时追加日志**，两次采样 sha256 不同（`c7b175df…` → `fd0b7549…`）——运行中不可作为稳定指纹；首次手动采样曾遇文件占用锁定（后续可读）。
- `result.json` / `evidence_index.json` 必填项：README 描述字段齐（result 的 `status=PASS` `reason=three_sources_aligned` `checks S1-S5` `side_effects` `pids`；index 的 `required_by_PL` 12 项 + `all_files` 36 项）。缺项仅为 `orphans.json` 与 sha 基线。

## 5. 器械自检 + 红先证

- **观测动作确实发生**（命令原文 + 时间戳 + 原始输出见 `verify_result.json.observations.tools`）：
  - `listeners` @20:05:45（argv=Get-NetTCPConnection…，rc=0，原始 stdout 6 行含 4096/8770/23333/5229/9389/23389）；
  - `cim_lineage` @20:05:46（rc=0，原始 stdout 含 27940/30236/13844/13364 的 ParentProcessId）；
  - `pid_alive` @20:05:47（rc=0，8 个 pid 的 alive 布尔）；
  - `dev_owner_lineage` @20:05:47（rc=0，22440/14836 的 CreationDate / CommandLine）；
  - `health_4096` @20:05:47 status=200；`health_8770` @20:05:47 status=200。
- **陈旧租约负向对照**：读 `lease_before.json` 旧 pid `kernelPid=29028` / `guardPid=47040`，独立 `Get-Process` 确认 **alive=false**（现测，非采信其自述）→ 证明旧租约的 `ready` 是**假就绪**，preflight 未采信正确。
- **红先证（反事实断言，实跑）**：4 条反事实断言**全部按预期抛 `AssertionError`**（`red_first[].outcome="AssertionError(expected)"`），证明判据有区分力、非恒真：
  1. 「4096 owner == 999999」→ 失败 ✔
  2. 「29028（陈旧 kernel）仍存活」→ 失败 ✔
  3. 「8770 owner == 4096 owner」→ 失败 ✔
  4. 「23333 owner 已离开 27940」→ 失败 ✔

## 6. 结论

**ops 恢复 = `PASS`**（限定于下列可证范围）。

- **能证明**：此刻 4096 由 13844 监听、8770 由 13364 监听、23333 仍 27940；三源（租约 / LISTEN owner / health）一致；kernel 13844 的父进程 == lease.guardPid == guard 记录 pid == 30236 且三者皆活、心跳持续推进；23333 未被触碰；无 dev 监听属于 ops 恢复谱系（5229/9389/23389 为他路 offset-56，20:04:34 起，非恢复所起）；新旧 pid 存活判据经红先证有区分力；证据文件字节可读、可重算 sha256。
- **不能证明**：`evidence_index` 无 sha256 基线，故无法证明证据**未被篡改**（只给出新基线）；缺 `orphans.json`，九件套不完整；恢复**未走 F40 唯一入口适配器**，且 bridge（13364）由一次性驱动（1800，已退出）直接 spawn、并非经 `u0_bridge_standalone` 侧车常驻登记；`kernel_backend.health` 早期为 null（延迟探测）等细项不在本核验判据内；本核验为**时点快照**（20:05），之后的状态漂移不在覆盖内。

## 7. 明确边界声明

> **本核验只覆盖「基础设施现状与证据完整性」，不代表任何支线闭合；F701-a 未闭合；R14 未跑。**
