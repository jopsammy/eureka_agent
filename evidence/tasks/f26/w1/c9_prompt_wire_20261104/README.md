# f26 C9 装配接线证据（2026-11-04）

> 人类 2026-11-03 授权：`OpenCodeKernelManager.ts:362-441` 最小单行（prompt 追加 active segment）+ 模块0 sink。
> 结论：**C9 = 已闭合（机器面）**。

## 一、改动

| 文件 | 改动 |
|---|---|
| `cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts` | eureka prompt 末尾单行追加 `{file:D:/eureka_agent/modules/模块0_核适配层/data/prompt_segments/active.md}`（原 L437 `,` → `+` + 新增 L438；无其它行为改动） |
| `modules/模块0_核适配层/u0_prompt_segment_sink.py` | 新增：`collect_segments` 原子落盘（tmp+replace）、无命中写空、seed、read |
| `modules/模块0_核适配层/u0_http_bridge.py` | import sink；`_handle_apply_mode` 写段 + `reload_config_light`（失败降级，不阻断档位应用）；`main()` seed |
| `modules/模块0_核适配层/data/prompt_segments/active.md` | 空 seed（0 B，无 BOM） |
| `modules/模块0_核适配层/test_prompt_segment_sink.py` | 6 用例 + 2 条红先证反事实 |

pre 副本 / SHA256：`pre_manifest.json`、`pre/`；diff：`diff.patch`；post 哈希：`post_manifest.json`。

## 二、核心证据

| 文件 | 内容 |
|---|---|
| `three_tier_prompt.json` | 指挥 3619 含 / 贤者 2917 不含 / 疯狂 2917 不含；active 703 / 0 / 0 |
| `prompt_command.txt` / `prompt_sage.txt` / `prompt_evidence.json` | 核 `agent.eureka.prompt` 全文与 sha256 |
| `red_first_selfcheck.json` | live RED 2/2 + GREEN 2/2；器械自检 `ok=true` |
| `ui_command_round.json` | 指挥档真实 eureka 回合 assistant `C9-CMD-1793740-OK` |
| `ui_tier_regression.json` | f26 三档 UI↔共享桥全 ok（终态 sage） |
| `c3_gn004_spotcheck.json` / `c3_gn004_log_excerpt.json` | GN-004 `dispatch` + `decision_approved` + 结论警示放行 |
| `resource_snapshot.json` | avail / dev-26 树 RSS / 端口 owner |
| `cleanup_dev26.py` / `cleanup.json` / `cleanup_private_bridge.json` | 按 PID 精确清理；共享面 owner 不变 |

## 三、运行方式（复算）

```powershell
# 通道 A
cd D:\eureka_agent
python -m pytest modules/模块0_核适配层/test_prompt_segment_sink.py modules/模块0_核适配层/test_prompt_segments.py -q
$env:F26_RED_FIRST="1"; python -m pytest modules/模块0_核适配层/test_prompt_segment_sink.py -q -k red_first

# 通道 B
python test_reports/f26/w1/c9_prompt_wire_20261104/launch_dev26.py
python test_reports/f26/w1/c9_prompt_wire_20261104/launch_private_bridge.py
python test_reports/f26/w1/c9_prompt_wire_20261104/red_first_selfcheck.py
python test_reports/f26/w1/c9_prompt_wire_20261104/ui_command_round.py
python test_reports/f26/w1/c9_prompt_wire_20261104/ui_tier_regression.py
python test_reports/f26/w1/c9_prompt_wire_20261104/c3_gn004_spotcheck.py
python test_reports/f26/w1/c9_prompt_wire_20261104/cleanup_dev26.py
```

## 四、资源 / 清理

- 启动前 avail 14.8GB；运行最低 ~12.4GB（≥6144 停手线）；单轮探针均 ≤5min。
- dev-26 与私有桥 28770 按 PID 精确 terminate（未 `/T`、未按名）；5199/9359/23359/28770 已 closed。
- 共享核 4096(owner 25096) / 共享桥 8770(owner 14112) / 人类 Cherry 23333(owner 26436) 全程未变；未 git 提交、未改 `public/`。

## 五、残余

1. **共享桥 8770（PID 14112）仍为旧进程**（本任务禁止重启）：新 sink/reload 仅在私有桥 28770（新码）验证；生产「档位切换自动写段」需协同窗口受控重启 8770 后生效（部署动作，非人类活测）。
2. dev-26 无 syncable provider 时 `ensureReady` 不因 prompt 变更自动 reload（既有行为，授权外；由档位端点 reload 覆盖）。
3. `{file:}` 空段使 prompt 尾部多 `\n\n`（2915→2917），无内容影响。
