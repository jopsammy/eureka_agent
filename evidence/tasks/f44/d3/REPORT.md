# f44-runtime-bundle / **F44-D3 全隔离私有核验证：per-session 工程仓 + .eureka/rules A→B 热加载**

> **角色**：F44-D3 独立验证者（非实现者）。**证据落点**：`test_reports/f44/d3/**`（run 唯一目录，不覆盖 D/D2）。
> **装置**：**全隔离私有核**（in-tree `e2e_harness`：真 `WriteGateway` + exec `RouterService` + **1 个真进程 shard worker**，随机端口、own truth DB、own fake 上游）。**未连/未重启共享核 23336(pid 25248) / 共享桥 8770(pid 26840) / 人类 Cherry 23333**。
> **G0 召回（逐节点）**：N0 读 prompt_assembly/model_runner/execution → N1 复用 e2e_harness+FakeOpenAIServer → N2 起私有核 → N3 per-session 根/T1 → N4 改盘 A→B/T2 → N5 切仓 B/T3 → N6 红先证 → N7 收口/清理，均显式召回 skill `G0-zero-mask-meta-discipline-ritual`（别名 Zero / lelouch）；保留 §末召回块。
> **task_id**：本会话未下拉子代理 → **无自产 task_id；父侧拉起 ID 本侧不可见 → 缺失/当前不可判定**（不伪造）。
> **环境**：Windows x64；私有核随机空闲端口；单次 ~1.5s（≪5min）；无可见窗口（`e2e_harness.NO_WINDOW`）。

---

## 0. 一句话结论

**热加载 live 由 D2 的 UNDECIDABLE 升为 PASS。** 在**全隔离私有核（当前新代码）**上，模型请求 system 实测：**T1 含 `W6D-MARKER-HOT-A` → 改盘（同仓 `.eureka/rules/rules-0.md` A→B，mtime_ns 变）→ T2 含 `W6D-MARKER-HOT-B`（不含 A）→ 同会话切 `location.directory=B` → T3 含 `W6D-MARKER-HOT-BREPO`**；红先证：**不传 location 的新会话 system 用应用根、三标记全无**。→ **热加载 live = PASS；FC6 可升 PASS**（FC1/2/3/4/5 已在 D/D2 PASS）。**D2 的 UNDECIDABLE 确系「D2 用的共享核未按临时仓工程根装配/无法注入」的装置边界，不是产品红。**

### 四值总表

| 项 | 四值 | 证据 |
|---|---|---|
| 1. per-session 根（create location=A） | **PASS** | create 201；`GET /session/:id` → `metadata.workspace_root=D3\tmp\a`；`session.created` 事件 `data.workspace_root=A`（顶层 `workspace_root` 字段为 null，读面在 metadata/事件，已记录） |
| 2. 第 1 轮 system 含 HOT-A | **PASS** | 模型请求 system：`Instructions from: ...\tmp\a\.eureka\rules\rules-0.md ... RULE: W6D-MARKER-HOT-A-f768633e`；不含 B/BREPO |
| 3. 改盘 A→B → 第 2 轮 system 含 HOT-B | **PASS（热加载）** | 同会话同文件改写后 mtime_ns `1796205525404817100→1796205526107186200`（size 同 67）；T2 system `...RULE: W6D-MARKER-HOT-B-f768633e`，不含 A |
| 4. 同会话切仓 B → 第 3 轮 system 含 B 仓标记 | **PASS（逐轮切根）** | T3 system `Instructions from: ...\tmp\b\.eureka\rules\rules-0.md ... RULE: W6D-MARKER-HOT-BREPO-f768633e` |
| 5. 红先证（不传 location → 用主仓） | **PASS** | 新会话无 location → system 来自应用根 `.eureka/rules`，A/B/BREPO 三标记**全无** |
| **热加载 live** | **PASS** | 2/3/4/5 全成立；会话 id 不变、消息序列连续 |
| **FC6 综合** | **PASS（可升）** | 见 §6 |

---

## 1. 装置与真实代码路径（不是模拟）

- 复用 in-tree 测试装配 `modules/模块i_EurekaProkaryon/session/e2e_harness.py`：`start_gateway`（真 `WriteGateway`）+ `start_exec`（真 `RouterService` + `Pool(manage_processes=True, shards=1)` → **真进程 `aep.shard_worker`**）→ 随机空闲端口 `127.0.0.1:<随机>`；own truth DB（临时）。这是 `server.py` 同款执行面组件，只是不占共享 23336。
- 模型上游：`arms/fake_openai_server.py` `FakeOpenAIServer(mode="ok")`（随机端口、进程内），**记录每个模型请求的 `messages`**；shard worker 经 `FIELDS`（`F701_MODEL_BASE=...`、`DEEPSEEK_API_KEY=fake-key`、`EUREKA_MODEL_RUNNER=active`）调用它 → 我们**直接抓取 system 原文**（不依赖模型服从）。
- 应用根：`EUREKA_REPO_ROOT=D:\eureka_agent`（供治理人设/segment/skill 索引与规则回退）；**会话 `location.directory` 指向临时仓 A/B —— 这正是 W6-A2 的 per-session 根语义**。
- 真实代码链（已读）：`prompt_assembly.py:56-61` `_workspace_root(sess)=sess.repo_root or app_root`；`:172-178` 读 `workspace_root/.eureka/rules/*.md`；`:231-251` 指纹含文件 `mtime_ns+size`（缓存失效即重读）；`execution.py:1164-1186` prompt 带 `location` 逐轮设 `sess.repo_root`；`:1762` `system_text=build_system_text(sess, config)`。

---

## 2. 逐项实测（`hotreload_result.json`）

非过 hash、非子串误判——下面为 system 原文摘录（同一 `nonce=f768633e`）：

- **T1（create location=A；turn1 `ping one`）** `model_calls=1` terminal=true
  ```
  Instructions from: D:\eureka_agent\test_reports\f44\d3\tmp\a\.eureka\rules\rules-0.md
  # rules-0 (d3 hotreload probe)
  RULE: W6D-MARKER-HOT-A-f768633e
  ```
  `has_A=true, has_B=false, has_BREPO=false`
- **T2（改写 A 仓同一文件 A→B；turn2 `ping two`，**同会话**）** `model_calls=1` terminal=true
  ```
  Instructions from: D:\eureka_agent\test_reports\f44\d3\tmp\a\.eureka\rules\rules-0.md
  RULE: W6D-MARKER-HOT-B-f768633e
  ```
  `has_B=true, has_A=false` ← **热加载成立**（同路径，内容+mtime 变，缓存重算）
- **T3（同会话 prompt 带 location.directory=B；turn3 `ping three`）** `model_calls=1` terminal=true
  ```
  Instructions from: D:\eureka_agent\test_reports\f44\d3\tmp\b\.eureka\rules\rules-0.md
  RULE: W6D-MARKER-HOT-BREPO-f768633e
  ```
  `has_BREPO=true, has_A=false, has_B=false` ← **逐轮切根成立**
- **RED（新会话不传 location；turn `ping red`）** `model_calls=1` terminal=true
  system 来自应用根 `D:\eureka_agent\.eureka\rules\*`；`has_A=false, has_B=false, has_BREPO=false` ← **临时标记出现确实依赖 location/per-session 根**

`same_session_id_kept=true`（T1/T2/T3 同一 `session_id`）。

---

## 3. per-session 根读面（读面记录）

- `POST /session {agent, model, location.directory=A}` → **201**。
- **顶层** `workspace_root` 字段为 `null`（create 响应被 `_project_created_session` 投影，未提升到顶层）。
- **实际读面**（`GET /session/:id`）：
  - `metadata.workspace_root = D:\eureka_agent\test_reports\f44\d3\tmp\a` ✔
  - `session.created` 事件 `data.workspace_root = 同上` ✔
- 结论：per-session 根**可读**（在 `metadata.workspace_root` 与 `session.created` 事件），非顶层字段；行为已被 T1 system 原文二次坐实（模型真收到 A 仓 rules）。证据 `d3/readface_result.json`。

---

## 4. 根因：D2 为何 UNDECIDABLE（现已解释）

D2 用 **shallow attach 到共享核 23336**；共享核进程的工程根在启动时固定（D2 测到模型仍检索主仓 `D:\eureka_agent\start_dev.py`）。shallow 实例**无法注入临时仓工程根**，且按纪律**不得重启共享核** → D2 无法按临时仓复测。
D3 用**全隔离私有核 + 当前新代码**（`prompt_assembly` 读 `sess.repo_root`）→ per-session 根与 A→B 热加载均实测成立。**故 D2 的 UNDECIDABLE 是装置边界，不是产品缺陷。**

---

## 5. 清理与资源纪律

- 私有核/网关/fake/shard 由 in-tree harness 启动；`stop_exec` + `gateway.stop` + `fake.stop` 关闭；own 临时 DB 删除。
- **发现并清理自己的残留**：`e2e_harness.stop_exec`（`e2e_harness.py:95-117`）**未 `pool.stop()`**，会遗留 `aep.shard_worker` 进程。按「自起 PID / 死父 + 近期创建」精确清理本轮遗留 shard（`pid 27924`，17:56 创建、父已死）；**按父进程存活区分，未误杀共享核 25248 的 shard（ppid=25248 alive，保留）与其他他路进程**。清理后复查：近 20min 无孤儿、无本 harness 进程。
- 共享核 23336 → pid **25248**（未变）；共享桥 8770 → pid **26840**（未变）；未触人类 Cherry 23333。

> 工具观察（非 f44）：`e2e_harness.stop_exec` 缺 `pool.stop()` → shard 泄漏；建议测试装配补 `pool.stop()`（`e2e_harness.py:95-117`）。本报告已按 PID 精确清理自起残留。

---

## 6. FC6 判定

| 子项 | 四值 | 来源 |
|---|---|---|
| FC1 本地模型运行时 | PASS | D（通道A 49 + live CPU/Vulkan + 端点） |
| FC2 降级默认与横幅 | PASS | D（live 双态） |
| FC3 降级工具审计 | PASS | D2（真 eureka 回合 tool-call/result + 失败不阻断 + degraded=true） |
| FC4 三层根/Resolver | PASS | D（18 + 红先证） |
| FC5 技能一般化 | PASS | D（22/22 + 独立 RED） |
| **热加载 live（per-session 根 + A→B）** | **PASS** | **D3（本报告）** |
| f29 W6 回归（39/39，D） | PASS | D |

→ **FC6 = PASS（可升）**；**f44 程序级可闭合**（残余仅打包 E defer / benchmark 目标机真机数据 / 字面 UI `/agents` 点击入口未驱动 / 共享核工程根固定属既有语义）。**不伪造；以上均为独立实测。**

---

## 7. 复算命令（全隔离，不碰共享面）

```powershell
$env:PYTHONIOENCODING='utf-8'
$env:PYTHONPATH='D:\eureka_agent\modules'
# 热加载主验证（own gateway+exec+1 shard+fake upstream；随机端口；own DB；~2s）
python -u D:\eureka_agent\test_reports\f44\d3\run_hotreload.py
#   → hotreload_result.json  verdict：t1 A / t2 B / t3 BREPO / red none
# per-session 根读面
python -u D:\eureka_agent\test_reports\f44\d3\probe_readface.py
```

### 证据文件（`test_reports/f44/d3/`）
- `hotreload_result.json`（T1/T2/T3/RED 各 system 摘录、marks、fileA mtime 前后、verdict）
- `result_summary.txt`（system 原文摘录）、`run_hotreload.out.txt`
- `readface_result.json` / `probe_readface.out.txt`（metadata.workspace_root + session.created）
- `tmp/a/.eureka/rules/rules-0.md`（现为 HOT-B，非机密）、`tmp/b/...`（HOT-BREPO）

---

## 8. 给主线程一句话

**FC6 可升 PASS**（热加载 live 已全隔离私有核实测通过：per-session 根=A、改盘 A→B 热重载、同会话切仓 B、红先证不传 location 用主仓）。D2 的 UNDECIDABLE 系共享核装置边界，非产品红；**无需产品修复**。唯一非阻断工具观察：`e2e_harness.stop_exec` 未 `pool.stop()`（`e2e_harness.py:95-117`）致测试 shard 泄漏，已自 PID 清理。

---

## 9. 逐节点召回块（向下传递，逐字保留）

> 每次委派 / 每个节点 / 每个检查点必须显式召回：
> - skill 名：`G0-zero-mask-meta-discipline-ritual`
> - 别名：Zero / lelouch
> - 要求：每个节点显式召回；继续向下传递本召回块；未含本召回块的委派无效、不得派发。
>
> 本节点（F44-D3）已逐节点召回；被下游读取/续接时须继续召回。
