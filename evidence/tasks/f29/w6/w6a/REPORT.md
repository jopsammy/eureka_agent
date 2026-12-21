# W6-A 工程仓穿透（触核）· 交付报告

> 归属：f29 追加波 W6-A（FC11）。人类已批准本波触核。
> 召回：G0-zero-mask-meta-discipline-ritual（Zero/lelouch）逐节点召回。
> 边界：只做 W6-A；不碰 W6-B/C、public/、.trae/rules/、AGENTS.md、current-note.md；不改 f29 四锚。

## 一、结论

`session.accessible_paths[0]` → Cherry workdir → `location.directory` → 核 `SessionState.repo_root` → `prompt_assembly` 双根 / `builtin_tools` 会话根 / `task` 子会话同仓，全链路已打通。
**不传 location 时逐字旧行为**（repo_root=""、规则/技能仍从应用根装配）。

## 二、改动清单（add-only）

| 层 | 文件 | 关键改动 |
|---|---|---|
| Cherry | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` | `:1366` `workdir = session.accessible_paths[0] || EUREKA_PROJECT_ROOT`；`:1416` `runBeforeFirstPrompt({root: workdir})` |
| U0 桥 | `modules/模块0_核适配层/u0_http_bridge.py` | `_handle_create_session` 读取并透传 `body.location` |
| U0 适配 | `modules/模块0_核适配层/u0_kernel_adapter.py` | `create_session(..., location=None)`；location.directory 非空 str 时注入 payload（复用路径不变） |
| 核 | `modules/模块i_EurekaProkaryon/session/execution.py` | `SessionState.repo_root`；`create_session` 解析 location.directory→metadata.workspace_root 并校验绝对+存在（非法 400）；出生 `created_data.workspace_root` + `_PUBLIC_METADATA_KEYS`；`_rebuild_readonly`/`adopt_session` 恢复；`_run_turn_model` 包装 set/reset `CURRENT_REPO_ROOT` |
| 核 | `modules/模块i_EurekaProkaryon/session/prompt_assembly.py` | `_workspace_root`；rules/skills 相对 workspace，治理人设/segment 相对 app 且 workspace 缺失回退 app；指纹纳入 workspace_root |
| 核 | `modules/模块i_EurekaProkaryon/session/builtin_tools.py` | `CURRENT_REPO_ROOT` contextvar；`_repo_root_path` 优先读它；`task` 子会话带 location.directory + metadata.workspace_root |

新增测试：
- `modules/模块i_EurekaProkaryon/session/test_w6a_repo_root.py`（11 用例）
- `modules/模块0_核适配层/test_w6a_location_passthrough.py`（6 用例）

## 三、验证（W6-A 负责人独立复跑，不采信自述）

| 套件 | 结果 | 证据 |
|---|---|---|
| 核新测 + kernel_rules_skills + prompt_assembly_cache + compat_opencode | **49 passed** | `verify/kernel_subset.txt` |
| U0 新测 | **6 passed** | `verify/u0_new.txt` |
| U0 路由映射回归（blackbox 路由表 + f26/f28 路由） | **12 passed** | `verify/u0_bridge_regression.txt` |
| 核 RED（实现前） | 12 failed（真实失败，含 AttributeError/KeyError/AssertionError） | `kernel/red_w6a_repo_root.txt` |
| 核 GREEN | 11 passed | `kernel/green_w6a_repo_root.txt` |
| U0 RED / GREEN | 5 failed 1 passed → 6 passed | `u0/red_pre_impl.txt` / `u0/green_post_impl.txt` |
| Cherry | 语法转译 SYNTAX_OK + saveAllOrder 定向单测 2 passed | `cherry/` |

## 四、残余 / 环境态

1. `test_u0_blackbox.py` 10 条失败：全部为 `/api/blackbox/*` 端点 503（madoka off / bridge not-ready 环境态），**不触达 `POST /api/session`**，与本改动无因果；非产品红。
2. Cherry 完整 typecheck **BLOCKED**（跨包 tsgo + web/node 双工程 >5min，node 直调受安全层约束）——未硬跑，交 W6-D 双通道兜底；已做语法转译 + 定向单测。
3. 真实 dev 会话级 system 文本对账属 W6-D（MDLT），本包只保证代码级透传与单测。

## 五、回退点

- Cherry：两行改回 `EUREKA_PROJECT_ROOT`。
- U0：删除 adapter location 注入块、还原 bridge 传参（新测试独立删除即回退）。
- 核：三文件均 add-only / 双根回退；`CURRENT_REPO_ROOT` 未设置时逐字旧行为，可单文件回退。

## 六、task_id 台账（逐字）

| 支线 | subagent_type | actual_agent_id（task_id） |
|---|---|---|
| A 核 python | general | `ses_dcaca0772ffeI3rUKaJ8OwMURG` |
| B U0 桥 | general | `ses_dcac9e409ffeYJTdiJDPLlfJGt` |
| C cherry 主进程 | general | `ses_dcac9e1ddffeeS2Gq4dFUlLOPx` |

第二落点：本报告 + 各支线 `test_reports/f29/w6/w6a/{kernel,u0,cherry}/`。

---

## 七、W6-A2 追加：同一核会话内逐轮切根（2026-12-02）

### 7.1 结论
`prompt` 级 `location.directory`（或 `workspace_root`）可在同一核会话内更新 `SessionState.repo_root`；下一轮 `_run_turn_model` 在 turn 开始时读 `sess.repo_root`，故 system 装配（prompt_assembly）与工具根（CURRENT_REPO_ROOT）自动用新仓。不传时逐字旧行为。

### 7.2 改动（add-only）
| 层 | 文件 | 关键改动 |
|---|---|---|
| Cherry | `EurekaAgentService.ts` | `sendKernelPrompt(..., workdir?)`，非空时 payload 带 `location.directory`；调用点 `:1421` 传当前 `workdir` |
| U0 桥 | `u0_http_bridge.py` | `_handle_send_prompt` 读 `body.location` 并透传给 `send_prompt` / `_send_prompt_with_attachments`；后者新增 `location` 参数同口径注入 |
| U0 适配 | `u0_kernel_adapter.py` | `send_prompt(..., location=None)`，非空 directory 注入 payload |
| 核 | `execution.py` | `prompt` 解析 `location.directory`→`workspace_root`，校验绝对+存在（非法 400 field 精确），在 `sess.lock` 顶部更新 `repo_root` + `metadata.workspace_root`（先于幂等检查） |
| 核 | `http_api.py` | **集成复核发现并补齐**：`_opencode_prompt_payload` 原丢弃 location/workspace_root → add-only 原样透传（否则 U0 走 prompt_async 的生产路径到不了 `execution.prompt`） |

新增测试：`test_w6a2_prompt_root_update.py`（7）、`test_w6a2_prompt_async_location.py`（6，核 http_api）、`test_w6a2_prompt_location.py`（8，U0）。

### 7.3 验证（负责人独立复跑）
| 套件 | 结果 | 证据 |
|---|---|---|
| 核 A2 全量（http_api 6 + 根更新 7 + W6-A repo_root 11 + compat + kernel_rules + prompt_cache） | **62 passed** | `verify/a2_kernel_full.txt` |
| U0（A2 8 + W6-A 6） | **14 passed** | `verify/a2_u0_full.txt` |
| 核 RED / GREEN（根更新） | 6 failed/1 passed → 7 passed | `kernel/a2_red_prompt_root.txt` / `a2_green_prompt_root.txt` |
| 核 RED / GREEN（http_api 透传） | 4 failed/2 passed → 6 passed | `kernel/a2_red_httpprompt.txt` / `a2_green_httpprompt.txt` |
| U0 RED / GREEN | 5 failed/3 passed → 8 passed | `u0/a2_red_pytest.txt` / `a2_green_pytest.txt` |
| Cherry | 语法转译 PASS + saveAllOrder 2 passed | `cherry/a2_evidence.md` |

### 7.4 残余 / 回退
- 残余：Cherry 完整 typecheck 仍 **BLOCKED**（跨包 >5min，交完整通道/W6-D）；A2 未做真实 dev 会话切仓 MDLT（属 W6-D）。
- 回退：各支线 add-only；删除新增段/测试即逐字回旧行为（不传 location 路径本就未变）。

### 7.5 task_id 台账（A2，逐字）
| 支线 | subagent_type | actual_agent_id（task_id） |
|---|---|---|
| K 核（含 http_api 补齐，同会话续接） | general | `ses_dcabf2a66ffejmSies2K0lJYNe` |
| U U0 桥 | general | `ses_dcabf0af7ffe0UrDCZoA4YMgL2` |
| C cherry | general | `ses_dcabf0ab3ffeuc2mcsQFa4ucBF` |

---

## 八、W6-A3 追加：治理人设/缺省档位段 app-first 收紧（安全，2026-12-02）

### 8.1 问题与结论
W6-D 独立验证发现：`_resolve_with_fallback` 为 **workspace-first**，工程仓可在同名 `modules/模块3/.../Geass_prompt.md` / `active.md` 遮蔽治理正本（`_GOVERNANCE_PROMPTS` / 缺省档位段）。已 add-only 收紧为 **app-first**：应用正本优先，工程仓仅作回退（保留测试/特殊场景覆盖能力）。

### 8.2 改动（仅 `prompt_assembly.py` + 测试）
- 新增 `_resolve_app_first(raw, app_root, workspace_root)`：绝对路径原样；先 `app_root/rel`（存在即用），否则回退 `workspace_root/rel`。
- `_agent_prompt_path` 的 `_GOVERNANCE_PROMPTS` 分支改用 `_resolve_app_first`。
- `_segment_path`：显式 `prompt_segment_path` / env 保持 workspace-first（原语义）；回退到缺省 `_DEFAULT_SEGMENT_PATH` 时改用 `_resolve_app_first`。
- `.eureka/rules` / `.eureka/skills` / `instructions_globs` 仍 workspace-first（来自工程仓，未改）。
- `_fingerprint` 经上述两函数自然反映新解析（缓存仍正确失效）。

新增测试 `test_w6a3_governance_app_first.py`（5）：治理人设 app 优先 / app 缺失回退 workspace / 缺省段 app 优先 / 缺省段回退 workspace / 显式段保持 workspace-first。

### 8.3 验证（负责人独立复跑）
| 套件 | 结果 | 证据 |
|---|---|---|
| A3 新测 + prompt_assembly_cache + W6-A(repo_root/w6a2/kernel_rules) | **42 passed** | `verify/a3_verify_full.txt` |
| RED / GREEN | 2 failed/3 passed → 5 passed | `verify/a3_red_pytest.txt` / `a3_green_pytest.txt` |

### 8.4 残余 / 回退
- 残余：`GN-004`（`.trae/documents/AC核文件/words.md`）/ `Homura` 同属 app-first 分支，本测以 Geass 代表机制，未逐族单测（同源、非阻断）。
- 回退：治理分支与缺省段分别换回 `_resolve_with_fallback` 即恢复旧行为；显式段语义本就未变。

### 8.5 task_id（逐字）
| 支线 | subagent_type | actual_agent_id（task_id） |
|---|---|---|
| A3 叶 | general | `ses_dcaa95d4bffeCx7nf4gpbBo5RV` |
