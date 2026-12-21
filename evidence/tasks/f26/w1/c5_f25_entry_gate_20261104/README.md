# f26 C5 收口：f25 规划入口 madoka 门控（2026-11-04）

## 结论

- **f26 C5 = 已闭合**：chat 态（`settings.madokaEnabled=false`）下 `[data-f25-plan-entry]` / `[data-f25-align-entry]` 不渲染（total/visible = 0/0）；eureka 态保持现状（visible=1/1，规划入口点击可注入）。
- f25 H2/H3 的 eureka 态行为不变；f25 整体仍 `未闭合`（其余残余口径不变）。

## 改动

| 文件 | 区段 | 说明 |
|---|---|---|
| `cherry-studio-v1.9/src/renderer/src/components/Tab/TabContainer.tsx` | L160 + L293–L311 | 新增 `madokaEnabled` selector；两入口包入 `{madokaEnabled && (<>…</>)}` |

- 改前 SHA256：`C5A7653379ED2FE660763D8F3F3B1F8A69497E9F73DE15C715C94FE1665A57B3`
- 改后 SHA256：`004B4A823DFBE2A3DD40E4B7258CA0C7C6D6141EFC6093E0905C59233BE40D50`
- 改前备份：`TabContainer.tsx.pre`；定向 diff：`diff_vs_pre.patch`
- 变更档：`.trae/documents/20261104_模块0_f26C5规划入口madoka门控.md`

## 验证（dev-25 / offset 25 / CDP 9358）

| 项 | 结果 | 证据 |
|---|---|---|
| chat 态入口 | total/visible = **0/0/0/0**；reload 后仍 0/0 | `c5_gate_mdlt.json` |
| eureka 态对照 | **1/1**；规划入口点击注入 `kongming-spec-forge`（237 字符） | `c5_gate_mdlt.json` |
| 红先证（两跑） | RED（改前基线 1/1）→ `AssertionError: planTotal=1`；GREEN（本次 0/0）→ 通过 | `red_first_selfcheck.json` |
| 器械自检 | reload（timeOriginChanged + navType=reload）/ DOM / 注入（UI + 核侧 nonce）全绿 | `red_first_selfcheck.json` |
| f26 三档回归 | 3 files / 28 tests passed；mode tool 在场 | `vitest_tiers.txt` |
| 文件 lint | eslint exit 0 | `eslint_file.txt` |
| 资源 | avail 14.11GB 起 / 14.13GB 稳态；dev-25 树 RSS 2252MB；探针 31.8s | `resource_sample.json` |
| 清理 | 5198/9358/23358 closed；4096/8770/23333 owner 前后不变 | `cleanup.json` |

## 复跑

```powershell
python test_reports/f26/w1/c5_f25_entry_gate_20261104/launch_dev25.py
python test_reports/f26/w1/c5_f25_entry_gate_20261104/probe_c5_gate.py
python test_reports/f26/w1/c5_f25_entry_gate_20261104/red_first_selfcheck.py
python test_reports/f26/w1/c5_f25_entry_gate_20261104/cleanup_dev25.py
```

## 回滚

```powershell
Copy-Item test_reports/f26/w1/c5_f25_entry_gate_20261104/TabContainer.tsx.pre `
  cherry-studio-v1.9/src/renderer/src/components/Tab/TabContainer.tsx -Force
```

## 边界

- 未改 `MadokaSwitch`、未改 `public/`、未 git 提交。
- 共享核 4096(25096) / 桥 8770(14112) 全程未重启；人类 Cherry 23333(26436) 未触。
- C9 不受本次影响（仍待写面裁决）。
