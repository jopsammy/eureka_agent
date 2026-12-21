# E2-CLEAN-BASELINE（pristine opencode 1.19.0）

> 角色：E2-CLEAN-BASELINE 臂 owner。唯一写面 = `test_reports/f701_eureka_prokaryon/arms/**` 与
> `test_reports/f701_eureka_prokaryon/e2/clean_baseline/**`。
> 本目录不改 `opencode/`、`public/`、`.eureka/`、`.trae/`、`modules/**`。

---

## 1. 为什么必须 pristine

E1 的 baseline 用的是 **dev 树**（`D:\eureka_agent\opencode`）产物：该树 `HEAD=1882c33`，
worktree **dirty=39**（39 条 `git status --porcelain` 行，含 `packages/opencode/src/session/run-state.ts`
等实现改动）。也就是说，E1 baseline 与被测对象共享同一份**未提交、可能带补丁**的源码——
它不能作为 E2 的「未改造对照组」：任何处理臂差异都可能被 dev 树上的未提交改动混淆。

E2 因此改用**预编译 pristine 二进制**：npm 全局安装的 `opencode-ai@1.19.0`
（`C:\Users\jopsa\AppData\Roaming\npm\node_global\node_modules\opencode-ai\bin\opencode.exe`）。
它是发布产物，不是工作树构建结果，与 `D:\eureka_agent\opencode` 无构建/链接关系。

---

## 2. 指纹（实测值）

| 项 | 值 |
|---|---|
| 二进制路径 | `C:\Users\jopsa\AppData\Roaming\npm\node_global\node_modules\opencode-ai\bin\opencode.exe` |
| SHA-256 | `bb731f311416df16691fa16763eb87657c4a5f5f3bcff5202718c416e8f7ab1a` |
| 大小 | `180714888` 字节 |
| mtime | `2026-10-12T15:11:43` |
| `--version` | `1.19.0` |
| npm 包 | `opencode-ai@1.19.0`（`package.json.version`） |
| 硬链接 | ① `...\opencode-ai\node_modules\opencode-windows-x64\bin\opencode.exe` ② `...\opencode-ai\bin\opencode.exe`（**均在 npm 全局树内**） |
| 是否位于 dev 树 | **否**（`is_under(path, D:\eureka_agent\opencode) == false`） |

机读副本：`fingerprint.json`（同目录）。

---

## 3. 与 dev 树的差异（dirty=39 仅 provenance）

| 项 | dev 树 | E2 pristine |
|---|---|---|
| 路径 | `D:\eureka_agent\opencode` | npm 全局 `.../opencode-ai/bin/opencode.exe` |
| HEAD | `1882c33827cf0ce5c948b69ab5a87ed8f6790cf8` | 不适用（发布产物） |
| worktree dirty | **39 行** | 不适用 |
| 已知二进制 | `packages\web\node_modules\.bin\opencode.exe`（15,872 B，sha256 `0ddb4907…c41043`） | 180,714,888 B（sha256 `bb731f31…f7ab1a`） |
| E2 用途 | **仅记录 provenance** | **唯一被启动的二进制** |

**关键口径**：`dev_tree_dirty_lines=39` 与 `dev_tree_head` 只写进 state / 证据，**不参与任何解析或判定**；
E2 的准入判据只有「路径不在 dev 树下 + 版本 == 1.19.0 + 隔离 root 内 auth.json 副本 = 0」。

---

## 4. 如何复算

```powershell
$p = "C:\Users\jopsa\AppData\Roaming\npm\node_global\node_modules\opencode-ai\bin\opencode.exe"
(Get-Item -LiteralPath $p).Length
(Get-Item -LiteralPath $p).LastWriteTime
(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash
& $p --version
fsutil hardlink list $p
git -C D:\eureka_agent\opencode rev-parse HEAD
(git -C D:\eureka_agent\opencode status --porcelain).Count   # 期望 39（provenance only）
```

重跑验证（**唯一测试入口 = F40 适配器**，§4.13）：

```powershell
python test_reports\_harness\test_entry_adapter.py `
  --script test_reports/f701_eureka_prokaryon/arms/clean_baseline_verify.py `
  --case-id e2_clean_baseline --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir test_reports/f701_eureka_prokaryon/e2/clean_baseline/evidence/<run> `
  --json-out test_reports/f701_eureka_prokaryon/e2/clean_baseline/evidence/<run>/summary.json
```

脚本自带代码级墙（整案 100s watchdog / 单步 20s / 消息可见性 8s 重试 / `finally` 按 PID 清理），
并以 `exit 4` 表示 TIMEOUT/UNDECIDABLE（不把超时写成空值或假绿）。

---

## 5. 如何证明「未用 dev 树」

五条互相独立的证据链，任一单独即可排除 dev 树产物：

1. **路径断言**（硬阻断）：`arm_env_clean.resolve_pristine_exe()` 只枚举 npm 全局布局
   （`…/node_modules/opencode-ai/bin/opencode.exe`），命中后立刻 `assert_not_dev_tree_binary()`；
   落在 `D:\eureka_agent\opencode` 下即 `RuntimeError`，**不会 spawn**。
2. **环境变量不被采信**：`F701_OPENCODE_EXE` / `OPENCODE_EXE` 只记录为 `env_override`
   （`env_override_ignored`），即使指向 dev 树也会被 `refused_dev_tree_binary_override` 拒绝。
3. **硬链接全在 npm 树**：`fsutil hardlink list` 的两个链接均在
   `…\npm\node_global\node_modules\…`，无一在 dev 树（`all_outside_dev_tree=true`）。
4. **指纹不可混淆**：dev 树 shim `0ddb4907…`（15,872 B）≠ pristine `bb731f31…`（180,714,888 B）；
   verify 输出的 `binary_sha256` 只会是该 pristine 值。
5. **dirty 仅 provenance**：`dev_tree_dirty_lines=39` 与 `dev_tree_head` 只在 state/证据中出现，
   解析与判定代码不读它们（`arm_env_clean` 中它们仅由 `dev_tree_provenance()` 产出）。

红先证（判据有区分力，非恒真）：把断言对象换成 dev 树 shim 时
`assert_not_dev_tree_binary` 抛 `refused_dev_tree_binary`；`resolve_pristine_exe()` 在
`F701_OPENCODE_EXE=<dev shim>` 下抛 `refused_dev_tree_binary_override`；同时
`is_under(pristine, DEV_TREE)=false` / `is_under(dev_shim, DEV_TREE)=true`。

---

## 6. 验证记录（r1，PASS）

| 项 | 值 |
|---|---|
| 运行 | `run_id=20261111T034600Z_37768`（F40 适配器） |
| status / exit | `PASS` / `0` |
| wall | 脚本 `6.714s`；适配器 `wall_actual=7.322s`（上限 120s） |
| `GET /session` | `200`（`sessions: []`） |
| prompt（fake，1 次） | `202 accepted` → `session_final_state=idle` → `message_count=1` |
| 断言 a 路径不在 dev 树 | **true** |
| 断言 b `version == 1.19.0` | **true**（`actual=1.19.0`） |
| 断言 c 隔离 root `auth.json` 副本数 | **0** |
| 清理 | opencode / fake 两 PID `ok=true`、`alive=false`、3 端口全部 released |
| 真实 API 调用 | **0** 次（本验证全 fake） |

证据目录：`evidence/e2_clean_baseline_r1/`（`summary.json` + 每 case 的
`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` /
`progress.txt` / `resources.json` / `orphans.json`）。
**验收口径：以 `stdout.log` 的单行 JSON（以及 `test_reports/.../runs/<run>/clean_arm_state.json`）为准，
不依赖任何自然语言总结。**

---

## 7. 臂装配说明（`arms/arm_env_clean.py`）

- `start_clean_baseline(run_dir, offset=51, provider="fake"|"real", model="deepseek/deepseek-flash")`
  - **fake**：拉起 `arms/fake_openai_server.py`（确定性 SSE，无密钥零网络）；`model=f701-fake/fake-1`。
  - **real**：`auth.json` 只读内存 → 子进程 env `DEEPSEEK_API_KEY`（**不复制 auth.json**）；
    catalog seed `~/.cache/opencode/models.json` → 隔离 `XDG_CACHE_HOME`；模型固定 `deepseek-flash`。
  - 隔离 XDG：`data/config/state/cache` 全在 `<run_dir>/clean_baseline_root/`；
    `OPENCODE_DISABLE_PROJECT_CONFIG=true`（不继承仓库 `.opencode/**`）。
  - 复用 `mirror.Mirror` + `baseline_adapter.BaselineAdapter`：**canonical API 与 E1 逐字一致**，
    同一探针可直接复用（`POST /session`、`POST /session/{sid}/prompt`、`GET /session/{sid}/state`、
    `GET /session`、`GET /healthz`）。
- state 新增 provenance：`baseline_kind="pristine_opencode_npm"`、`binary_path`、`binary_sha256`、
  `binary_size`、`binary_mtime`、`opencode_version`、`dev_tree_dirty_lines` / `dev_tree_head`
  （provenance only）、`binary_hardlinks`、`dev_tree_binaries_present`。
- `stop(state)`：只按记录 PID（opencode / fake）精确终止，停 adapter + mirror，断言端口释放；
  不按进程名/端口模糊杀。
- 端口：默认 `offset=51` → 全部为随机空闲口（避开共享核 4096 / 桥 8770 / Cherry 23333）。

---

## 8. 三段交接

- **工程过程**：新增 `arms/arm_env_clean.py`（pristine 解析 + 双 provider 装配 + provenance）、
  `arms/clean_baseline_verify.py`（F40 可运行，代码级墙 + 三断言 + 单行 JSON）、
  `e2/clean_baseline/fingerprint.json`、本文件；经 F40 适配器实跑 1 次（r1 PASS）。
- **交接状态**：`已闭合`（pristine 判定链 + r1 证据齐备）；真实 provider 冒烟**未跑**
  （当前验证全 fake；`provider="real"` 通道已实现，`deepseek-flash`，如需连通性冒烟 ≤2 次）。
- **最终结果**：pristine `sha256=bb731f31…f7ab1a` / `version=1.19.0` / `size=180714888` /
  `mtime=2026-10-12T15:11:43`；三断言全 true；真实 API 0 次；wall 6.714s（≤120s）。


---

## 9. 稳定性修复（2026-11-11 续接）

### 9.1 三个失败现象 → 同一根因链

| 现象 | 直接原因 | 根因 |
|---|---|---|
| ake_loop_r2/r3：window_share=None、events_total=0 | opencode 以 ServeError 退出（端口 23382 被占） | r1 的 opencode（PID 27980）**未被清理**，一直 LISTEN 23382 |
| ake_M3：pid_owner_belongs_to_instance 失败 | state.opencode_pid 是已退出的 spawned PID，端口 owner 是他人 | 同上：wait_port+HTTP 探到的是**他人实例**，误判就绪 |
| ake_M4：kill_not_executed: PermissionError [WinError 5] (pid 37428) | 记录的 PID 已退出并被系统回收（该 PID 现属 cherrystudio/bin/bun.exe x -y 12306-mcp） | 同上（PID 复用），不是权限问题 |

**为什么 r1 会泄漏**：
un_case.py 的 inally 调用的是 rm_env.stop(state)，它按
state[kind] == baseline 分派清理分支。clean 臂当时把 kind 写成了 clean_baseline，
落进了 treatment 分支（只清 shard/pool/gateway）→ opencode + fake **一个都没被终止**。

**第二个独立缺陷（r4b FAIL）**：fake provider 原先取 2 chunk × 20ms ≈ 40ms，短于探针
--poll-ms 50，M2LOOP 的 baseline 完成判据（观测到 usy → 回到非 busy）会**整轮错过 busy 窗口**
→ completed_sessions=0、load_not_observed（事件仍在，events_total=235）。已把默认值对齐
rm_env.start_baseline 的 15 chunk × 60ms ≈ 900ms。

### 9.2 代码变更（仅 rms/，未改探针）

1. **kind=baseline**（pristine 身份改由 aseline_kind=pristine_opencode_npm 承载）——
   使 
un_case 的 rm_env.stop / 模型标注 / M4 shim 全部走既有基线语义，并**真正清理**。
2. **启动前端口预检**：候选口有真实 owner（PID>0）或可连通 → 跳过该候选，不再向他人监听口 spawn。
3. **启动后 owner 校验**：要求 spawned 仍存活且端口 owner == spawned；若 owner 是本次 spawn 之后
   才创建的单进程（re-exec 场景）才采用 owner（保留 spawned_pid）；owner 早于 spawn 的**他人实例**
   直接拒绝该候选并换下一个。所有候选失败则 opencode_not_ready + 候选明细，不静默采用。
4. **source_db 延迟确定**：轮询 <root>/data/opencode/opencode.db 出现（≤15s）后才创建 mirror；
   state.source_db_probe 记录落盘证据（目录 + 各 db 文件大小）。
5. **stop()**：先 adapter/mirror，再按 opencode_pid（owner）与 spawned_pid 各自精确 terminate
   （去重），失败写 kill_errors；不用进程名/端口模糊杀；_handles[oc_proc] 在采用 owner 时
   以 _PidHandle(owner) 承载，保证 rm_env.stop 也只杀 owner。
6. **过滤 PID 0**：port_owner_pids 的 netstat 回退会把 TIME_WAIT 报成 pid=0，不再据此判定端口占用。

未变：pristine 路径解析 / 拒 dev 树 / 隔离 XDG / 密钥只读不落盘 / canonical API 与 E1 一致。

### 9.3 复验证据（全部经 F40 适配器，fake，零真实 API）

M2LOOP（--n 20 --steady-ms 5000 --warmup-ms 1000 --drain-ms 8000 --poll-ms 50）连续 3 次：

| run | status | events_total | window_share | completed_sessions_per_s | opencode_pid / spawned / owner | port |
|---|---|---|---|---|---|---|
| loop_x1 | PASS | 246 | 0.410569 | 0.4 | 35124 / 35124 / [35124] | 23382 |
| loop_x2 | PASS | 256 | 0.40625 | 0.8 | 13624 / 13624 / [13624] | 23382 |
| loop_x3 | PASS | 258 | 0.468992 | 0.8 | 36952 / 36952 / [36952] | 23382 |

每次 cleanup: 两个 kill ok=true、live_after 全 false、端口全部 released。

M3（--n-sweep 1,10,20）：**PASS / met**；器械自检全 OK（含

ss_readable_for_all_tree_pids、pid_owner_belongs_to_instance、pid_set_nonempty_and_eq_n_current）。
M4（--n-shards 2 --seed-per-shard 2 --allow-kill --coordination-anchor ...）：**PASS / met**，
ail_closed=true、
ecovery_bounded=true、ffected_sessions=2、
killed_pid_belongs_to_target_object=OK (pid=36020)、共享核 4096 / 桥 8770 / Cherry 23333 未触碰。

clean_baseline_verify.py：**PASS**（run e2_clean_baseline_r2，wall 5.585s，三断言全 true，
真实 API 0 次）。

> 资源说明：本环境 opencode serve（pristine bun 运行时）在 n=20 并发下子进程树 RSS 峰值
> ≈1.0–1.1GB，会触发 F40 默认 1024MB 闸门（BLOCKED(resource_rss_high)，非产品红）。
> 3 次 M2LOOP / M3 / M4 按 AGENTS §4.13「重载测试运行器」例外以
> --rss-limit-mb 1536 --approval-ref E2-CLEAN-BASELINE-continuation:rss1536 运行，
> 期间 vail_mb 始终 ≥11GB。
