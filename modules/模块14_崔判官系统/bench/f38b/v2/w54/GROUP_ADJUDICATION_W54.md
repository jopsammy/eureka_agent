# W54 · 策略 X 的密度-保护前沿与闭环收敛 — group lead 裁决

> 裁决人：W54 中层 / group lead。对象：叶1 闸门包（DP 不变式 `realised == C` 在饱和格不成立）+ 叶2 观察（threshold docstring 陈旧）。
> 召回：`G0-zero-mask-meta-discipline-ritual` · `M4-ringofamphoreus` · `cross-branch-coordination`（共享面只读）。

## 裁决 A（采纳）：DP 允许返回 `≤ C` 点

**现象**：`instrument._dp_inclusive` 在“少于 C 点即可满覆盖（protection=1.0）”时返回 `best_m < C`，故 `realised < C`；叶1 记录 low 68/120、medium 67/120、high 68/120 格出现差异，且**全部差异格 protection=1.0**；补至 exact C 后 protection delta=0（覆盖已饱和）。

**裁决**：采纳**选项 A**——把不变式解读为 DP 的 `realised ≤ C`，并令 `density = realised / n`。
理由：
1. W54 目标是“给定 d，用**最低密度**达到给定保护”。饱和格用更少点达到同一 protection，正是目标所要求的**最小密度**；强制补到 exact C 只会抬高密度、保护不变，反而污染帕累托前沿。
2. 亚满区域（protection<1）`realised == C` 恒成立（叶1 已逐格核对），前沿在保护未饱和区未被污染。
3. 该裁决不修改 `instrument.py`，不改变任何数字；仅更正组级口径的字面不变式。

**残余登记（accepted residual）**：oracle/spacing 的“达到 0.90/0.95 所需密度”在 d=10 等饱和区由粗密度网格插值而来，存在 ±1 网格步的分辨率噪声（例如 medium d=10 出现 spacing 0.071 < oracle 0.082 的插值反转；二者在满保护处均=1.0，差异为网格伪影，不作策略优劣结论）。

## 技术观察（非裁决项）

- `threshold_place` docstring 仍写“不保护自身”，而 `loss_vector` / `loss_matrix` 按 W54 冻结定义实现“含自身”（d=0 稠密保护=1 所强制）。行为正确，docstring 陈旧；不改 instrument（避免触冻），在本文件登记。
- `qtilt_p` 高密度目标（0.8/0.9/1.0）因 `p∈[0,1]` clip 实测 realised≈0.65/0.68/0.69，为该策略自身上界，informational。
