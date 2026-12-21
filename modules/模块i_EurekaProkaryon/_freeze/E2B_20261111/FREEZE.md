# F701 / E2b 受试体冻结记录（FREEZE）

- **冻结日期**：2026-11-11（build 于 2026-11-11T23:57:27 起）
- **冻结令**：F701 冻结令（V5 后、FULL 前）——只做冻结 / 归档 / 校验，不改产品逻辑，不进 FULL
- **受试体**：`modules/模块i_EurekaProkaryon/`（Eureka Prokaryon 新核，F701 支线）
- **冻结副本**：`modules/模块i_EurekaProkaryon/_freeze/E2B_20261111/src/`
- **副本目录树 hash**：`7bcf31b1d0e913a07c778b7055de3781cb99f14d25135c66654473bb273b9448`
- **文件数 / 字节**：**78 files / 1,010,892 bytes**
- **校验结论**：源与副本逐文件 SHA256 **全部相等**（78/78），差异 **0**（见 `VALIDATION.json`）

---

## 一、依据与状态

| 项 | 状态 | 依据 |
|---|---|---|
| **E2b verdict** | **`met`** | `test_reports/f701_eureka_prokaryon/e2b/verdict.json` / `verdict.md`：六格 M1–M4（W1/W2 分列）全 PASS |
| **GN-004 R4** | **警示放行 / CAUTION-PASS（HARD = 0）** | `e2b/verify/GN004_E2B_REVIEW_R4.md`；SOFT-R4-1（fig8 连线）、SOFT-R4-2（baseline aborted 未披露）登记、不阻断 |
| **V5 批准** | **已获人类批准（2026-11-11）** | `current-note.md` 2026-11-11 条目：「GN-004 R4 = 警示放行（HARD=0）… **V5 已获人类批准，准备进入 FULL**」；同日「V5 批准 + 冻结令」条目 |
| **FULL** | **未启动** | 本冻结为进入 FULL 的前置；本记录不宣称 FULL |

> 说明：GN-004 R4 文内明确「不批准 V5、不宣称 FULL」——V5 的批准来自人类裁决（`current-note.md`），GN-004 只提供放行级审查结论；二者不混同。

## 二、用途

1. **冻结**：钉住 E2b 时点的受试体源码，作为 V5 限定范围证据包对应的代码基线。
2. **回滚**：后续 FULL 阶段出现回归时，可按本副本逐字节回退（`src/` → 模块根）。
3. **复现**：配合 `test_reports/f701_eureka_prokaryon/archive/E2B_20261111/` 的证据归档，复算 E2b 判定。
4. **宣发复现核**：对外报告 / 发布材料引用的性能数字，可回溯到本冻结副本 + 证据归档。

## 三、副本内容与排除

**纳入**（`src/`，相对模块根）：

```
A0_ARCH_PACKAGE.md
README.md
__init__.py
aep/            (5 files)
arms/           (2 files)
compat/         (6 files)
contracts/      (15 files)
event/          (9 files)
readmodel/      (5 files)
reconcile/      (3 files)
session/        (23 files)
```

**排除项（显式，无静默跳过）**：

| 排除 | 说明 | 本次实际跳过 |
|---|---|---|
| `_freeze/` | 冻结目录自身（防递归） | 0 |
| `__pycache__/`、`.pytest_cache/` | 编译 / 测试缓存 | 0（源目录存在，已整目录排除） |
| `.db` / `.db-shm` / `.db-wal` / `.db-journal` / `.sqlite` / `.sqlite3` / `.log` | 临时数据库与日志 | 0 |
| 单文件 > 10 MiB | 大对象 | 0 |

> 本次源树无 DB / 日志 / 大对象被跳过（`MANIFEST_SHA256.json#exclusions.skipped` 为空）。`__pycache__/`、`.pytest_cache/` 目录存在于源根，已按要求整目录排除，不计入 78 文件。

## 四、清单与哈希口径

- `MANIFEST_SHA256.json`：逐文件 `path / bytes / sha256`（path 相对模块根，`/` 分隔），另含 `file_count`、`total_bytes`、`tree_hash`。
- **树 hash 算法（可复算）**：
  1. 取清单全部文件，按 `path` 升序排序；
  2. 每行 `"{path}\t{bytes}\t{sha256}"`；
  3. 行间以 `\n` 连接并追加末尾 `\n`，UTF-8 编码；
  4. 对该字节串取 `sha256`。
- 清单覆盖范围 = `src/` 下 78 个文件；`FREEZE.md`、`MANIFEST_SHA256.json`、`VALIDATION.json` 为冻结元数据，不在清单内。

## 五、校验结果

`VALIDATION.json`：

- `source_file_count` = 78
- `copy_file_count` = 78
- `matched` = 78
- `differences` = `[]`
- `ok` = `true`
- `tree_hash_source` = `7bcf31b1d0e913a07c778b7055de3781cb99f14d25135c66654473bb273b9448`

**结论：逐文件 `bytes` 与 `sha256` 源↔副本全部相等；无缺失、无多余、无内容差异。**

### 复算命令（只读）

PowerShell：

```powershell
python -X utf8 "D:\eureka_agent\modules\模块i_EurekaProkaryon\_freeze\E2B_20261111\verify_freeze.py"
```

等价内联 Python：

```python
import hashlib, json, os
base = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\_freeze\E2B_20261111"
src  = r"D:\eureka_agent\modules\模块i_EurekaProkaryon"
man  = json.load(open(os.path.join(base, "MANIFEST_SHA256.json"), encoding="utf-8"))
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()
bad = [m["path"] for m in man["files"]
       if sha(os.path.join(src, m["path"])) != m["sha256"]
       or sha(os.path.join(base, "src", m["path"])) != m["sha256"]]
lines = [f'{m["path"]}\t{m["bytes"]}\t{m["sha256"]}'
         for m in sorted(man["files"], key=lambda x: x["path"])]
tree = hashlib.sha256(("\n".join(lines) + "\n").encode("utf-8")).hexdigest()
print("files", len(man["files"]), "bytes", sum(m["bytes"] for m in man["files"]))
print("tree", tree, "diffs", bad)
```

期望输出：`files 78 bytes 1010892`、`tree 7bcf31b1…b9448`、`diffs []`。

## 六、边界与红线（本批遵守情况）

| 红线 | 本批 |
|---|---|
| 不写 `public/` | 未触碰 |
| 不改 F34 | 未触碰 |
| 不碰共享核 / 桥 / 23333 端口 | 未触碰，未启动任何实例 |
| 不伪造哈希 | 全部由脚本对实际文件计算；`VALIDATION.json` 记录差异为空 |
| 冻结副本不作为新受试体运行 | 副本仅作冻结 / 回滚 / 复现参考；本批未运行副本代码 |
| 只写 freeze / archive 目录 | 仅写 `_freeze/E2B_20261111/**` 与 `test_reports/.../archive/E2B_20261111/**` |
| 冻结副本不作为测试收集目标 | 本批未改任何 pytest 配置；后续在模块内跑 pytest 时须排除 `_freeze/`（避免副本 `test_*.py` 被重复收集） |

## 七、wall

| 项 | 值 |
|---|---|
| 冻结副本 + 清单 + 校验 | ≈ 1.2 s（78 文件 / 1.0 MB） |
| 本记录性质 | 一次性静态冻结，无测试运行、无网络、无实例 |
