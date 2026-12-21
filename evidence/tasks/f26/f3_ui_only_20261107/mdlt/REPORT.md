# F3-A MDLT 报告（self-iteration suffix 0 / offset 20000）

> 执行叶：general（F3-A MDLT）。日期：2026-11-07。
> 委派契约：只写 `test_reports/f26/f3_ui_only_20261107/mdlt/**` + dev 实例数据；不碰源码 / `public/` / 共享核 4096 / 共享桥 8770。
> 结论：**MDLT = BLOCKED（前置门 5：令牌文件缺失）**。BLOCKED 的直接原因是产品级 P0 缺陷（非环境问题），已落证据并返回闸门包。

---

## 一、结论速览（四值）

| 用例 | 四值 | 依据 |
|---|---|---|
| 前置门（资源/端口/共享 owner/token） | **BLOCKED** | token 文件缺失；其余前置项 PASS |
| B1 UI 切换 + 审计 | **FAIL（产品红）** | UI 点击 sage→command **无档位变化、审计 0 行**（b0 live 证据） |
| B2 疯狂档自动批准 | **BLOCKED** | 无法进入 madness（同一 token 缺陷）；另有静态阻断：`governance_submit` 硬编码 8770 |
| B3 切回人类裁决 | **BLOCKED** | 前置门 BLOCKED，UI 切回 sage 不可执行（默认档恰为常规档，HTTP 人裁决路径留待修复后复测） |
| B4 非 UI 拒绝 | **FAIL（产品红）** | 无令牌→403 PASS；**错令牌→500（期望 403）FAIL**；模式/审计不变 PASS |
| 红先证（oracle 区分力） | **PASS** | `red_oracle.py`：B4 反事实 200、B3 反事实无卡均触发 AssertionError |
| 清理 | **PASS** | 本实例五口全 FREE；共享 4096/8770/人类 23333 owner 前后不变 |

---

## 二、环境与前置门

- 实例：`self-iteration-20000`（suffix 0，offset 20000，深隔离复用 SI-0 数据）。
- 端口：vite **25173** / cdp **29333** / api **43333** / kernel **24096** / bridge **28770**（领用前全 FREE）。
- 共享面（只读 attach，未重启）：核 4096(pid 3300) / 桥 8770(pid 11180) / 人类 Cherry 23333(pid 16492)。
- 启动：`start_dev.py --self-iteration --no-kill`，16.2s 端口全链路就绪；`window.api.kernel.ensureReady()` 拉起 SI 核 24096（health 200）。
- 审计路径：`EUREKA_MODE_AUDIT_PATH` 覆盖到 `mdlt/audit/mode_switch.jsonl`（二选一已说明）；默认 `.eureka/config/` 目录可写性经 `os.access` 验证为 true（未写入默认路径）。
- 前置门结果：
  - 资源 avail ≥ 6144MB（启动后 6775MB）✔
  - 端口全 FREE ✔
  - 共享 owner 前后不变 ✔
  - kernel health 200 / eureka `madokaEnabled=true` / `#/agents` / textarea>0 / provider+apiKey ✔
  - **令牌文件 `modules/模块0_核适配层/data/logs/bridge_mode_token` 缺失 ✘ → BLOCKED**

证据：`preflight_pre.json`、`launch.json`、`preflight_post.json`、`si_launcher_stdout.log`、`evidence/bridge_instance.json`。

---

## 三、根因（P0）：令牌持久化在 Windows 上失败

### 现象（live 实证）

1. 目录里只有临时文件 `bridge_mode_token.tmp.26112`，**没有** `bridge_mode_token`。
2. 临时文件 ACL = `<域>\\jopsa:(R)`（仅读；`icacls /inheritance:r /grant:r "<user>":R`）。
3. 无令牌 POST → **403**（正确）；**错令牌 POST → 500**，错误体：
   `PermissionError [Errno 13] Permission denied: '...\\bridge_mode_token.tmp.26112'`。
4. UI 点击档位切换 → 档位保持 `sage`、审计 0 行（主进程读不到令牌 → 失败关闭）。

### 代码定位

- `modules/模块0_核适配层/u0_mode_control.py`
  - `_persist_token()`（L103–110）：先 `_restrict_permissions(tmp)`，再 `os.replace(tmp, target)`。
  - `_restrict_permissions()`（L81–100）：`icacls <tmp> /inheritance:r /grant:r "<user>":R`。
- `modules/模块0_核适配层/u0_http_bridge.py`
  - 启动 seed `_mode_control.ensure_token()`（L5395 / L5591）捕获 `OSError` 仅告警。
  - `verify_token()` 的 `ensure_token()` 在 try 之外 → 错令牌路径异常上抛 → HTTP 500。

### 为什么通道 A 全绿、live 红

- 通道 A 单测把 token 路径放 `%TEMP%`；`%TEMP%` 对当前用户通常授 Full（含 `FILE_DELETE_CHILD`），故 `os.replace` 成功。
- live 路径父目录 `modules/模块0_核适配层/data/logs` ACL 为 `Authenticated Users:(M)`（Modify，含 DELETE 但**不含 FILE_DELETE_CHILD**）；临时文件被收紧为 `(R)` 后，`os.replace` 既无源文件 DELETE、也无父目录 FILE_DELETE_CHILD → `WinError 5`。
- 这是典型的「判据在受控环境绿、真实路径红」；MDLT 正好捕获。

---

## 四、B1–B4 逐条证据

### B4（product-as-is，`evidence/b0_token_persist.json`）

| 子项 | 期望 | 实测 | 判定 |
|---|---|---|---|
| 无令牌 POST | 403 | 403（`ModeControlForbidden`） | PASS |
| 错令牌 POST | 403 | **500（PermissionError）** | **FAIL** |
| 拒绝后档位不变 | 不变 | 常规档不变 | PASS |
| 拒绝后审计不增 | 0 行 | 0 行 | PASS |

### B1（product-as-is，同上）

- 点击 `[data-eureka-mode-tool]` → `tier_before=sage`，6s 后 `tier_after=sage`，审计仍 0 行。**FAIL**。
- 说明：在 token 缺陷修复前，UI 唯一通道整体不可用。

### B2 / B3

- **B2**：无法进入 madness（mode 切换被同一缺陷阻断）→ BLOCKED。另有独立静态阻断（见 §五 闸门 2）。
- **B3**：前置门 BLOCKED；UI 切回 sage 不可执行。默认档为常规档（等价 sage），HTTP 治理上交不经令牌门，故 `awaiting_human + question_card` 路径可在修复令牌缺陷后直接复测。

### 红先证（`evidence/red_oracle.json`，适配器 PASS）

- `oracle_b4(200,...) == False` → 反事实断言 `assert True` 抛 `AssertionError`（RED_OK）。
- `oracle_b3(False,'awaiting_human',False) == False` → 抛 `AssertionError`（RED_OK）。
- 正向：`oracle_b4(403,...)=True`、`oracle_b3(True,...)=True`。

### 器械自检（部分；preflight BLOCKED 后未执行 reload/注入）

- CDP target 命中、DOM `[data-eureka-mode-tool]` 命中 >0、textarea>0（`preflight_post.json`）。
- 端口 owner 与实际进程一致（vite node 5792 / electron 34164 / bridge 26112 / SI kernel 10036）；IPv4/IPv6 去重。
- reload `timeOriginChanged` 与「注入内容核侧可检索」因用例未执行，标 **N/A (BLOCKED)**，不冒充绿。

---

## 五、闸门包（需人类授权；本轮未改源码）

### 闸门 1（P0）：令牌持久化 ACL 时序错误

- 文件：`modules/模块0_核适配层/u0_mode_control.py`（`_persist_token` / `_restrict_permissions`）、`u0_http_bridge.py`（seed 与 verify 错误映射）。
- 建议修复（择一，需授权）：
  1. **最小修**：`_persist_token` 改为「写 tmp → `os.replace` → 对 **最终 target** 收紧权限」；不要在 replace 前收紧 tmp。
  2. 若必须保留 tmp 收紧：先 `grant:r "<user>":(R,W,D)`（rename 需 DELETE），replace 后再收紧为 `(R)`。
  3. 防御：`verify_token` 捕获 `OSError` → 返回 False（403），不得泄漏 500；启动 seed 失败应 ERROR 级（或保留进程内 token 供恒定时间比较）。
- 复现：`mdlt/evidence/b0_token_persist.json` + `evidence/adapter_b0/**`。

### 闸门 2（P1）：`governance_submit` 工具硬编码共享桥 8770

- 文件：`.opencode/tool/governance_submit.ts:109` — `fetch("http://127.0.0.1:8770/api/governance/submit")`。
- 影响：SI 实例桥为 28770；eureka agent 调用该工具会打到**共享桥 8770**（错误档位运行时 + 跨实例污染），B2「真实 agent 提示词注入 → governance_submit」在 SI 隔离下不可成立。
- 建议：改为 `process.env.EUREKA_BRIDGE_BASE_URL || "http://127.0.0.1:8770"`；或由 kernel 注入实例桥 URL。需授权（工具文件不在本轮写面）。
- 本轮未触发该工具（避免污染共享桥）。

### 残余（未执行，如实登记）

- contract（Geass）真实写 `public/` live 验证：**未执行**（本轮无 public/ 授权）。
- 共享核 4096 / 共享桥 8770：**未重启、未停止、未替换**（正确）。
- B2/B3 live 用例：**未执行**（前置门 BLOCKED）；修复闸门 1 后可直接复测（B3 HTTP 路径无需令牌）。
- 默认审计路径：未写入（使用 `EUREKA_MODE_AUDIT_PATH` 覆盖）；默认目录可写性已用 `os.access` 验证。

---

## 六、清理

- 按自起 `start_dev` PID 树 `taskkill /PID 30952 /T /F`；另按本实例端口 owner 精确补刀 26112/34164/10036/5792（均在树内，未按名）。
- 五口 25173/29333/43333/24096/28770 **全 FREE**。
- 共享核 4096(pid 3300) / 共享桥 8770(pid 11180) / 人类 Cherry 23333(pid 16492) owner **前后不变**。
- avail 6991 → 8985MB；`cleanup.json` verdict=PASS。

---

## 七、证据索引

| 证据 | 路径 |
|---|---|
| 前置门（前/后） | `preflight_pre.json` / `preflight_post.json` |
| 启动 + owner | `launch.json` / `si_launcher_stdout.log` / `evidence/bridge_instance.json` |
| B0/B4/B1 product-as-is | `evidence/b0_token_persist.json` / `evidence/adapter_b0/**` |
| 红先证 | `evidence/red_oracle.json` / `evidence/adapter_red_oracle/**` |
| 清理 | `cleanup.json` |
| OFFSET 登记 | `test_reports/instances/OFFSET_REGISTRY.md`（领用 + 释放两行） |

---

## 八、下一跳（建议）

1. 人类授权修复闸门 1（令牌 ACL 时序）+ 闸门 2（governance_submit 桥 URL 环境化）。
2. 修复后复跑本 MDLT：B1（UI 三档循环 + 审计 3 行）、B4（无/错令牌均 403）、B2（madness + anchor 自动批准 + Homura 派发）、B3（sage + question_card）。
3. 契约写 public 的 Geass live 验证需单独 public/ 授权。
