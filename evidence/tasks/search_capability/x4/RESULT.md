# X4 桥址多级解析修复（attach_file / governance_submit）

## 缺陷（MDLT S5 真机证据）

全隔离实例（dev-180）：核进程 env 无 `EUREKA_BRIDGE_BASE_URL` / `EUREKA_BRIDGE_PORT`
（`kernel_guardian.PrepareEnv` 剥离），旧 `_resolve_governance_bridge_base` 回落默认
`http://127.0.0.1:8770` → 打到无 `/api/files` 的共享旧构桥 → HTTP 404 →
`attach_file_failed`。本实例新桥 8950 直连 `POST /api/files` 得 200 + `file_id`。
同函数服务的 `governance_submit` 同受影响。

## 实现（`modules/模块i_EurekaProkaryon/session/builtin_tools.py`）

`_resolve_governance_bridge_base_with_source()` 固定顺序，任何一级异常降级到下一级、不抛：

1. `EUREKA_BRIDGE_BASE_URL`（非空）→ 原样（去尾 `/`）。
2. `EUREKA_BRIDGE_PORT`（数字）→ `http://127.0.0.1:<port>`。
3. `EUREKA_RUNTIME_PORTS_FILE`（非空）→ 读 JSON 桥口（兼容 `bridge:<int>` /
   `bridge:{port}` / `ports.bridge:<int>`）。
4. `EUREKA_TRUTH_DB` → 匹配 `instances[\\/]dev-(\d+)`（或 `instances[\\/]([^\\/]+)`）
   得实例目录/N；在实例目录、父目录、祖父目录按序找 `runtime_ports_dev-<N>.json`
   （非数字 tag 用 `runtime_ports_<tag>.json`），再在实例/父目录找通用
   `runtime_ports.json`；有 N 无文件 → `8770 + N`（`source="derived"`）。
5. 默认 `http://127.0.0.1:8770`。

`_resolve_governance_bridge_base()` 保留为 `..._with_source()[0]` 的薄封装，两处调用点不变。
祖父目录属对契约「实例目录及父目录」的防御性超集（真实 `runtime_ports_dev-<N>.json`
落 `test_reports/` 根，文件名含实例号不会误取他实例）。

`attach_file` 上游 404 → `attach_file_bridge_unavailable`，detail =
`bridge_missing_files_api base=<base> status=404 source=<source>`（不含 key）。

## 红先证（两跑制）

改前（旧实现）跑新增用例：`4 failed, 3 passed`。
- 红：`runtime_ports_file`（得 8770≠8779）、`truth_db_instance_file`（8770≠8777）、
  `truth_db_derives_offset`（8770≠9547）、`404_reports`（`attach_file_failed`≠`..._unavailable`）。
- 绿（对照组，旧实现本就支持）：`BASE_URL` / `PORT` / 全空默认 8770。
改后同组全绿。

## 测试

`python -m pytest modules/模块i_EurekaProkaryon/session/test_attach_file.py test_web_tools.py test_governance_entry.py -q`
→ **71 passed in 10.76s**（含既有 attach_file 9 例、新增 7 例解析/404 用例）。

真机路径核对：`EUREKA_TRUTH_DB=...\instances\dev-180\kernel-data\truth_eureka.db`
（清除 BASE_URL/PORT/RUNTIME_PORTS_FILE）→ `('http://127.0.0.1:8950', 'derived')`，
与 dev-180 `start_dev_state.json` 的 bridge=8950 一致。

## 残余

- 未改 `kernel_guardian` / `start_dev`（共享守卫为全局单例，注入 per-instance 桥址不安全）；
  修复完全在消费侧解析。
- 真机 E2E（dev-180 注入提示词走完整链路）留给上层 MDLT 复跑；本叶只保证解析与错误码。
- `8770 + N` 推导假定 bridge 端口谱约定成立；若某实例 bridge 非该谱且无 runtime_ports
  文件，会得到错误端口，但此时 detail 的 `source=derived` 可诊断。
