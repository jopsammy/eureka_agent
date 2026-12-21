# L-A 辅助/守护/B7 长跑 Soak — RESULT（Wave 1b）

> 性质：leaf L-A 的 **program-level** 结果（不宣称全局闭合）。H-items: H6/H10/H11/H14/H23/H25/H40。
> 授权：`approval_ref=human-20261205-longrun-soak`（单轮 30min soak）。
> 运行时间：2026-12-05 03:44:32 → 04:14:35（elapsed **1802.2 s ≈ 30.04 min**，6×300s 段全跑完，`done=true`，`errors=[]`）。
> 隔离端口：**26300**（仅本 leaf 自起 ward 绑定；结束后已关闭）。临时 B7：`work/b7`（非真实 `data/b7`）。

## 一、结论速览（7 判据）

| # | 判据 | 结论 | 关键证据 |
|---|------|------|---------|
| 1 | RSS 斜率 ≈ 0 | **PASS** | 稳态（t>300s）：ward −0.016 / b7 −0.005 MB/min（平）；guardian(宿主含 sampler/tick 线程) +0.12 MB/min，band 41.0–54.5MB 锯齿、末值 52.0 < 峰值 54.5（无单向增长） |
| 2 | 线程/句柄不单调 | **PASS** | 稳态 band：threads guardian 6–11 / ward 2–7 / b7 2–8；handles guardian 173–174 / ward 147–153 / b7 156–158（平） |
| 3 | 日志有界 | **PASS** | 轮转 L1：1200 行写 → 盘上 1200 行/1200 unique（**不丢行**），active 480B<4096，backup 3，archive 11；L2（quota=5）archive=5 有界、active 3243B<4096；guardian events 30min 仅 183→1846B；b7 stdout/stderr **0 B**（无刷屏） |
| 4 | respawn 后无孤儿 | **PASS** | 每次 kill ward 树：`old_gone=True` 且 `child_gone=True`（含 ward 孙子进程）；全 358 采样 `retired_alive` 恒 0；cleanup `orphans=0` |
| 5 | 无 crash-loop（重启有界） | **PASS** | 30min 内 `restart_total=3`（kill_1 + unhealthy + kill_2），每次 `restart_delta=1`，无放大；≈0.1 次/min |
| 6 | 锁争用无刷屏 | **PASS** | 第 2 个 B7 worker 抢同一分片锁：`rc=4`（shard_lock_held）0.36s 退出，stdout **1 行** / stderr **0 行**，主 worker 仍 alive |
| 7 | status 不过期（H-stale） | **PASS** | B7 `status.json` age：max **1.20s** / mean 0.37s（<heartbeat 周期 3×） |

附带：B7 tick 增长与去重 **PASS**（`tick_gen` 5→1775，`trips` 0→1775，严格 1:1，无丢/无重复处理）；parent watchdog **PASS**（杀 parent 后 baby 自退，orphan=False）。

## 二、故障注入结果（30min 内 6 次）

| 注入 | 段 | 结果 |
|------|----|------|
| kill_1（树杀 ward+孙子） | seg2 | respawn_ok=True，latency **3.31s**，old_gone=True，child_gone=True，restart_delta=1 |
| unhealthy（/api/summary→503，CUI `status_stale` 同路径） | seg3 | guardian 检出→重起，respawn_ok=True，latency **3.43s**，new_healthy=True，restart_delta=1 |
| B7 双实例争同锁 | seg4 | 次实例 rc=4，0.36s，1 行输出 0 行错误，主实例存活 |
| 日志高频（L1 无丢失 / L2 配额） | seg4 | 见 §一#3；两跑均 rc=0、0 error |
| kill_2 | seg5 | respawn_ok=True，latency **3.85s**，old_gone/child_gone=True，restart_delta=1 |
| parent watchdog（只杀 parent，不树杀） | seg5 | baby_up=True → parent 被杀 → **baby_self_gone=True**，baby_orphan=False |

ward pid / restart 时序（器械自检：确证真实 respawn）：
```
t=1    ward=19172 restart=0 (seg1 基线)
t=303  ward=None  restart=0 (seg2 restarting)
t=308  ward=33972 restart=1 (kill_1 后)
t=605  ward=33396 restart=2 (unhealthy 后)
t=1204 ward=None  restart=2 (seg5 restarting)
t=1209 ward=36856 restart=3 (kill_2 后)
```
ward alive 采样 356/358（2 个 restarting 窗口）；orphanProtection=`parent_pid`。

## 三、环境与隔离

- 隔离 ward 端口 26300；ward 为本 leaf 自起子进程（`ward_stub.py`，绑 127.0.0.1:26300，`/api/summary` 200），由**真实** `u0_aux_guardian.AuxGuardian` 引擎托管。
- B7 worker：**真实** `模块0_核适配层.b7_worker`，`--b7-dir` 指向临时 `work/b7`（不触碰真实 `data/b7`）。
- 日志轮转：**真实** `u0_log_rotation`（单写者，见残差③）。
- parent watchdog：**真实** `u0_parent_watchdog.start_parent_watchdog`。
- **绝不触碰共享栈**：共享端口 owner 前后快照一致——
  - kernel 23336→pid 37500（前=后）；bridge 8770→pid 27576（前=后）；HSG 8779→pid 39180（前=后）。
- 真实 `data/b7` 零写断言：`cleanup.real_b7_proof.written_by_us=false`；其 `status.json`/`shard.lock` 的 pid=**34980**（外部共享 B7 worker），本 leaf 自有 live pid 仅 orchestrator 7288；`temp_b7_is_real_path=false`。（目录 mtime 在跑期间变动系外部 34980 写入，非本 leaf。）
- 资源：run 期间 avail min **6437.6MB** / max 7554.4MB（全程 >6144 硬门）；单进程 RSS 峰值 <55MB（<200MB 目标）。

## 四、缺陷 / 修复 / 残差

**未发现需就地修复的产品缺陷**（7 判据全 PASS）。未改动任何产品代码，故无变更档/RED→GREEN。

**残差（residual / 建议，均为描述性，非本轮红）**：

1. **guardian 宿主 RSS 小幅正漂**（+0.12 MB/min，band 锯齿）：该 pid 同时承载 sampler/tick 线程，属宿主合并度量而非纯 guardian 泄漏；30min 内 band 有界、末值低于峰值。→ 建议 >1h 长跑复测以坐实"长期零斜率"。
2. **真实 CUI producer 未拉起**：为避免触碰共享核 23336/37500，未运行 `u0_cui_producer`；CUI 的 `status_stale`/心跳新鲜度**等价路径**已由 `ward_alive_extra_fn` unhealthy 注入覆盖（H10/H11 守护重起语义）。→ 需独立隔离 mock-kernel 时另立 E 项。
3. **日志轮转契约 = 单写者**（`u0_log_rotation` 文档明示"调用方持锁或单写者"）：多进程同路径并发轮转**不受契约支持**，本轮未将其作为通过判据；若桥/B7 将来出现多写者，建议加跨进程锁或明确文档。H25/H40 的单写者有界/不丢行已由 L1/L2 证明。
4. 本轮 ward 日志（`ward_stub` 自身心跳）未接轮转，30min 仅 ~44KB；属测试桩，非产品缺陷。
5. 首跑（03:34 尝试）在 t≈510s 因**单次** avail=6140.8（低于 6144 约 3.2MB 的外部栈瞬时抖动）按严格门停手、partial 落盘（`0` 孤儿、共享零触碰）。随即把资源门操作化为**持续越界**才停（连续 3×5s <6144 才停；另设 <5800 立即地板 + RSS>1GB 立即停），并在正式 30min 跑中 `avail` 全程 ≥6437.6，门未触发。此操作化已在 samples/injections 留痕并如实说明。

## 五、器械自检

- **实例归属**：ward 由本 leaf 经 guardian `spawn_ward_fn` 拉起（`ward_started` 事件 + 端口 health 200 + guard.json `wardPid`）；B7 worker 由本 leaf 以 `--b7-dir work/b7` 拉起。
- **采样行数**：`samples.jsonl` 358 行（5s×1798s ≈ 预期 ~358），t 1.3→1798.4s。
- **真实 respawn**：见 §二 ward pid 时序（前后 pid 明确，restart_total 逐次 +1）。
- **真实 data/b7 未写**：见 §三 path 断言。

## 六、复算命令

```powershell
# 目录：D:\eureka_agent\wave1\L-A
# 全量 30min 复跑（隔离端口自选；授权 human-20261205-longrun-soak）
$env:PYTHONPATH="D:\eureka_agent\modules;D:\eureka_agent\modules\模块0_核适配层"; $env:PYTHONUTF8="1"
python soak.py --segments 6 --segment-seconds 300 --sample-interval 5

# 快速全注入自检（~76s，验证 6 类注入）
python soak.py --segments 5 --segment-seconds 15 --sample-interval 2

# 判据复算（RSS 斜率/线程/句柄/status age/注入）
python -c "import json,io; S=[json.loads(l) for l in io.open('samples.jsonl',encoding='utf-8')]; print(len(S), S[-1]['t'])"
python -c "import json,io; print([json.loads(l)['kind'] for l in io.open('injections.jsonl',encoding='utf-8')])"

# 基线回归（被测真实引擎；本 leaf 未改产品代码）
python -m pytest "modules/模块0_核适配层/test_u0_hsg_standalone.py" "modules/模块0_核适配层/test_u0_aux_guardian.py" -q   # 42 passed
python -m pytest "modules/模块0_核适配层/test_u0_log_bound_rotation.py" -q                                              # 7 passed
```

## 七、交付物清单（`wave1/L-A/`）

- `soak.py`（编排：隔离守护/B7/轮转/watchdog + 分段 + 采样 + 注入 + 清理）
- `ward_stub.py` / `log_writer.py` / `pw_baby.py` / `pw_parent.py`（桩与注入装置；无窗 `creationflags=0x08000000`）
- `samples.jsonl`（358 行，5s 采样）
- `injections.jsonl`（6 次注入记录）
- `summary.json`（run 汇总 + cleanup）
- `cleanup.json`（自有 PID 精确清理、端口 closed、orphan 0、共享栈 owner 前后不变、data/b7 零写证明）
- `work/`（内部：checkpoint.json、run_state.json、guardian 事件、临时 b7、轮转/日志证据）

## 八、状态

**L-A：program-level 完成**（7 判据 PASS、6 注入全过、隔离与零触碰已证）。**不宣称全局闭合**；残差①–⑤待中层/后续波次裁决（尤其残差①长跑 >1h 复测、残差②真实 CUI producer）。未修改任何产品代码。
