# F21 R13 案1（Lane A）证据索引：diff「缺改删」——假 deleted 复核修复

> 变更档：`.trae/documents/20261011_模块8_R13A_diff缺改删.md`（模块8-20261011-02）。
> 环境：dev vite 5173 / CDP 9333 / 核 4096 / 桥 8770（未重启，仅只读观测 + 受控单文件改写已复原）；
> 人类会话 `session_1791654234141_t185ukkd8`（核 `ses_ed9123ef3ffeqdAy1Z7pWcsYpB`）。
> 纪律：popper-sword-coding 六步；红先证两跑；单次测试 ≤5min；无窗；node 经 Python subprocess。

## 1. live 复现（假 deleted 现状）

| 文件 | 内容 |
|------|------|
| `r13a_live_prerestart.json` / `r13a_live_snapshot.py` | **修复后重启前** live sessionDiff（02:32）：5 条 = 1 假 deleted（`20261007_模块0_F20B6C1停链压缩.md`）+ 1 added（`相对论速览.md`）+ 3 modified 日志（diffable=false）——主进程不热加载，重启后应转绿 |
| （主线程 02:00 / 本 Lane 02:19 复测） | 同一 5 条逐条一致（两时点稳定复现） |

## 2. 机制钉死（BFS 窗口位移）

| 文件 | 内容 |
|------|------|
| `r13a_bfs_sim.py` / `r13a_bfs_sim.txt` | 复刻 `walkFiles` BFS（同跳过集）：假 deleted 文件当前 BFS 序号 = **#2001**（窗口 2000 外 1 位）；捕获时其在 #2000（在 manifest 内）；新增 `相对论速览.md` 落 **#417** → 后续 +1 位移。**预测集合（1 deleted + 1 added）与 live 输出逐条一致** |
| `r13a_readdir_order.py` / `r13a_readdir_order.txt` | Node readdir == Python scandir == 字母序（collation）——窗口位移单测确定性构造的前置条件 |
| 磁盘反证（python 直验） | 目标文件磁盘存在且**完全未变**：size 15299 / mtimeMs `1791313684777.766` / MD5 `30dd1b04fb8db4775be1bafe5dd4ec4d` 与 manifest 逐位全等 |

## 3. 受控复现（回答「被改永远看不到」）

| 文件 | 内容 |
|------|------|
| `r13a_probe_modified.py` / `r13a_modified_repro.json` / `.log` / `backup_12333202609261440.md` | 受控改写（备份→整行替换→live sessionDiff→恢复）：**modified + diffable=true** ✅；素材链（复刻 IdePanel.tsx:600-653 读快照+当前）**红删 1 行 + 绿增 2 行** ✅；恢复原件后复测目标条目消失（回未变）✅ |
| 判定 | 「被改看不到」定因 = 本会话 modified 全为 >256KB 日志（无快照 → diffable=false，设计内）；唯一 diffable 项 = 会话新建文件（added → **全绿墙为设计语义**：基线为空，diff 构造上只有增加）。modified 链本身无缺陷 |

## 4. 红先证（两跑制）

| 文件 | 内容 |
|------|------|
| `red_r13a_newtests.txt` | **RED（改前）**：T1 失败 `窗口外文件（磁盘存在且未变）不得假 deleted: expected true to be false`（actual=deleted）；器械自检（truncated / f2000 在清单 / 0000_new 落窗 added）先过；T2/T3 守卫通过 |
| `redproof_r13a_flip.txt` | **反事实翻转（期望 AssertionError）**：FLIP-T2 `expected 'deleted' not to be 'deleted'` FAIL；FLIP-T3 `expected true to be false` FAIL ⇒ 判据非恒真、有区分力（scratch 文件跑毕已删） |
| `green_r13a_newtests.txt` | **GREEN（改后）**：3/3 通过（含 2000 文件窗口位移场景 4.18s） |
| `green2_r13a_newtests_final.txt` | **最终件复跑**（空白清理后）：r13a 3/3 + 既有 `sessionBaseline.test.ts` 17/17 = **20/20 全绿** |

## 5. 回归与静态

| 文件 | 内容 |
|------|------|
| `regression_r13a_idepanel.txt` | cherry main `src/main/services/idepanel`：**31 文件 / 321 测试全绿**（R12 基线 30/318 ⇒ +1 文件/+3 测试）|
| `typecheck_r13a_cherry.txt` | cherry `tsgo --noEmit -p tsconfig.node.json --composite false`：rc 0（零输出）|

## 6. 收口移交（主线程——需重启 dev）

- **脚本**：`r13a_closeout_verify.py`（前置 = 重启 dev 使主进程修复加载）。
- **预期（PASS 判据）**：
  ① 通用不变量：sessionDiff 清单中**不存在任何「磁盘仍存在」的 deleted 条目**（逐条 stat 交叉验证）；
  ② 目标文件 `20261007_模块0_F20B6C1停链压缩.md` 不得为 deleted（未变 → 应完全不出现；若期间被改 → 允许 modified）；
  ③ 正锚：`sandbox/相对论速览.md` 仍 added + diffable=true；
  ④ 输出 `r13a_live_postrestart.json`（全量条目留档）。
- 回归对照基线 = `r13a_live_prerestart.json`（5 条含假 deleted）。

## 7. 关键数字速记

- 窗口位移：新文件 #417 → 边界文件 #2000 → #2001（出窗）；manifest `truncated=true`（2000 条）。
- 假 deleted 文件三重反证：磁盘在 + 未变（MD5 全等）+ 快照在；复核后应判 unchanged（不入清单）。
- 修复语义变化：唯一一处 = 「扫描缺席 → deleted」改为「扫描缺席 → 磁盘复核（存在复判 / 真缺 deleted）」；
  IPC 形状零变；warn 显式登记救回（含 truncated 标志）。
- 主进程改动文件 SHA256：`sessionBaseline.ts` = `272C5039FBF9A41FA668375DBFC40A0284959986D6E183EDB6F4AA6D5D8134B6`；
  新增测试 `sessionBaseline.r13a.test.ts` = `068DF75597A8A395B33913709C3AEFD7CE29F2339CF80A02321B10725EEAA212`。
