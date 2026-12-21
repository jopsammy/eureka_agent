# F21 R10 / W6 委派区两案 —— 证据索引与数字（2026-10-08）

> 变更档：`.trae/documents/20261008_模块8_委派区展开内联与导航修复.md`（本章证据之结论源）。
> 立案：#6 展开子委派坠底（应在父条目下方）/ #7 子视图内点击委派区其他 subagent 不跳转。

## 一、终版文件 SHA256（`sha256_final.json`）

| 文件 | SHA256 |
|---|---|
| Sessions.tsx | C49B20117EDDB64F883D4827AA827DC27EC71608C3C78DBB4995C07379AD4599 |
| AgentChat.tsx | 3B43A0FFE53771297752FE77182E69CAE6DF56BB687DF5B63CC7A74BD9392985 |
| vitest.config.ts | B5061759C0AE8DD239C3142449C19825C98D6CE0D7580F6C023A6B1E7BF679C0 |
| Sessions.f21w6.test.tsx | C31278B02A467622AB6ED97A9FA76435CD6B543E03F67D62568490230B47C49A |
| DelegationDrilldownE2E.test.tsx | 70291397A4997DA4942FD69946F9CF6A03919ABFC05AEF1D2191E2504DDD8543 |
| AgentChat.test.tsx（临时追加已回退） | 0C5A88D6E986AEB51DDFFB2F041CB7974944E8B60F2BB1F13B0BCC0EAD805A2A |

改前快照：`pre_snapshot/`（Sessions.tsx = `09939B3788C6AE90C323143BFDAFB382715633934D7855882CF2DAF713DE04B5` / AgentChat.tsx = `E0F62C80BBB8400E219D1CB7611F4446A1A0690749D47B0B21E57DE159B4A62D`）；`sha256_pre.json`。

## 二、通道 A（组件/端到端）

| 证据文件 | 内容 | 数字 |
|---|---|---|
| `red_pre_sessions.txt` | Sessions.f21w6 对**改前**代码跑 | 2 failed / 2 passed（T1 序、T2 navChain 失败） |
| `green_sessions_family.txt` | Sessions 族 6 文件（f21w6/test/e19*/f18a2/f18a3/f18a5 + DelegationDrilldownE2E）| 33 passed / 0 failed（*e19 不在 include 清单，未跑——既有配置） |
| `red_ablation_e2e_navchain.txt` | 消融①：AgentChat.tsx 回退 pre 后跑 E2E | 1 failed（`expected 'ses-main>child-D1' to be 'ses-main>child-D2'`）|
| `red_ablation_e2e_guard.txt` | 消融②：摘除守卫首元素校验 | 1 failed（`expected 'other-root>child-D2' to be 'ses-main>child-E1>child-G1'`）|
| `green_e2e_navchain.txt` / `green_e2e_navchain_r2.txt` | 还原后 E2E 双跑 | 2 passed / 0 failed ×2 |
| `regression_browser_full.txt` | 全量 renderer-browser | 45 passed / 4 failed（49 文件）；4 失败= AgentChat(pre-existing TDZ)、MermaidPreview.f21k1 案1（并发抖动）、IdePanelBatch3 E6、DelegationGroup.f18a5 G1/G2/G4（后两者 F20 基线已同签）|
| `recheck_mermaid_k1.txt` | MermaidPreview.f21k1 单跑 | 1 passed（证明全量失败为时序抖动）|
| `typecheck_web.txt` | typecheck:web | exit=0 |

运行器：`scripts/run_vitest.py`（node.exe 经 python subprocess，creationflags=0x08000000；cwd=cherry realpath）、`scripts/run_typecheck.py`。

## 三、通道 B（MDLT 活体：dev-200 隔离实例）

- 启动：`scripts/s3_launch_dev200.py pre`（EUREKA_SPECTRUM_OFFSET=200 / TAG=dev-200 / `--no-kill`）→ vite 5373 / cdp 9533 / api 23533；共享核 4096 + 桥 8770 attach。就绪 14.8s。
- 状态构造：`scripts/s4_live_probe.py prepare` —— UI 建主会话 `session_1791394265796_rogixq4m3`（W6-MAIN-嵌套验证）+ agents.db 注入 `session_w6_l1a/l1b/l2a1`（克隆 delegation 子行；确定性/无 LLM/可逆）。
- 同判据三跑（`scripts/s4_live_probe.py observe <phase>`；`s4c_swap.py` 做双文件 pre/post 交换；`s4d_red_diag.py` 红态聚焦复现）：

| 相 | #6 | #7 | JSON |
|---|---|---|---|
| GREEN①（修复版） | [l1a,l2a1,l1b] adjacent=true | 3/3 对 | （控制台输出）|
| RED（回退 pre） | [l1a,l1b,l2a1] adjacent=**false** | afterL1B **不跳**（main>l1a；双击复现亦不跳）| `live_observe_red.json` |
| GREEN②（还原） | [l1a,l2a1,l1b] adjacent=true | 3/3 对 | `live_observe_green.json` |

- 器械自检项（`live_observe_prepare.json` + 各相 selfcheck）：page URL 含 5373 / delegated-section 在场 / anchor>0 / DB 行可检索 / timeOrigin 变更。
- 不扰 live：`live_inventory_pre.json` / `post.json` / `post_kill.json` + `dev200_launch_stdout.log`；forbidden pids 全程存活；baseline 端口 owner 恒定；dev-200 关闭后本实例端口全空。
- 通用库复用：`test_reports/f21/live/d1live/d1l_lib.py`（connect_cdp/ev）。

## 四、残余 / 不可判定

- W6 自身：无未闭合项。
- pre-existing（非本批）：AgentChat.test.tsx renderer-browser 不可收集（MermaidPreview TDZ，F19 起登记）；MermaidPreview.f21k1 案1 全量并发时序抖动。
- 红相边界观察：修前从子视图点击其**直接子**（l2a1）可钻（旧 fallback 链条自洽）；旁系/深层（l1b）不跳——与人类口径一致。
