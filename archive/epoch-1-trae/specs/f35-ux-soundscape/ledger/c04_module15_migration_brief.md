# f35 · C-04 20 音资产迁入独立模块（模块15_音景资产）

> **授权**：人类裁决 **C-04**（合成原创音资产单独成模块；含成品 + py 复现脚本 + 说明文档/声音设计理念；接线以性能好为准）。
> **边界**：不改音频语义（逐字节不变）；不跑 live；不写 `public/**`、`current-note`、`DECISION_SHEET`；不碰共享核/桥。
> **性质**：资产迁移 + 文档 + 接线。**不宣称 F35 闭合；不代人类逐音听感审批（W9）。**

## 〇、三段交接

| 段 | 内容 |
|---|---|
| (1) 过程 | 建 `modules/模块15_音景资产/` → 复制 20 WAV + manifest + notices + gen 脚本 + requirements → 写 README/设计理念 → `catalog.ts` 20 条静态导入改指模块15 → 删除 cherry 旧资产目录与旧生成脚本 → typecheck:web + 单测 + 静态校验。 |
| (2) 状态 | **本叶动作 = 已完成（叶级）**；F35 未闭合（W9 听感未做）。 |
| (3) 结果 | 资产单一真相源在模块15；cherry 构建期静态消费；36 单测 PASS；字节/哈希 20/20 一致。 |

## 一、模块结构（`modules/模块15_音景资产/`）

```
README.md / DESIGN_PHILOSOPHY.md / THIRD_PARTY_NOTICES.md / requirements.txt / manifest.json
scripts/gen_soundscape.py
assets/audio/{f35_*.wav ×20, manifest.json, THIRD_PARTY_NOTICES.md}
```

- 20 WAV：PCM16 / 单声道 / 44.1kHz；总 ≈480KB；SHA-256 **20/20 与 manifest 一致**（音频语义未变）。
- 复现：`pytheory==0.57.13 + numpy==2.3.1 + scipy==1.16.0`（构建期，非运行时）。
- 设计理念：`DESIGN_PHILOSOPHY.md`（三类响度分层 / 自有 ADSR / 可复现 / 防骚扰 / 不改语义边界）。

## 二、接线（性能优先，依据实测配置）

- 消费者：`cherry-studio-v1.9/src/renderer/src/services/soundscape/catalog.ts`。
- 方式：**Vite `?url` 静态导入** 20 条，指向模块15 `assets/audio/f35_*.wav`；**构建期打包/哈希，零运行时网络请求**。
- 可行性：cherry renderer 的 `electron.vite.config.ts` `server.fs.allow` 已含 `resolve('../modules')`（模块8/9/10/12/13 同构先例），本路径在允许范围，**无需新增构建面授权**。
- 单一真相源：删除 cherry `assets/audio/f35/` 副本与 `scripts/f35/gen_soundscape.py`，避免双源漂移。

## 三、验证

| 检查 | 结果 | 证据 |
|---|---|---|
| `typecheck:web` | **exit 0** | 直接执行（run_pnpm.py） |
| f35 音景单测（经 F40） | **PASS 36/36（8 files）** | `test_reports/f35/w4p4/f40_run_c04/**`（run `20261108T162711Z_18472`） |
| 模块15 结构/哈希/接线静态校验 | **PASS 18/18** | `test_reports/f31/f31a_removal_batch2/verify_c04/**`（`all_ok=true`） |
| 20 WAV SHA-256 vs manifest | 20/20 一致 | 同上 `assets:sha256-matches-manifest` |
| catalog 20 导入可解析且指向模块15 | PASS | 同上 |

## 四、未落 / 残余

1. **人类逐音听感 / 默认 100% / chatbox 品牌泄漏（W9）**：未做，**执行者不代批**。
2. **集成/UI 静态类型**：本轮未重跑（f35 既有 `BLOCKED(resource)` 状态不变）；本轮只跑 `typecheck:web` 全量 renderer + f35 单测。
3. i18n 面板文案仍为中文 literal（沿用现状）。
4. 资产听感/响度若需调整，属**新声音设计**，须重新生成 + 对哈希 + W9 审批，不得以搬迁为名偷改。

## 五、回退

- 资产：从模块15 复制回 `cherry-studio-v1.9/src/renderer/src/assets/audio/f35/`；恢复 `scripts/f35/gen_soundscape.py` 与本文件对应旧路径；
- catalog：把 20 条导入前缀改回 `../../assets/audio/f35/`。
- 音频二进制由 manifest SHA 锁定，可逐音核对。

## 六、wall

typecheck:web + f35 单测（F40 wall 3.1s）+ 静态校验；无 live/核/桥/浏览器。
