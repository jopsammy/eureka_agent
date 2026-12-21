# 通道 B / MDLT 判定 · ursl-user-message-undo

> 角色：W4 独立验证叶。判定依据：`AGENTS.md §4.13`、`.opencode/rules/rules-MDLT.md`、`mdlt-machinery` skill（已显式加载）。
> 结论：**BLOCKED(no_recipe)**。未执行任何注入；不以直跑探针冒充证据。

## 一、P0 事实（端口实际 owner，只读探测）

| 目标 | 实测 | 证据 |
|---|---|---|
| Prokaryon 内核 23336 | **live**：`GET /healthz` → 200；`ready=true`，`instance_id=inst-18328`，`role=executor` | owner pid **18328** `python.exe ...\模块i_EurekaProkaryon\session\server.py --host 127.0.0.1 --port 23336 --db ...\data\truth_eureka.db` |
| 23333 | **live**（electron dev），但 `GET /healthz` → **404** | owner pid **34800** `electron.exe ... cherry-studio-v1.9 ... electron.exe .` |
| 桥（U0 HTTP bridge） | **未确证**：无 `bridge_instance.json`；`test_reports/runtime_ports.json` 仅 `{api:23333}`；23333 `/healthz` 404 | 只读端口/文件查询 |
| 资源 | avail ≈ 9485–9745MB（≥6144MB） | `GlobalMemoryStatusEx` / Win32_OperatingSystem |

> 未重启、未起 dev、未触碰共享核/桥。以上仅为只读探测。

## 二、recipe 覆盖判定

- 注册表：`.opencode/skills/mdlt-machinery/references/recipes.yaml`，共 **98** 条 recipe。
- 以 `rewind` / `undo`（含 `user-undo`）/ `撤回` / `truncat` 检索 `recipe_id` + title：**0 命中**。
- 旧 URSL 相关 recipe 面向 **sandbox artifact 腿 undo/recovery**；本能力是「**直接删事件行 + rm_* 截断 + 模型上下文失效 + 撤回后再 append 不冲突**」的新型行为，**旧 recipe 不能覆盖**（与 `tasks.md §3.2` 的“新事物驱动”结论一致）。
- 按 `rules-MDLT §四`：缺 manifest / 未知 recipe / 无 recipe ⇒ **BLOCKED**，不得以 `off` 或探针 rc 规避。

## 三、判定值

```text
通道 B = BLOCKED(no_recipe)
```

- 不是 `FAIL`（未进入被测路径，不得写成产品红）。
- 不是 `PASS`（无 recipe / manifest；且桥 liveness 未在 P0 确证）。
- 不是 `UNDECIDABLE`（原因是明确的前置缺失：无 recipe）。

## 四、要跑通通道 B 的前置（移交）

1. 新事物驱动：先新增一条 recipe（建议 id 如 `ursl_user_message_rewind`）+ `references/manifests/<recipe_id>.md`（P0–P3 三件套、逐环判据、证据契约）。
2. P0 须先确证**桥 base URL 与 `/healthz`**（当前 23333 `/healthz` 404；23336 是内核而非桥）。
3. 注入链需覆盖：真实发送消息 → UI 撤销 → confirm → 内核 rewind → 读回 DOM/DB/模型上下文/收据四环。
4. 正式执行仍须经 `test_reports/_harness/test_entry_adapter.py`（`--mdlt-gate hard --recipe ...`），不得直跑探针。
