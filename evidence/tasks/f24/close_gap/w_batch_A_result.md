# f24 包圆攻坚批 W1+W2 执行结果（w_batch_A_result）

- 日期：2026-10-19
- 执行者：f24 会话（主线程内联执行；未调用 question / GN-004）
- 依据变更档：`.trae/documents/20261018_模块0_f24B类测试资产同步批.md`（人类已授权 W1~W8 写面）
- 改前快照：`test_reports/f24/close_gap/presnap/`（本批**未触碰**；两目标文件快照 SHA256 与 MANIFEST 逐字相符，见 §1）
- 禁区遵守：只改下述两文件；未动 `public/**`、产品代码、其他测试；单次命令均 ≤5min

## 0. 交接状态（三段）

- **工程过程**：W1 契约测试 6 处替换 → shadow 逐字节对照（归一化 `_SCHEMA_DIR` 后 IDENTICAL）→ W2 healthz 断言按当前契约更新 → 双复跑（114 / 17 全绿）→ 红先证（W1×2 必做 + W2×1 加做）→ 案卷落盘。
- **交接状态**：W1 = 已闭合；W2 = 已闭合（本批产出即本案卷）。
- **最终结果**：见 §3 复跑数字、§4 红先证、§1 最终指纹。

## 1. 文件与指纹（SHA256）

| 文件 | 改前（presnap，与 MANIFEST 相符） | 改后（final） |
|---|---|---|
| `tests/contract/blackbox/test_blackbox_contract.py` | `a726c932d58dd0b1bcefa6d7df2a414709e977556267aa2d64aeddb244c5d21f` | `3831b70c701a0b46871deca8106df298d601400f016c584915e57a0f307d4481` |
| `modules/模块0_核适配层/test_u0_blackbox.py` | `5c7fe4a1172b49d3e62b414930fdc77749a69629cacac79a2e480487482708f5` | `82a10a38e1ae4db6a9aa8f673cc7963b570363e93b8bd10d4b7ef2db5ef746c0` |

复算：`Get-FileHash -LiteralPath <file> -Algorithm SHA256`。

## 2. 变更前后 diff 摘要（presnap → final）

### W1 · `test_blackbox_contract.py`（6 处，与已批准变更集逐字一致）

```diff
@@ test_schema_meta @@
-        assert _PROBES["properties"]["version"]["const"] == "1.0.1"
-        assert "@version 1.0.1" in _PROBES["$comment"]
+        assert _PROBES["properties"]["version"]["const"] == "1.2.0"
+        assert "@version 1.2.0" in _PROBES["$comment"]
@@ test_probe_id_enum @@
-        assert ids == ["N1", ..., "WCH-HEARTBEAT"]
+        assert ids == ["N1", ..., "WCH-HEARTBEAT", "BRG-HIST-ERRSEM", "BRG-ABORT-ERRSEM"]
@@ test_registry_has_nine_probes_and_five_segments @@
-        assert len(_REGISTRY["probes"]) == 9
+        assert len(_REGISTRY["probes"]) == 11
@@ _sample_snapshot @@
-        "meta": {..., "schemaVersion": "1.2.0", ...}
+        "meta": {..., "schemaVersion": "1.8.0", ...}
@@ test_handlers_and_channels @@
-        assert ch == ["blackbox:getSnapshot", "blackbox:exportDiagnostics", "blackbox:panelVisibility"]
+        assert ch == ["blackbox:getSnapshot", "blackbox:exportDiagnostics", "blackbox:panelVisibility", "blackbox:renderReport"]
```

### W2 · `test_u0_blackbox.py::TestN1Healthz::test_healthz_returns_contract_fields`

```diff
-        # 契约字段（融合稿 §2.3 N1 冻结）：{pid, uptimeMs, version, startedAt}
-        self.assertEqual(set(data.keys()), {"pid", "uptimeMs", "version", "startedAt"})
+        # 契约字段（融合稿 §2.3 N1 四字段 + F21 Wave3 F1 核通道三字段 + W10-5 bridgeCounters）
+        self.assertEqual(set(data.keys()), {"pid", "uptimeMs", "version", "startedAt",
+                                            "kernelChannel", "kernelBaseUrl", "kernelCheckedAtMs",
+                                            "bridgeCounters"})
         ...（pid/uptimeMs/version/startedAt 断言保持原强度不变）
+        # 核通道健康三字段（u0_http_bridge._handle_healthz，2026-10-07 F21 Wave3 F1）
+        self.assertIn(data["kernelChannel"], {"up", "down", "unknown"})
+        self.assertEqual(data["kernelChannel"], KERNEL_CHANNEL_STATE.get("status", "unknown"))
+        self.assertEqual(data["kernelBaseUrl"], KERNEL_CHANNEL_STATE.get("baseUrl") or KERNEL_BASE_URL)
+        self.assertEqual(data["kernelCheckedAtMs"], KERNEL_CHANNEL_STATE.get("checkedAtMs", 0))
+        # 连接层计数器（W10-5，add-only 嵌套对象）：本请求已计入 accepted
+        counters = data["bridgeCounters"]
+        self.assertIsInstance(counters, dict)
+        self.assertLessEqual({accepted, rejected, queueDepth, queueDepthMax, workerBusy,
+                              workerCapacity, listenBacklog} ⊆ set(counters.keys()))
+        self.assertGreaterEqual(counters["accepted"], 1)
+        self.assertEqual(counters["workerCapacity"], bridge.BRIDGE_MAX_WORKERS)
+        self.assertEqual(counters["listenBacklog"], bridge.BRIDGE_LISTEN_BACKLOG)
```

**断言语义依据（当前契约）**：`u0_http_bridge.py::_handle_healthz`（L2019-2055）——基础四字段 + F21 Wave3 F1 核通道三字段（`up|down|unknown` 枚举 + 当前锚定口 + 检查时刻）+ W10-5 `bridgeCounters`（`_BridgeServerMetrics.snapshot()`，add-only）。未放宽为"非空"：键集为**8 键全集等值**；核通道三字段为**与运行态同源等值**；计数为**下界 + 容量等值**。`test_healthz_is_read_only`（POST→404）原样未动。

## 3. 复跑结果（全绿）

| 命令 | 结果 |
|---|---|
| `python -X utf8 -m pytest tests/contract -q` | **114 passed, 0 failed**（4 warnings，均为既有 jsonschema RefResolver Deprecation） |
| `python -X utf8 -m pytest "modules/模块0_核适配层/test_u0_blackbox.py" -q` | **17 passed**（含更新后 TestN1Healthz ×2） |

W1 shadow 对照复算：归一化 shadow 的 `_SCHEMA_DIR` 绝对路径行为目标相对路径行后，**与目标文件逐字节 IDENTICAL**（脚本：`%TEMP%\opencode\f24_w1_shadow_compare.py`）：

```python
target = open(TARGET, encoding="utf-8").read()
shadow = open(SHADOW, encoding="utf-8").read().replace(
    'r"D:\\eureka_agent\\public\\schema\\blackbox"',
    'os.path.normpath(os.path.join(_HERE, "..", "..", "..", "public", "schema", "blackbox"))')
assert target == shadow   # 唯一差异 = _SCHEMA_DIR（预期内）
```

## 4. 红先证记录（两跑制：RED 反事实须 AssertionError + GREEN 正向须过）

| 用例 | RED（反事实） | RED 实测 | GREEN（真值） | GREEN 实测 | 判定 |
|---|---|---|---|---|---|
| W1 计数 | `len(_REGISTRY["probes"]) == 1010`（11+999） | `AssertionError` ✅ | `== 11` | 通过 ✅ | 非恒真 |
| W1 版本等值 | `version.const == "1.0.1"`（改反旧值） | `AssertionError` ✅ | `== "1.2.0"` | 通过 ✅ | 非恒真 |
| W2 键集（加做） | 旧 4 键集 `{pid,uptimeMs,version,startedAt}` | `AssertionError` ✅ | 新 8 键集 | 通过 ✅ | 非恒真 |

- W1 红先证脚本（**未落地**，位于预核准临时目录）：`%TEMP%\opencode\f24_w1_redfirst.py`；复算：`python -X utf8 "%TEMP%\opencode\f24_w1_redfirst.py"`，输出 `VERDICT: RED-FIRST PASS（两判据均非恒真）`。
- W2 红先证（对 live `/healthz` 实机响应）：`%TEMP%\opencode\f24_w2_redfirst.py`；复算同上替换文件名。
- 另有改前实跑硬证据（W2 旧判据 vs 新数据，de facto 反事实）：改前跑 `TestN1Healthz` 得 `AssertionError: Items in the first set but not the second: 'kernelBaseUrl'/'kernelChannel'/'kernelCheckedAtMs'/'bridgeCounters'`（误报 4 键缺失 → 证明旧键集判据对当前数据有区分力）。

## 5. 复算命令总表

```powershell
python -X utf8 -m pytest tests/contract -q                                  # 期望 114 passed
python -X utf8 -m pytest "modules/模块0_核适配层/test_u0_blackbox.py" -q     # 期望 17 passed
python -X utf8 "%TEMP%\opencode\f24_w1_shadow_compare.py"                   # 期望 RESULT: IDENTICAL
python -X utf8 "%TEMP%\opencode\f24_w1_redfirst.py"                         # 期望 RED-FIRST PASS
python -X utf8 "%TEMP%\opencode\f24_w2_redfirst.py"                         # 期望两行 OK
Get-FileHash -LiteralPath tests\contract\blackbox\test_blackbox_contract.py -Algorithm SHA256   # 3831b70c…
Get-FileHash -LiteralPath "modules\模块0_核适配层\test_u0_blackbox.py" -Algorithm SHA256        # 82a10a38…
```

## 6. 未闭合项 / 边界

- 无阻塞、无请示（未触发 question / GN-004 条件）。
- 说明：本批仅同步测试资产至当前已冻结契约（public/schema/blackbox 1.2.0 系 + healthz 运行时字段），未变更任何产品代码或契约本体。
- presnap 快照保持原状（未覆写），供后续批次复用。
