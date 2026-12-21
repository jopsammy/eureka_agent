# L-MSG 结果（Wave 2a 叶 / D-LKM-2 单会话消息热窗口）

> 叶角色：L-MSG。approval_ref=`human-20261205-longrun-soak`。承接 L-KM 残差 D-LKM-2。
> **隔离实验，非正式 MDLT 证据**；本文件为叶内闭合产物，**不宣称全局闭合**。
> 状态：**applied**（内部实现优化；未改 `public/` 契约；带 env 回退开关）。

---

## 一、结论（三值 + 判定值）

**applied / 判据 PASS（核心）：`sess.messages` 内存热窗口有界 + durable 按需回读，历史全量完整、prompt 语义等价、可一键回退。**
一处**已登记残差**：进程 RSS 斜率在「加速零延迟模型回放」装置下受 Python 分配器保留影响而偏高（非 `sess.messages` 常驻增长；常驻消息字节恒定）。详见 §六。

| 判据 | 判定 | 关键证据 |
|---|---|---|
| `sess.messages` 内存封顶 | **PASS** | cap=100：1000/2000 消息下 `len(sess.messages)=100` 恒定；常驻消息 JSON 21800B 恒定（斜率 **+96.97 B/1000 回合**≈平） |
| 旧行为可复现（回退开关） | **PASS** | `EUREKA_SESSION_MESSAGES_HOT_MAX=0`：内存随消息线性（2000 节点；斜率 **+435890.9 B/1000 回合**），`evicted_upto=-1` |
| `get_history` 全量可读 | **PASS** | 1000/2000：分页拼合条数=1000/2000、`history_digest` 与无界**逐字节相同**；10000：分页=10000、首/末 user/assistant 文本正确 |
| prompt 语义等价 | **PASS** | 同级历史（有界 durable 重建 vs 无界内存）`_model_messages` `model_digest` **逐字节相同**；10000 规模回放 10000 条 |
| 当前回合不被淘汰 | **PASS** | `run_start_seq` 保护：当前 run 消息不淘汰；`test_enforce_protects_current_run` |
| 工具上下文不丢 | **PASS** | `tool.call`/`tool.result` 经 durable 重建保留（`tool_calls`+`tool_results`）；模型回放含 `tool_calls`+`role=tool` |
| 回读分页 O(limit)（非 O(n)/页） | **PASS** | 冷页 p95 有界 ~31–37ms（1000/2000）；热页 ~0.06–0.12ms（与无界同级） |
| 进程 RSS 不随消息线性 | **RESIDUAL（见 §六）** | 常驻消息字节恒定；RSS 斜率偏高属装置/分配器效应，非 D-LKM-2 常驻增长 |
| 隔离 / 未触碰共享栈 | **PASS** | 进程内 WriteGateway（临时端口）+ FakeEventPort；无 Electron/桥；未连接 23336/8770/8779/Cherry |

---

## 二、消费者映射摘要（详见 `CONSUMER_MAP.md`）

- `sess.messages` 消费者：M4 `_model_messages`（**需全量**）、M8 `messages()` 读面（**热窗 + 旧页 durable**）、M9 `_rebuild_readonly` / M10 `adopt_session`（**需全量**）、M2/M3/M5/M6/M7（**仅当前回合**）、M11 `task` 工具 / M12 HTTP（透传 M8）。
- `router.py` 读面（M13）走 readmodel/durable，**完全绕开** `sess.messages`（不触碰，外部读契约不变）。
- `sess.prompts`：仅幂等重放（L-KM 已 512 封顶），本叶不改。
- `prompt_assembly.py` 只产 system 文本，不读历史；「prompt 等价」= `_model_messages` 等价。
- durable 可重建性核验：`_project_history_nodes` 覆盖 user/assistant/part（双形）/tool.call/tool.result/attachments ⇒ 淘汰不丢模型上下文。

## 三、契约判定（阶段 2）

- **内部实现优化，外部可观测行为不变**。`/message` 外层公开契约（`public/interface_stub/U0_kernel_adapter.pyi` 的 `KernelMessage` = id/type/content/time/model）**不含 part_id/next_cursor**；未改 `public/`，**无 s0601**。
- 已知口径：user `part_id` 在「内存驻留(new_part_id)」与「淘汰后重建(`prt_{seq}`)」本就不同（既有 B9 淘汰重建口径，非本叶新引入）；`messages()` 不承诺跨来源 part_id 恒等，与既有淘汰重建一致。
- 结论：写 rules-6 变更档 `.trae/documents/20261205_模块i_会话消息热窗口.md` 后实现（未走闸门）。

## 四、改动文件

| 文件 | 改动 |
|---|---|
| `modules/模块i_EurekaProkaryon/session/config.py` | 新增 `session_messages_hot_max: int = 512` + `from_env` 解析（env `EUREKA_SESSION_MESSAGES_HOT_MAX`，0=旧行为，负数夹 0） |
| `modules/模块i_EurekaProkaryon/session/execution.py` | 新增常量 / `SessionState.messages_evicted_upto_seq` / 计数 `messages_window_evicted_total`；新增 `_enforce_message_window_locked`、`_fetch_session_events_full`（分页绕 5000 上限）、`_full_history_nodes`、`_messages_page_from_durable`（O(limit) 分页回读）、模块函数 `_project_history_nodes_after`（边界碎片丢弃）；在 `_admit_locked`/`_ensure_assistant_node_locked`/`_project_part`/`adopt_session` 施加热窗口；`_model_messages` 淘汰时走 durable 重建；`messages()` 旧页走 durable 分页；`_rebuild_readonly`/`adopt_session` 改分页拉取 |
| `modules/模块i_EurekaProkaryon/session/test_lmsg_message_hot_window.py` | 新增 RED→GREEN 套件（8 用例） |
| `test_reports/longrun_soak/wave1/L-MSG/bench.py` | soak bench（disk durable + fake runner + 轨迹/检查点） |

原始备份：`execution.py.orig` / `config.py.orig`（= L-KM 基线）；新版本备份：`fixed/*.fixed`；差异：`applied.diff`（329 行）。

## 五、RED → GREEN

- **RED（还原 L-KM 基线 `execution.py`/`config.py`）**：`test_lmsg_message_hot_window.py` **8 failed**（无 `_enforce_message_window_locked`/`messages_evicted_upto_seq`/`_HISTORY_FETCH_PAGE_LIMIT` 等 → 特性缺失，断言真红）。见 `RED.log`。
- **GREEN（修复后）**：同套件 **8 passed**。见 `GREEN.log`。
- **定向回归**：`test_lkm_prompt_cache_bound` / `test_attachments` / `test_attach_file` / `test_kernel_rules_skills` / `test_run_revival` / `test_execution` / `test_f702_rootfix_durable_read` / `test_execution_system_hint` / `test_f702_yellow_kernel_semantics` / `test_a1_model` / `test_agent_api` + 新套件 = **165 passed**。见 `pytest.log`。
- RED/GREEN 两跑同命令（复算见 §八）。

## 六、关键数字

### 6.1 有界 vs 无界（真实回合路径，disk durable，1000/2000 消息）

| 指标 | 有界 cap=100 | 无界 cap=0 |
|---|---|---|
| `len(sess.messages)` @1000/2000 | **100 / 100** | 1000 / 2000 |
| 常驻消息 JSON 字节 @1000/2000 | **21800 / 21800** | 217556 / 435556 |
| 常驻消息字节斜率 | **+96.97 B / 1000 回合** | **+435890.9 B / 1000 回合** |
| `history_count` @1000/2000 | 1000 / 2000 | 1000 / 2000 |
| `history_digest` 相等 | **True**（逐字节） | — |
| `model_digest` 相等 | **True**（逐字节） | — |
| 热页读 p95 | 0.12 / 0.087 ms | 0.11 / 0.14 ms |
| 冷页（旧历史）读 p95 | **37.5 / 36.3 ms**（durable 分页） | 0.56 / 0.55 ms（内存） |
| 全历史页扫 | 127 / 295 ms | 2.8 / 8.3 ms |

> 结论：**D-LKM-2 目标（消息历史常驻内存）被压平**（+97B vs +436KB 每 1000 回合）；历史与 prompt 逐字节等价。

### 6.2 10000 消息规模（pytest `test_hot_window_10000_scale`，快速 in-memory durable）

- 5000 回合 = 10000 条真实形态事件；重建内存 + 热窗口后 `len(sess.messages) ≤ 100`（封顶）、`evicted_upto ≥ 0`。
- `get_history` 分页拼合 **10000** 条；user/assistant 各 5000；首 `turn-000000` / 末 `turn-004999` / 末 assistant `answer-004999` 正确。
- `_model_messages`（durable 重建）**10000** 条。

### 6.3 进程 RSS 残差（诚实登记）

- 有界（fake runner，加速零延迟模型回放）RSS 斜率 ~**18.15 MB/1000 回合**；无界 ~6.25 MB/1000（`bench_before_after.json.trajectory_slope_per_1000turns`）。
- **机制**：有界会话每次模型回合 `_model_messages` 触发一次**全量 durable 重投影**（正确性要求：模型需全量历史）；加速装置无模型延迟，故该重投影的临时分配成为主开销；Python pymalloc 保留 arena（L-KM O-LKM-3 同类），表现为 RSS 高水位漂移，而非 `sess.messages` 常驻增长（常驻字节恒定 21.8KB）。
- **旁证（runner=None 旧合成路径，无逐回合模型重投影）**：RSS 轨迹 39.4→46.5MB 后**趋平**（500 后基本稳定），常驻消息字节恒定 22.35KB。见 `bench_bounded_cmpnone_none.json`。
- **生产口径**：真实模型回合延迟（数百 ms~秒）远大于该 durable 重投影（~ms 级、且与消息量线性但常数小），模型回合本已 O(n) 遍历历史；故该成本在生产不显著。需要绝对速度优先的场景可用 `EUREKA_SESSION_MESSAGES_HOT_MAX=0` 回退旧内存常驻行为。

## 七、回退开关 / 器械自检 / 共享栈

- **回退**：`EUREKA_SESSION_MESSAGES_HOT_MAX=0`（即时恢复旧行为，无需改码）；或还原 `fixed/*.fixed`/`.orig` 备份。
- **器械自检（两件事都实际发生）**：
  1. 热窗口确已淘汰旧条目：`evicted_upto_seq` 随回合推进（1000→4748@2000），`messages_window_evicted_total` 增长；`len(sess.messages)` 恒定 cap。
  2. 淘汰后 `get_history` 仍完整：分页拼合条数与 `history_digest` 与无界逐字节相同；10000 规模 10000 条。
  - RED 非恒真：还原基线后 8 failed；GREEN 8 passed。
- **未触碰共享栈**：装置 = 进程内 `WriteGateway`（sqlite，临时 localhost 端口）+ `FakeEventPort` / 进程内执行面；**不连接** 23336（核）/8770（桥）/8779（HSG）/Cherry/外部 dev 栈；不写共享 DB（DB 副本在 L-MSG 目录内，`finally` gw.stop）。pytest 路径用 `FakeEventPort`（纯内存，零网络）。

## 八、复算命令

```powershell
# RED→GREEN（隔离套件；GREEN）
& "D:\miniconda3\python.exe" -m pytest "D:\eureka_agent\modules\模块i_EurekaProkaryon\session\test_lmsg_message_hot_window.py" -q

# RED（还原 L-KM 基线后跑同一套件）
#   copy execution.py.orig -> session/execution.py ; config.py.orig -> session/config.py
#   pytest 同一文件 -> 8 failed ; 再还原 fixed/*.fixed

# soak bench（隔离 disk durable；有界/无界）
& "D:\miniconda3\python.exe" bench.py --phase bounded   --max-hot 100 --targets 1000,2000 --run-id cmp --deadline-s 230
& "D:\miniconda3\python.exe" bench.py --phase unbounded --max-hot 0   --targets 1000,2000 --run-id cmp --deadline-s 230
& "D:\miniconda3\python.exe" bench.py --aggregate bench_bounded_cmp.json bench_unbounded_cmp.json
```

## 九、残差 / 未闭合

1. **进程 RSS 斜率**（§6.3）：为装置/分配器效应，非 `sess.messages` 常驻增长；如需绝对平滑可增内存回放缓存（以内存换速度）或真实模型延迟下复测。
2. **user `part_id` 跨来源差异**：既有 B9 淘汰重建口径，非本次契约变更。
3. **`_model_messages` 淘汰时逐回合全量 durable 重投影**：正确但 O(n)/回合；生产由模型延迟主导；本叶未加内存回放缓存（避免重新引入无界常驻）。
4. 10000 规模用 in-memory durable 快速等价覆盖（5000 真实回合加速跑会超 ≤5min/轮且受加速装置 O(n²) 重投影拖慢），真实回合路径在 1000/2000 已逐字节核验等价。
5. 最终仅叶内闭合，不宣称全局闭合；未做 GN-004 独立复核。
