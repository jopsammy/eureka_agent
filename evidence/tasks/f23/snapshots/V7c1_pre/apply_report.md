# V7c-1 apply report

## renames

- s0202-generating-stable-mocks -> S2-generating-stable-mocks
- s0203-topology-based-module-splitting -> S3-topology-based-module-splitting
- s0401-safe-file-writing -> S4-safe-file-writing
- s0402-frontend-triple-gate -> S5-multi-evidence-closure
- s0601-adapting-contract-changes -> S7-adapting-contract-changes
- s0602-scanning-technical-debt -> S7-scanning-technical-debt
- cross-branch-coordination -> M4-tenstoneheartslaws
- popper-sword -> M1-popper-sword
- popper-sword-coding -> M2-popper-sword-coding
- popper-sword-agent -> M3-popper-sword-agent
- anchor-purification -> X1-anchor-purification
- acp-skill-creator-6-1 -> X2-acp-skill-creator
- geass-contract-forge -> G1-geass-contract-forge
- homura-agentsmd-forge -> G2-homura-agentsmd-forge

## replacements (file: token xN)

- README.md: `acp-skill-creator-6-1`x1, `anchor-purification`x1, `cross-branch-coordination`x1, `geass-contract-forge`x1, `homura-agentsmd-forge`x1, `popper-sword`x1, `popper-sword-agent`x1, `popper-sword-coding`x1, `s0202`x1, `s0203`x1, `s0401`x1, `s0402-frontend-triple-gate`x1, `s0601`x1, `s0602`x1
- rules/rules-0.md: `geass-contract-forge`x1, `s0402`x1
- rules/rules-1.md: `acp-skill-creator-6-1`x1, `anchor-purification`x1, `cross-branch-coordination`x1, `geass-contract-forge`x1, `homura-agentsmd-forge`x1, `popper-sword`x1, `s0202`x3, `s0203`x2, `s0401`x2, `s0402`x4, `s0601`x2, `s0602`x3
- rules/rules-2.md: `s0601`x3
- rules/rules-3.md: `s0202`x1
- rules/rules-4.md: `s0601`x1
- rules/rules-5.md: `anchor-purification`x2, `geass-contract-forge`x1, `homura-agentsmd-forge`x1
- rules/rules-6.md: `s0401`x2
- rules/rules-7.md: `cross-branch-coordination`x1, `geass-contract-forge`x2, `homura-agentsmd-forge`x2, `s0601`x1
- skills/S2-generating-stable-mocks/SKILL.md: `geass-contract-forge`x1, `s0202`x1, `s0202-generating-stable-mocks`x2, `s0601`x1
- skills/S3-topology-based-module-splitting/SKILL.md: `s0203`x1, `s0203-topology-based-module-splitting`x2
- skills/S4-safe-file-writing/SKILL.md: `s0401`x1, `s0401-safe-file-writing`x2, `s0601`x1
- skills/S5-multi-evidence-closure/SKILL.md: `popper-sword`x1, `s0402`x6, `s0402-frontend-triple-gate`x3
- skills/S7-adapting-contract-changes/SKILL.md: `geass-contract-forge`x1, `s0202`x1, `s0203`x1, `s0401`x1, `s0601`x3, `s0601-adapting-contract-changes`x2
- skills/S7-scanning-technical-debt/SKILL.md: `s0602`x1, `s0602-scanning-technical-debt`x2
- skills/G1-geass-contract-forge/SKILL.md: `geass-contract-forge`x2
- skills/G1-geass-contract-forge/references/变更适配卡.md: `geass-contract-forge`x1
- skills/G1-geass-contract-forge/references/契约格式卡.md: `geass-contract-forge`x1, `s0601`x1
- skills/G1-geass-contract-forge/references/替身规范卡.md: `geass-contract-forge`x1
- skills/G2-homura-agentsmd-forge/SKILL.md: `homura-agentsmd-forge`x3
- skills/G2-homura-agentsmd-forge/references/稽核口径.md: `homura-agentsmd-forge`x1
- skills/G2-homura-agentsmd-forge/references/自我认知生成规范.md: `homura-agentsmd-forge`x1
- skills/M1-popper-sword/SKILL.md: `popper-sword`x3, `popper-sword-agent`x2, `popper-sword-coding`x4
- skills/M2-popper-sword-coding/SKILL.md: `popper-sword`x3, `popper-sword-agent`x2, `popper-sword-coding`x2
- skills/M3-popper-sword-agent/SKILL.md: `popper-sword`x3, `popper-sword-agent`x4, `popper-sword-coding`x2
- skills/M4-tenstoneheartslaws/SKILL.md: `cross-branch-coordination`x2
- skills/M4-tenstoneheartslaws/skill-canvas.md: `acp-skill-creator-6-1`x1, `cross-branch-coordination`x1
- skills/M4-tenstoneheartslaws/references/01_protocol.md: `s0401`x1, `s0601`x2
- skills/M4-tenstoneheartslaws/references/04_stress-test.md: `popper-sword`x3, `popper-sword-agent`x2
- skills/M4-tenstoneheartslaws/references/05_case-replay-F20F19.md: `popper-sword`x1, `popper-sword-agent`x1
- skills/X1-anchor-purification/SKILL.md: `anchor-purification`x4, `s0602`x2
- skills/X1-anchor-purification/skill-canvas.md: `anchor-purification`x3, `s0602`x1
- skills/X1-anchor-purification/references/craft-anchor-purification.md: `popper-sword`x1
- skills/X1-anchor-purification/references/write-safety-and-routing.md: `anchor-purification`x2
- skills/X1-anchor-purification/scripts/selftest.py: `anchor-purification`x3
- skills/X2-acp-skill-creator/SKILL.md: `acp-skill-creator-6-1`x1
- skills/X2-acp-skill-creator/README.md: `s0402`x1
- skills/X2-acp-skill-creator/references/description-four-factor-guide.md: `s0202`x1, `s0203`x2, `s0402`x7, `s0602`x2
- skills/X2-acp-skill-creator/references/stress-test-environment-guide.md: `s0202`x1, `s0203`x1, `s0401`x2, `s0402`x7, `s0601`x1, `s0602`x1
- skills/s0201-generating-global-contracts/SKILL.md: `geass-contract-forge`x1, `s0202`x3, `s0203`x3, `s0601`x2
- skills/s0301-generating-agent-rules/SKILL.md: `homura-agentsmd-forge`x1, `s0203`x2, `s0401`x2