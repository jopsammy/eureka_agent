# E30 判据4 · 核加载优先级探针报告（静态形态）

> 批次：f13-infra-sweep / T9-N1 / E30 · 工具层分发解耦·路径 B 仓内化
> 时间：2026-09-29 · 探针脚本：`load_precedence_probe.py`（只读，9/9 PASS，原始输出 `probe_raw_output.txt`）
> 依据：设计档 `20260929_模块3_工具层分发解耦设计.md` §1.4 引 `opencode/packages/opencode/src/config/paths.ts:23-41` 路径合并语义

## 探针问题

opencode 工具发现顺序中，项目级 `d:\eureka_agent\.opencode\tool` 是否优先于全局
`C:\Users\jopsa\.config\opencode\tool`？（同名 `governance_submit` 双源并存时谁胜出——
这是联合活测批删除全局副本的安全前提之一。）

## 四段取证链（源码静态形态，未执行任何源码）

| 段 | 位置 | 事实（探针断言 PASS） |
|---|---|---|
| S1 目录收集序 | `opencode/src/config/paths.ts:23-41` | `directories()` 返回 `unique([Global.Path.config, ...项目级up(".opencode"), ...home下.opencode, ...$OPENCODE_CONFIG_DIR])` —— **全局在数组首位，项目级其后** |
| S2 扫描/注册序 | `opencode/src/tool/registry.ts:178-192` | `dirs.flatMap(Glob.scanSync("{tool,tools}/*.{js,ts}"))` 按目录序拼接 → 动态 import → `custom.push(fromPlugin(文件名, def))`；工具 id 取文件名（迁移不改名）；注册层**无**同名去重 |
| S3 数组保序 | `opencode/src/tool/registry.ts:251-254` | `all()` = `[...builtin, ...custom]` 纯拼接；`tools()`（:286-306）filter/forEach 保序 |
| S4 消费覆盖 | `opencode/src/session/tools.ts:50,92-99` | `tools: Record<string, AITool>` id 键控，`for` 循环 `tools[item.id] = tool(...)` —— **后写覆盖先写** |

## 推导

全局目录（S1 首位）先入 custom 数组 → 项目级同名工具排在后 → 消费侧 id 键控
Record 后写覆盖（S4）→ **同名 `governance_submit` 双源并存时，项目级 `.opencode/tool/` 副本胜出**。

即：本批仓内化落地后，即使全局副本仍在（删除动作归联合活测批），核加载的工具定义
已由仓内真源提供——与设计档 §2.2-B「迁移后删除全局副本以消双源歧义」的方向一致，
删除动作消除的是「歧义与漂移面」，而非「可用性前提」。

## 勘察澄清（与设计档的表述差异，非冲突）

设计档 §2.2-B 写「`registry.ts:184-191` 同名覆盖」；实测同名覆盖的**赋值动作**
发生在消费侧 `session/tools.ts:99`（`tools[item.id] = ...`），`registry.ts:183-192`
只做保序 push。**语义结论一致**（同名有覆盖、目录序决定胜者），仅覆盖发生位置
的行号描述需以此澄清为准。未改设计档（本批无该文件写权限需求，登记由主线程裁量）。

## 三值结论

**在位**（静态语义层面成立）：
1. 项目级 `.opencode/tool` 在核扫描集内且**优先于**全局（四段源码链 9/9 断言 PASS）；
2. 仓内真源两文件在位（SHA256 与全局逐字一致，见 `sha256_manifest.json`）；
3. 运行先例：`proj_tool_probe`/`probe_log_proj`（同目录同机制）已被核实际加载
   （`evidence/B7/case58_x5_child_todo_deny/r2.json:28`，模型自报清单含两探针）。

**边界（不越界声明）**：本探针为静态形态；「删全局副本后重启 dev，治理上交仍可用」
的真机核重启验证归**联合活测批**（与 E27 合并一次活测），本批不重启 dev、不杀进程、
不删全局副本。真机验证前，双源并存下胜者=项目级（本报告推导），但该推导的真机
复现属活测批判据。
