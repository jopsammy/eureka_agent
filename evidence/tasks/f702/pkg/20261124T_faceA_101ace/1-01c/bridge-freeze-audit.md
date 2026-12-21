# 1-01c · Python 桥运行时冻结/内嵌 —— 现状审计 + 方案对比 + 骨架

> **子点**：1-01c（PKG 打包分发 8 子点之一，门前可做项）
> **归属**：F702 面-A 门与预置面 · 叶（1-01 门前子点 = a/c/e + 骨架）
> **写面**：只读审计 + 骨架脚本（落 `test_reports/f702/pkg/tools/`，**不进产品目录**），**未改 `cherry-studio-v1.9/` 与 `modules/` 任何源文件**
> **三值**：见 §七（当前 = `未闭合`）

---

## 一、现状：桥是怎么被启动的（只读证据）

### 1.1 主进程代管（打包态）

`cherry-studio-v1.9/src/main/services/BridgeProcessManager.ts`（U-1 裁决，2026-10-03）：

| 事实 | 值 / 位置 |
|---|---|
| 触发 | `!app.isPackaged` 时由 dev `start_dev.py` 起桥并置 `EUREKA_BRIDGE_EXTERNAL=1` → 本管理器不动作；**打包态由本管理器 spawn** |
| 解释器 | `const python = process.env.PYTHON || 'python'`（**依赖系统 PATH 上的 python**） |
| 模块定位 | `resolveBridgeModuleDir()`：env `EUREKA_BRIDGE_MODULE_DIR` 优先，否则 `<projectRoot>/modules/模块0_核适配层` |
| 启动命令 | `spawn(python, ['-m','模块0_核适配层.u0_http_bridge'], { cwd: moduleDir, env, windowsHide:true, stdio:'ignore' })` |
| PYTHONPATH | `path.join(getProjectRoot(),'modules')` |
| 就绪判定 | 轮询 bridge sidecar（`bridge_instance.json`：`ready===true && typeof bridgePort==='number'`），30s 超时 |
| 失败行为 | 模块目录不存在 → `logger.error('桥模块目录不存在…')` 返回 false（**不崩应用**，消费方 fail-loud）；注释自述「打包环境未随包模块树/Python → 显式 ERROR」 |

> **结论（现状缺口）**：当前打包**不含** python 解释器、**不含** `modules/模块0` 模块树 → 干净机（无系统 python / 无仓）桥根本起不来。这正是 1-01c 要解决的洞。electron-builder.yml 的 `extraResources` 注释已自述此布局「尚未定档」。

### 1.2 桥入口与运行方式

- 入口：`modules/模块0_核适配层/u0_http_bridge.py`（9653 行），文档自述 `python -m 模块0_核适配层.u0_http_bridge`；标准库 `http.server + ThreadingHTTPServer` 起 `127.0.0.1`（默认口 8770，可 0=随机）。
- 外部契约：`/healthz`（N1 死活）、`/api/event`（SSE）、`/api/session/**` 等同构 opencode serve 端点、黑盒端点 N1–N4。
- **关键实现约束**：桥依赖 `from . import …`（**包相对导入**）+ `PYTHONPATH=<root>/modules` 才能解析 `模块0_核适配层` 及其跨模块依赖；冻结必须保住「包上下文 + 跨模块 multi-package 导入」。

---

## 二、依赖面审计（多包闭包，非单包）

### 2.1 跨模块运行时导入（bridge 闭包，非测试文件）

桥 `u0_http_bridge.py` → 经 `u0_kernel_adapter` / `u0_governance_consumer` / `u0_gb2_endpoints` / `u0_capability_ledger` / `u0_cui_producer` / `u0_madoka_gate` 等，静态可达：

| 来源模块 | 被桥闭包导入 | 关键判定 |
|---|---|---|
| `模块0` | 自身 + `u0_*` 多件 | 主包 |
| `模块1_治理事件日志` | `u1_governance_ledger`、`u1_ledger_manifest` | **import jsonschema** |
| `模块2_状态投影引擎` | `u2_state_projection`、`u2_upgrade_reconcile`、`u2_annotation_span`、`u2_closure_validation` 等 | **import jsonschema** |
| `模块3_控制面闸门` | `u3_control_plane_gate`、`submission_store`、`madoka_orchestrator`、`u7_mode_runtime`、`undo_semantics`、`capability_keys`、`madoka_state`、`a3_declaration` | **import jsonschema** |
| `模块5_独立评测调度` | `u5_review_scheduler` | — |
| `模块6_人机信号网关` | `u6_human_signal_gateway` | — |
| `模块7_档位配置器` | `u7_mode_configurator` | — |
| `模块14_判官系统` | `cui.producer` / `cui.api`（经 gb2 + cui_producer） | **import zstandard**（cui/compression.py, track_b/cas.py） |

### 2.2 第三方依赖面（bridge 闭包）

| 依赖 | 必需性 | 证据 |
|---|---|---|
| **httpx** ≥0.28 | **必需**（模块0 唯一直接依赖，`u0_kernel_adapter` 顶部 import） | requirements.txt；已装 0.28.1 |
| **jsonschema** | **必需**（模块1/2/3 契约校验，bridge 闭包内） | u1_governance_ledger:21、u2_closure_validation:38、madoka_orchestrator:32 |
| **zstandard** | **可能必需**（模块14 cui 经 gb2/cui_producer 进闭包） | cui/compression.py:17、track_b/cas.py:33 |
| **psutil** | 可选（多处 lazy `import psutil` 带 try/except） | kernel_guardian / u0_bridge_standalone / u0_kernel_adapter:517 等 |
| PyYAML | **推断：不在 bridge 闭包**（仅模块13 HSG anchors 用；u0_hsg_signal 不导入模块13） | yaml import 仅 4 处均在模块13 |
| numpy/scipy/PIL/pytheory | **推断：不在 bridge 闭包**（模块15 音效资产；bridge 不导入模块15） | 模块15 requirements.txt |

> **诚实的边界**：上表「闭包」为**静态 grep 近似**，未做 `import` 图程序化闭包（那需要真实 import 扫描）。门后执行冻结前，**必须**用 `tools/freeze_bridge_skeleton.py scan` 或等价 import-graph 工具**程序化核对**闭包，避免漏包（见 §五 失败模式 F1）。标 `推断` 的项须执行期坐实。

### 2.3 实测：骨架 `scan` 已跑（真实证据）

本叶已执行 `python tools/freeze_bridge_skeleton.py scan --modules-dir modules`，输出落 `evidence/bridge-freeze-scan.json`。结果（真实）：

- **可达 `模块N` 包集合 = 8 个**：`模块0 / 模块1 / 模块2 / 模块3 / 模块5 / 模块6 / 模块7 / 模块14`（与 §2.1 人工 grep 一致）→ 证实「多包闭包，非单包冻结」。
- 全树 grep 命中的第三方顶层名 = `httpx / jsonschema / zstandard / psutil / yaml / requests / numpy / scipy / PIL / pytheory`。注意：这是**全 modules 树**的粗略命中，**不等于 bridge 闭包**——`yaml/numpy/scipy/PIL/pytheory` 多属模块13/15（非 bridge 闭包），`requests` 属模块14 evidence 工具。**精确闭包仍待执行期 import 图坐实**（`scan` 已是入口，非终点）。

> 故：§2.1 的「8 包」= 已实测（`reachable_module_packages`）；「哪些第三方真在闭包」= 仍 `推断`，须门后 `scan`+真实 import 实测坐实。本子点不因此升级为「已验证冻结」。

---

## 三、冻结 / 内嵌候选方案对比

| 方案 | 做法 | 优点 | 缺点 / 失败模式 | 适配性 |
|---|---|---|---|---|
| **A. PyInstaller（onedir）** | `pyinstaller --onedir` 打桥为 `eureka-bridge/`，hidden-import 补 jsonschema/zstandard/psutil，`--paths` 指 `modules` | 成熟、可复现、onedir 便于排障；纯 py 包友好 | ① 多包相对导入需 `--collect-submodules`/pathex + 入口 shim；② 原生件（zstandard C 扩展）须 `--collect-all`；③ 冷启慢（解包） | **首选**（onedir） |
| **B. PyInstaller（onefile）** | 同 A 但 onefile | 单文件好分发 | 冷启更慢；每次解包到 temp；AV 误报风险↑（1-01f 相关） | 次选（不合本工程冷启 <3s 标定） |
| **C. Nuitka** | `nuitka --standalone` 编译 | 启动快、抗逆向 | 编译链重（需 C 编译器 MSVC）、构建慢、跨模块包发现同样需显式包含、调试难 | 备选（发行优化期） |
| **D. Embdeddable CPython（embeddable zip）+ 源码模块树** | 随包放 `python-embed/`（官方 embeddable 分发）+ 原样 `modules/` 树，主进程 spawn `python-embed\python.exe -m 模块0_核适配层.u0_http_bridge` | **最贴近现状**（零改桥代码，`-m` 语义不变）；无冻结黑盒；桥更新=换源码 | 体积大（~15–25MB）；PYTHONPATH/包结构须随包精确；仍需 pip 依赖随包（httpx/jsonschema/zstandard site-packages） | **低风险首选**（对现状改动最小） |
| **E. venv 随包** | 复刻 venv（含 site-packages）+ embeddable python | 依赖齐全 | venv 绝对路径脆弱、可移植性差 | 不推荐 |

> **推荐**：门后正式实施先走 **D（embeddable python + 原样模块树）** 求「零改桥代码 + `-m` 语义不变 + 可复现」，再评估 **A（PyInstaller onedir）** 作为「单目录、抗泄漏」升级。两者均须 `--scan` 程序化闭包核对 + `/healthz` 200 + SSE 可连实测。

---

## 四、冻结脚本骨架（可执行，落 tools/，不进产品目录）

脚本：`tools/freeze_bridge_skeleton.py`（纯标准库）。**仅为骨架**，不产真实二进制，不含密钥，不做网络安装。

提供子命令：
- `scan` —— 静态 import 闭包近似扫描（列出 bridge 可达的 `模块N` + 第三方 import），给 §二 表做程序化复核入口（执行期用它坐实 `推断` 项）。
- `plan <method>` —— 输出所选方案（pyinstaller-onedir / embeddable / nuitka）的**待执行命令清单**（dry-run，打印不执行），含 hidden-import 建议、`--paths`、入口 shim 说明。
- `verify <bridge_url>` —— 冒烟：GET `/healthz` 200 + 字段 `pid/uptimeMs/version`，SSE `/api/event` 可建立后即时关闭（带超时），四值输出 PASS/FAIL/BLOCKED/UNDECIDABLE。

**冻结入口语义（必须守住）**：冻结产物须仍可等价执行「`python -m 模块0_核适配层.u0_http_bridge`」——即 `cwd` + `PYTHONPATH` 指向含 `模块0_核适配层/__init__.py` 的模块根，包相对导入可解析。骨架在 `plan` 输出里显式强调此点。

---

## 五、失败模式清单（供门后验证）

| ID | 失败模式 | 触发 | 检测 |
|---|---|---|---|
| F1 | **闭包漏包**：某 `模块N` 或 jsonschema/zstandard 未随包 → ImportError | 静态近似漏项、lazy import 未触发 | `scan` + 干净机 `-m` 导入冒烟；启动日志 |
| F2 | **相对导入断裂**：冻结成单脚本丢失包上下文 → `attempted relative import with no known parent package` | 入口写成 `u0_http_bridge.py` 而非 `-m` 包 | 用 `-m` 语义或 pyinstaller 入口 shim 保留包名 |
| F3 | **原生件缺失**：zstandard C 扩展未 collect | onedir 未 `--collect-all zstandard` | 启动导入 `zstandard` 冒烟 |
| F4 | **PYTHONPATH/cwd 错**：模块根不在 sys.path | 主进程 spawn env 未随包改写 | `_MODULE_ROOT` 探测 + 启动即导入探针 |
| F5 | **sidecar 不就绪**：桥起了但没写 `bridge_instance.json` 或口不对 | sidecar 路径 env / 端口绑定失败 | 轮询 sidecar 30s（BridgeProcessManager 同口径） |
| F6 | **冷启超窗**：>3s 标定被打破 | onefile 解包、AV 扫描 | 计时 `/healthz` 首次 200 |
| F7 | **AV 误报**：冻结 exe 被拦 | 未签名 + 打包启发式 | 1-01f AV 扫描（他面） |
| F8 | **多写/双起**：dev 外部桥 + 打包代管桥同起 | 未置 `EUREKA_BRIDGE_EXTERNAL` | 已有 `isExternallyManaged` 守卫；干净机不涉及 dev |

---

## 六、与门后 1-01b 的边界（不越界）

- 本叶**不**改 `BridgeProcessManager.ts`（launcher，属门后 1-01b + D1 令牌/R15 冻结）。
- 本叶只确保「有可被 spawn 的冻结/内嵌桥产物形态 + 入口语义 + 依赖闭包 + 验证路径」；**把产物接到 launcher、改写 `resolveBridgeModuleDir` 指向包内** = 门后 1-01b 的事。
- 本叶**不**改 `extraResources`（product build config 写面，门后统一落地）。

---

## 七、三值结论

- **1-01c = `未闭合`**
  - 已达成（真实）：桥启动方式审计 + 跨模块依赖面审计 + 第三方依赖面（httpx/jsonschema/zstandard 必需、psutil 可选、yaml 推断不在闭包）+ 5 方案对比 + 8 条失败模式 + 冻结骨架脚本（scan/plan/verify）+ 入口语义约束 + 门后 1-01b 边界。
  - 未达成（阻塞）：**冻结产物未生成**、**干净机无系统 python 起桥未验证**——需：① 网络装 PyInstaller/Nuitka 或下载 embeddable python（>网窗）；② 程序化闭包核对坐实 §二 的 `推断` 项；③ 干净机实测 `/healthz` 200 + SSE → 均 `BLOCKED(needs_build_window)`。
  - **不得**把「骨架 + 方案」写成「已验证冻结成功」；本子点**不宣称闭合**。

## 八、未闭合项（交回 leader）

1. PyInstaller 与 Nuitka **本机未装**、embeddable python 未下载 → 冻结实施需 build window（网络）。
2. §二 `推断` 项（yaml/numpy/scipy/PIL 是否在闭包）须 `tools/freeze_bridge_skeleton.py scan` 或 import-graph 程序化坐实。
3. `zstandard` 是否真在 bridge 闭包（经模块14 cui 路径）须执行期实测导入。
4. 干净机（无系统 python）实测 `/healthz` 200 + SSE 可连 = 门后 + 他面（1-01g 干净机验收）承接。
