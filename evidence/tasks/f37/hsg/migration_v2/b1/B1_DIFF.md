# B1 DIFF — source v1 header vs staged v2 header

> Header-only. Body bytes are asserted equal by `b1_validate.py`; `body_hash` is recomputed, not rewritten.

## converge-s3a-runtime

- source: `test_reports/f37/hsg/h14/documents/converge-s3a-runtime.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/converge-s3a-runtime.md`
- source sha256: `sha256:805c91eacf729642c0c1e7106465d1f1f0d89f326adc736aff1dd9b54b01b443`
- staging sha256: `sha256:e6325879f49f937fd02bb14a48f0e6a2546b295bb7e9435b2575a9389acde61b`
- body_hash (unchanged): `sha256:81a23a1e96c60bb459247fcd885497decbe82e984484c5bb016375fe8446737b`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "S3a-runtime 已正式闭合（2026-08-21）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.converge-s3a-runtime" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:81a23a1e96c60bb459247fcd885497decbe82e984484c5bb016375fe8446737b" | "sha256:81a23a1e96c60bb459247fcd885497decbe82e984484c5bb016375fe8446737b" |
| `authority` | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:983588dd30e8d1719a00fe6162ed5237a4f9e18d3da9ea5e26c7ef6eccf9c96b"} | {"dependency": "sha256:983588dd30e8d1719a00fe6162ed5237a4f9e18d3da9ea5e26c7ef6eccf9c96b"} |
| `relations` | [] (absent) | [] **← changed** |

## converge-s45-render-alignment

- source: `test_reports/f37/hsg/h14/documents/converge-s45-render-alignment.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/converge-s45-render-alignment.md`
- source sha256: `sha256:1fe681c56f579ec2d6d3bcd3d8376ebaa3d50c43a0491f2a47f3dce14f0a7996`
- staging sha256: `sha256:a35de40390630670580f479dcec7bc8677fc1807658ae750da3692746aede1ee`
- body_hash (unchanged): `sha256:a55acfff70538141baf4bbcf07b6cd3fdb4522f76ffaae6a918279542931f08f`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "本伞（converge-s45-render-alignment）已于 2026-10-13 冷藏收纳（人类批准）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.converge-s45-render-alignment" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:a55acfff70538141baf4bbcf07b6cd3fdb4522f76ffaae6a918279542931f08f" | "sha256:a55acfff70538141baf4bbcf07b6cd3fdb4522f76ffaae6a918279542931f08f" |
| `authority` | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:b30b9e2acf059c5989566fbe46464bee1d10e7843d0233d222d7ef9d111477bf"} | {"dependency": "sha256:b30b9e2acf059c5989566fbe46464bee1d10e7843d0233d222d7ef9d111477bf"} |
| `relations` | [] (absent) | [] **← changed** |

## converge-s45-unified

- source: `test_reports/f37/hsg/h14/documents/converge-s45-unified.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/converge-s45-unified.md`
- source sha256: `sha256:7ecc39ad12ae5f3596c7c21ed290f705e24f08207b63c5ea996c0c23dbcca8ab`
- staging sha256: `sha256:0868bc6bc58b5a36172ee5315546ccb7c5279170cac147d920e6bad6d1c9913f`
- body_hash (unchanged): `sha256:f02adee295e051cf8724561a21cd3c22e464d4b1a1206ccd21da31c4a4958593`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "状态 = 已闭合（2026-10-13 人类裁决「S4.5正式全部闭合」= MVP-1 达成）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.converge-s45-unified" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:f02adee295e051cf8724561a21cd3c22e464d4b1a1206ccd21da31c4a4958593" | "sha256:f02adee295e051cf8724561a21cd3c22e464d4b1a1206ccd21da31c4a4958593" |
| `authority` | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:4e28d661e0659985d7a933d3aea82f58741f4d0f2aa54f4f3673899481d041de"} | {"dependency": "sha256:4e28d661e0659985d7a933d3aea82f58741f4d0f2aa54f4f3673899481d041de"} |
| `relations` | [] (absent) | [] **← changed** |

## f10-website-progress-tree

- source: `test_reports/f37/hsg/h14/documents/f10-website-progress-tree.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f10-website-progress-tree.md`
- source sha256: `sha256:34c1550c93e35f742b195ef9a6f5df51c011d4ba9d09dca16c363e1827ffb795`
- staging sha256: `sha256:3099146326295786a47cf2ba2a7ff8e884241afe353c757868669c4e5ef2f103`
- body_hash (unchanged): `sha256:5d0e02b9b2ed03170fbb1dd80450f5cbc2cb1e976e7d837a06fc1f3705b1d56f`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "已闭合（2026-09-20 人类裁决：F10 支线项目内闭合；施工侧验收通过 + 本仓零运行时改动）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f10-website-progress-tree" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:5d0e02b9b2ed03170fbb1dd80450f5cbc2cb1e976e7d837a06fc1f3705b1d56f" | "sha256:5d0e02b9b2ed03170fbb1dd80450f5cbc2cb1e976e7d837a06fc1f3705b1d56f" |
| `authority` | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:90a0a0603e12c2e77d5f0532f3288a7c82ef14776668a71c62cea2c9a402d88f"} | {"dependency": "sha256:90a0a0603e12c2e77d5f0532f3288a7c82ef14776668a71c62cea2c9a402d88f"} |
| `relations` | [] (absent) | [] **← changed** |

## f12-anchor-system

- source: `test_reports/f37/hsg/h14/documents/f12-anchor-system.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f12-anchor-system.md`
- source sha256: `sha256:1ba9cbf9659a869d088001f94fbc311dc9556acd569bfcbda599e50db7835913`
- staging sha256: `sha256:4f8f7f65bcd752a66501699f3d247bebc5ee1f9654feea817dbda5aeef65ca91`
- body_hash (unchanged): `sha256:1b60b61b918b49c7c0a66d07be0a1f4cace12abe089a3f60f8993f1650c2bc20`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "**已闭合**——**已闭合** = T0 前置 / T1 理论总纲 / T2 + T11.4 `rules-8` …" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f12-anchor-system" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:1b60b61b918b49c7c0a66d07be0a1f4cace12abe089a3f60f8993f1650c2bc20" | "sha256:1b60b61b918b49c7c0a66d07be0a1f4cace12abe089a3f60f8993f1650c2bc20" |
| `authority` | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:543f516f0bb4b6fa7496a49b0f8b7d5d3d08533cac82664393912d095141c5a9"} | {"dependency": "sha256:543f516f0bb4b6fa7496a49b0f8b7d5d3d08533cac82664393912d095141c5a9"} |
| `relations` | [] (absent) | [] **← changed** |

## f13-infra-sweep

- source: `test_reports/f37/hsg/h14/documents/f13-infra-sweep.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f13-infra-sweep.md`
- source sha256: `sha256:e1ea14e2bb1bce2fea9d2bfe3c49bfe19e6e383c7131b58449e152cebeef1122`
- staging sha256: `sha256:32d5fd2a8f78096d5fda15b4f5148bf2fd0c570a95e4b34f252361b1b1ba36c4`
- body_hash (unchanged): `sha256:e8205dccaa3875027098c9285034cfd56efd2a87fcac3916e9485bf5c3d8a0e2`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "**已闭合**（2026-09-30）——B0~B7.5 全闭合 + T9 收尾扩展批（E1~E30）+ T9-N 全批收口 + **T10′（E31~E37）七项全闭合**" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f13-infra-sweep" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:e8205dccaa3875027098c9285034cfd56efd2a87fcac3916e9485bf5c3d8a0e2" | "sha256:e8205dccaa3875027098c9285034cfd56efd2a87fcac3916e9485bf5c3d8a0e2" |
| `authority` | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:b7c32263cca3b78553586d1ab3defdf7038fb08299269511d82c7f58a28027e1"} | {"dependency": "sha256:b7c32263cca3b78553586d1ab3defdf7038fb08299269511d82c7f58a28027e1"} |
| `relations` | [] (absent) | [] **← changed** |

## f14-session-abstraction

- source: `test_reports/f37/hsg/h14/documents/f14-session-abstraction.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f14-session-abstraction.md`
- source sha256: `sha256:7404c7923ddfc1c618580092c78ffcc1050e58ab50979be9cd46736b8592e680`
- staging sha256: `sha256:5693865697f115bb1665e84832896ce2b46692fc9edd87688822768be7e26dd1`
- body_hash (unchanged): `sha256:137726f695f2b772bde3fb4609bc619557c380bfbbd47c863146f8028347ca65`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "F14 主体 + F14d 全支线 = 人类批准闭合（2026-10-04）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f14-session-abstraction" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:137726f695f2b772bde3fb4609bc619557c380bfbbd47c863146f8028347ca65" | "sha256:137726f695f2b772bde3fb4609bc619557c380bfbbd47c863146f8028347ca65" |
| `authority` | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:b62a9cf3649b17481bc3e63a2687a4167978a03c646bbf3230460764c98b0bb7"} | {"dependency": "sha256:b62a9cf3649b17481bc3e63a2687a4167978a03c646bbf3230460764c98b0bb7"} |
| `relations` | [] (absent) | [] **← changed** |

## f16-human-viewpoint-livetest

- source: `test_reports/f37/hsg/h14/documents/f16-human-viewpoint-livetest.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f16-human-viewpoint-livetest.md`
- source sha256: `sha256:7f450739ddf79ecf34c0c20465190c236121bb6d593413e5616fd727b4676f60`
- staging sha256: `sha256:159b50a15da0a7fb9ed60b5e2ea0fb8eda7732218a36d290f0164b67813ee73d`
- body_hash (unchanged): `sha256:95044bf3970145967ef0b9e42397714132d20f83e7c70a9aea1708751b615147`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "**已闭合（2026-10-05 人类复呈终审批准）**——E1~E6 全过（J1~J6）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f16-human-viewpoint-livetest" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:95044bf3970145967ef0b9e42397714132d20f83e7c70a9aea1708751b615147" | "sha256:95044bf3970145967ef0b9e42397714132d20f83e7c70a9aea1708751b615147" |
| `authority` | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:8ef42d683d62f03be4723f8d7da0aea3e42545bbd07a0c4932c668ec4a935a6e"} | {"dependency": "sha256:8ef42d683d62f03be4723f8d7da0aea3e42545bbd07a0c4932c668ec4a935a6e"} |
| `relations` | [] (absent) | [] **← changed** |

## f17-core-render-consistency

- source: `test_reports/f37/hsg/h14/documents/f17-core-render-consistency.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f17-core-render-consistency.md`
- source sha256: `sha256:0d382868e5737e3d03b9342f527bf50e49c1429b2f775c8886f4f132f333e000`
- staging sha256: `sha256:9d4f5fda3d84c9ff7250e0e39cec07027cf7aa2609720906af5f716a1260c6ad`
- body_hash (unchanged): `sha256:0f0a4cadf20f64cfaa6291f8395089cb0750e4453f5475ee9314c25e6fe32869`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "**已闭合（F17 支线，2026-10-09 人类批准「门口保留，锚点对齐，批准闭合 F17」）**" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f17-core-render-consistency" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:0f0a4cadf20f64cfaa6291f8395089cb0750e4453f5475ee9314c25e6fe32869" | "sha256:0f0a4cadf20f64cfaa6291f8395089cb0750e4453f5475ee9314c25e6fe32869" |
| `authority` | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:bda48221ec7ac0948d08b03feddfc0723012d39b6ee9c07c68eb6199c34c87cc"} | {"dependency": "sha256:bda48221ec7ac0948d08b03feddfc0723012d39b6ee9c07c68eb6199c34c87cc"} |
| `relations` | [] (absent) | [] **← changed** |

## f18-delegation-area-presentation

- source: `test_reports/f37/hsg/h14/documents/f18-delegation-area-presentation.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f18-delegation-area-presentation.md`
- source sha256: `sha256:0139b660cf8148a2bd11d45ecef0d0defb8ddf1f0ea06145c5c0267696deb2fd`
- staging sha256: `sha256:ed2e8d7433f30a5fe45d06df9c0a5614c6bcad6dcc94ce4ef99d2b864da18527`
- body_hash (unchanged): `sha256:a7e54bc26e3856f501710a2b4d8ff022b191fe1b3bd9de9e3173b60944831128`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "**已闭合（2026-10-05 人类终审 [V]）**——CP-F18-1~4 全达成" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f18-delegation-area-presentation" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:a7e54bc26e3856f501710a2b4d8ff022b191fe1b3bd9de9e3173b60944831128" | "sha256:a7e54bc26e3856f501710a2b4d8ff022b191fe1b3bd9de9e3173b60944831128" |
| `authority` | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:558b41dac5e7544c0f7d81223621a486e2adb05080a2ff7c12b188d46d947d85"} | {"dependency": "sha256:558b41dac5e7544c0f7d81223621a486e2adb05080a2ff7c12b188d46d947d85"} |
| `relations` | [] (absent) | [] **← changed** |

## f19-delegation-state-lifecycle

- source: `test_reports/f37/hsg/h14/documents/f19-delegation-state-lifecycle.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f19-delegation-state-lifecycle.md`
- source sha256: `sha256:d001426c7e2d1a16506ba5a84ca7c79850fc690445a82db704a77a505109303d`
- staging sha256: `sha256:3179c951e78e355675772aeabd4efa2595bac14a375f0de68c2560bd1e2a6bf8`
- body_hash (unchanged): `sha256:dc0a62624588275acd526fbafe3972c9d60ebe733e7bfa6a2f5988f11a1f954e`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "**已闭合（2026-10-07 人类终裁「批准闭合」）**" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f19-delegation-state-lifecycle" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:dc0a62624588275acd526fbafe3972c9d60ebe733e7bfa6a2f5988f11a1f954e" | "sha256:dc0a62624588275acd526fbafe3972c9d60ebe733e7bfa6a2f5988f11a1f954e" |
| `authority` | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:9546e50be9d90aeb6e816d315eade721428d89c97aa7c7cce59bbb7c7565f657"} | {"dependency": "sha256:9546e50be9d90aeb6e816d315eade721428d89c97aa7c7cce59bbb7c7565f657"} |
| `relations` | [] (absent) | [] **← changed** |

## f20-abort-and-subagent-tooling

- source: `test_reports/f37/hsg/h14/documents/f20-abort-and-subagent-tooling.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f20-abort-and-subagent-tooling.md`
- source sha256: `sha256:b29fcc0569926addb9d83cf46e8c207b1879bde545cb18bb2bb50a341269faed`
- staging sha256: `sha256:8396d1de3540fe12af6bd39ca70aa4047afff72165edb8614ebac176f3270583`
- body_hash (unchanged): `sha256:e98e9c8fe1739b029ac6b8e0b7867672b7601dcfd4e74ae7a53a78ae386f7302`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "已闭合（2026-10-10 人类批准闭合〔含协同〕）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f20-abort-and-subagent-tooling" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:e98e9c8fe1739b029ac6b8e0b7867672b7601dcfd4e74ae7a53a78ae386f7302" | "sha256:e98e9c8fe1739b029ac6b8e0b7867672b7601dcfd4e74ae7a53a78ae386f7302" |
| `authority` | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:63eea43bdcb5dfdb8e24f44ef031d4b1430dc9b15bb5d3dacf786a6007f02721"} | {"dependency": "sha256:63eea43bdcb5dfdb8e24f44ef031d4b1430dc9b15bb5d3dacf786a6007f02721"} |
| `relations` | [] (absent) | [] **← changed** |

## f21-ide-workbench

- source: `test_reports/f37/hsg/h14/documents/f21-ide-workbench.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f21-ide-workbench.md`
- source sha256: `sha256:a38fdc1010b5c081ab5bf42f3e966d18643db611d487e173af5e0e9ba9af7758`
- staging sha256: `sha256:bcdf2d8fe0da30f9d57b143630141631c304b4cffdc23a96dd849220b45ca780`
- body_hash (unchanged): `sha256:f3c74f187536845b29c71745ba696cdf6a83e3d8f681d741bea358fc2f94b76a`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "已闭合（2026-10-12 人类批准「F21批准闭合」）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f21-ide-workbench" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:f3c74f187536845b29c71745ba696cdf6a83e3d8f681d741bea358fc2f94b76a" | "sha256:f3c74f187536845b29c71745ba696cdf6a83e3d8f681d741bea358fc2f94b76a" |
| `authority` | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:e5c8795068fcfa912d399b41a7de462f903e4085231ae70777af220db499e47c"} | {"dependency": "sha256:e5c8795068fcfa912d399b41a7de462f903e4085231ae70777af220db499e47c"} |
| `relations` | [] (absent) | [] **← changed** |

## f22-cross-branch-coordination

- source: `test_reports/f37/hsg/h14/documents/f22-cross-branch-coordination.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f22-cross-branch-coordination.md`
- source sha256: `sha256:f9436738a1b5b179bb42cdf0d7de0754128a51df18666af955f113258e6fb45e`
- staging sha256: `sha256:8d9b339912493331d8f592e2157311245161a8348f448525edcaf5a43ae3b392`
- body_hash (unchanged): `sha256:b212a1f754adc66dcb191b9d4abc66becc954f72fd247c970ab1905f77723516`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "已闭合（2026-10-08 人类闭合裁决：暂无法证伪 + 基本行为纪律符合基本意图" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f22-cross-branch-coordination" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:b212a1f754adc66dcb191b9d4abc66becc954f72fd247c970ab1905f77723516" | "sha256:b212a1f754adc66dcb191b9d4abc66becc954f72fd247c970ab1905f77723516" |
| `authority` | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:124b3486f5c8948d1f4bffe4d89a9d09f16beb014b8d4e1d41707a2280cdcb26"} | {"dependency": "sha256:124b3486f5c8948d1f4bffe4d89a9d09f16beb014b8d4e1d41707a2280cdcb26"} |
| `relations` | [] (absent) | [] **← changed** |

## f23-ac-paradigm-migration

- source: `test_reports/f37/hsg/h14/documents/f23-ac-paradigm-migration.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f23-ac-paradigm-migration.md`
- source sha256: `sha256:997e3e84da5ee54638d97e791fe1ccb16a9e1d6a42254608851cf29853619b7e`
- staging sha256: `sha256:386ff430cc40c1dfb6614abb95e108dcc81287e98f5136ccd06be1f33afbaf36`
- body_hash (unchanged): `sha256:d2ba9cd2fef46f64a8fc4b049ed6b4b523b5e442704792a3bb2ff645acb4df07`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "已闭合（2026-10-17 人类批准「批准F23正式闭合」）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f23-ac-paradigm-migration" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:d2ba9cd2fef46f64a8fc4b049ed6b4b523b5e442704792a3bb2ff645acb4df07" | "sha256:d2ba9cd2fef46f64a8fc4b049ed6b4b523b5e442704792a3bb2ff645acb4df07" |
| `authority` | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:1a169ca46090e283967e393997178d8d1188bca6e26682f719ea96b1245551e4"} | {"dependency": "sha256:1a169ca46090e283967e393997178d8d1188bca6e26682f719ea96b1245551e4"} |
| `relations` | [] (absent) | [] **← changed** |

## f24-beta-final-freeze

- source: `test_reports/f37/hsg/h14/documents/f24-beta-final-freeze.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f24-beta-final-freeze.md`
- source sha256: `sha256:072332b4900cd534314f336231bbc8d1d2d2761ee77c6fe061c66952cd200237`
- staging sha256: `sha256:e498a221e9f772816df9b813117c94b3d33d72e465b47f4f2482ec9172bc5e48`
- body_hash (unchanged): `sha256:7dd04ae63e40643268ac23afc6a80c26566e7287a384b7f470e120c7fcfc67a4`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "evidence" | "evidence" |
| `asserted_status` | "unverified" | "预留 / 未启动（2026-10-21 人类终裁登记）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f24-beta-final-freeze" | null **← changed** |
| `status` | "unverified" | "unverified" |
| `body_hash` | "sha256:7dd04ae63e40643268ac23afc6a80c26566e7287a384b7f470e120c7fcfc67a4" | "sha256:7dd04ae63e40643268ac23afc6a80c26566e7287a384b7f470e120c7fcfc67a4" |
| `authority` | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:a37efc90e269ce8e65027f7e28bd18ed26e81385337d4b8a9b072c0ca25dea5d"} | {"dependency": "sha256:a37efc90e269ce8e65027f7e28bd18ed26e81385337d4b8a9b072c0ca25dea5d"} |
| `relations` | [] (absent) | [] **← changed** |

## f24-dual-channel-suite

- source: `test_reports/f37/hsg/h14/documents/f24-dual-channel-suite.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f24-dual-channel-suite.md`
- source sha256: `sha256:b4cf302c4a34d0f139b603c5baca29b9477b72f4f9493d3f375d619feb968cf9`
- staging sha256: `sha256:bff77ec85408c80b82c539b79d1688ebd219bfb1d7919ac6267651abc8929ecd`
- body_hash (unchanged): `sha256:dd9f11abb2d90ed53ad3319d69da9e299955f3c19bb23735f117c3bd794c396e`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "条件闭合（2026-10-21 人类终裁）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f24-dual-channel-suite" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:dd9f11abb2d90ed53ad3319d69da9e299955f3c19bb23735f117c3bd794c396e" | "sha256:dd9f11abb2d90ed53ad3319d69da9e299955f3c19bb23735f117c3bd794c396e" |
| `authority` | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:c6d8193c565b1847aa30bbec7cdc218925e41da5c82c6341f0d3429202e668f7"} | {"dependency": "sha256:c6d8193c565b1847aa30bbec7cdc218925e41da5c82c6341f0d3429202e668f7"} |
| `relations` | [] (absent) | [] **← changed** |

## f25-eureka-planning-system

- source: `test_reports/f37/hsg/h14/documents/f25-eureka-planning-system.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f25-eureka-planning-system.md`
- source sha256: `sha256:160f81f21c8d260e640c69713aaf99d1ec2390db06a2474a54aff6754b09b45b`
- staging sha256: `sha256:6d5e15b51c46372b15a69410c63943827d8cf38492e299f5d4b57c1fb4845655`
- body_hash (unchanged): `sha256:61222bf10970e67dcf446ba54b2d5f8fb3c9f75fcb274b07770c1347df82a1da`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "evidence" | "evidence" |
| `asserted_status` | "pending" | "三值：四锚 = `未闭合`（v2 已修正）。" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f25-eureka-planning-system" | null **← changed** |
| `status` | "declared" | "declared" |
| `body_hash` | "sha256:61222bf10970e67dcf446ba54b2d5f8fb3c9f75fcb274b07770c1347df82a1da" | "sha256:61222bf10970e67dcf446ba54b2d5f8fb3c9f75fcb274b07770c1347df82a1da" |
| `authority` | {"kind": "gn004", "actor": "gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "gn004", "actor": "gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:babfee1609c06d437890be6b81f1a88e523e39a9ab1aa9534ccafc15afaa4b15"} | {"dependency": "sha256:babfee1609c06d437890be6b81f1a88e523e39a9ab1aa9534ccafc15afaa4b15"} |
| `relations` | [] (absent) | [] **← changed** |

## f26-mode-switch-system

- source: `test_reports/f37/hsg/h14/documents/f26-mode-switch-system.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f26-mode-switch-system.md`
- source sha256: `sha256:70d4368e56310492504ae4ab668f7d13e212d877bc426b12a51378fa72245090`
- staging sha256: `sha256:c08a29ee1ac40095bcd5ae06201848dca357e9e0e427e039efe2942f9afac1e6`
- body_hash (unchanged): `sha256:128132285fb401e2797e2891a236be1dd6101f54baed8a7a0bede403213e6918`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "evidence" | "evidence" |
| `asserted_status` | "pending" | "**未闭合**（规划期；WP0~WP8 全部「未开始」；下一断面 = WP0 契约冻结核查 + [V] V3 门）。三值标记：`未闭合`。" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f26-mode-switch-system" | null **← changed** |
| `status` | "declared" | "declared" |
| `body_hash` | "sha256:128132285fb401e2797e2891a236be1dd6101f54baed8a7a0bede403213e6918" | "sha256:128132285fb401e2797e2891a236be1dd6101f54baed8a7a0bede403213e6918" |
| `authority` | {"kind": "gn004", "actor": "gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "gn004", "actor": "gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:6650f4bc1f90d7baf620eac4abd7a6515ba34ac6e3b6bb7ebe227067a8e081e7"} | {"dependency": "sha256:6650f4bc1f90d7baf620eac4abd7a6515ba34ac6e3b6bb7ebe227067a8e081e7"} |
| `relations` | [] (absent) | [] **← changed** |

## f27-agent-cluster-tree

- source: `test_reports/f37/hsg/h14/documents/f27-agent-cluster-tree.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f27-agent-cluster-tree.md`
- source sha256: `sha256:a921ba064d94811042d51d63fb3c98006471e25bf44526ffd3d71c874bc6f920`
- staging sha256: `sha256:03fc24d823fc9d0b218a1e95fda61f698b0c4b10a74d38c433442b532b096c94`
- body_hash (unchanged): `sha256:525c1ee84c2dc3f2b95a61dee79083fc02147df836f46aa8fa6285fca5dcdfaf`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "evidence" | "evidence" |
| `asserted_status` | "pending" | "**状态 = 未闭合**（**GN-004 T1 已执行 = 警示放行**；R0-M13 修订包已交付（G0-r2），GN-004 P0/P1 修复批已落，R0-M13 已闭合（警示放行级），R1~R5 未启动）" **← changed** |
| `generation` | 4 | 1 **← changed** |
| `supersedes` | "h14.task.f27-agent-cluster-tree" | null **← changed** |
| `status` | "declared" | "declared" |
| `body_hash` | "sha256:525c1ee84c2dc3f2b95a61dee79083fc02147df836f46aa8fa6285fca5dcdfaf" | "sha256:525c1ee84c2dc3f2b95a61dee79083fc02147df836f46aa8fa6285fca5dcdfaf" |
| `authority` | {"kind": "gn004", "actor": "gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "gn004", "actor": "gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:83896c6cb1cc066817a60a8b1154565506d8ec9ee4e710c46fcf78e3c74d27a8"} | {"dependency": "sha256:28d8b24ff40fc2805d77f3e065d7bbf92c1b549a9b5f0fafa8aa825aefcef1c6"} **← changed** |
| `relations` | [] (absent) | [] **← changed** |

## f28-capability-fusion

- source: `test_reports/f37/hsg/h14/documents/f28-capability-fusion.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f28-capability-fusion.md`
- source sha256: `sha256:dfdfda84f1bbc50256cc39a66f09ed292f96ada1970da318f9e049c75c54ebd9`
- staging sha256: `sha256:f0b8505e6719011a75e9c05f53d8b4a1968f9be873e2d5461e0d994777490757`
- body_hash (unchanged): `sha256:75f3ad8d1e78a09832b42d305f60cde4e14839dea0fce8ac47b56b4e921ac504`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "evidence" | "evidence" |
| `asserted_status` | "pending" | "**未闭合**（规划期；WP0~WP7 全部「未开始」；下一断面 = WP0 能力盘点与融汇设计 + [V] V2 判定门）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f28-capability-fusion" | null **← changed** |
| `status` | "declared" | "declared" |
| `body_hash` | "sha256:75f3ad8d1e78a09832b42d305f60cde4e14839dea0fce8ac47b56b4e921ac504" | "sha256:75f3ad8d1e78a09832b42d305f60cde4e14839dea0fce8ac47b56b4e921ac504" |
| `authority` | {"kind": "gn004", "actor": "gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "gn004", "actor": "gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:21fe216091d16baa3f00ee42c7f2aa20535f576852b997d58e8c11c9321f66fe"} | {"dependency": "sha256:21fe216091d16baa3f00ee42c7f2aa20535f576852b997d58e8c11c9321f66fe"} |
| `relations` | [] (absent) | [] **← changed** |

## f29-runtime-config

- source: `test_reports/f37/hsg/h14/documents/f29-runtime-config.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f29-runtime-config.md`
- source sha256: `sha256:aec45f9d62cf9d7f1d5789e55500eb54c673a17d2650a7776cf17dfd30446680`
- staging sha256: `sha256:ee3e2720a621d45ab1cd0a9dfdf6eda4f0663467f488130e2dd98b0db0de6e88`
- body_hash (unchanged): `sha256:473dbab90012098c8af01464e8d81a237b6bdc0035f714c93f01c73d3669e375`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "evidence" | "evidence" |
| `asserted_status` | "pending" | "**11 工作包均未开始执行**（下一断面 = V2 门 → WP0 → 波次执行）。三值：四锚 = `未闭合`（T1 已过）。" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f29-runtime-config" | null **← changed** |
| `status` | "declared" | "declared" |
| `body_hash` | "sha256:473dbab90012098c8af01464e8d81a237b6bdc0035f714c93f01c73d3669e375" | "sha256:473dbab90012098c8af01464e8d81a237b6bdc0035f714c93f01c73d3669e375" |
| `authority` | {"kind": "gn004", "actor": "gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "gn004", "actor": "gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:648408b4c667181887194ec4dcde8231daa83026f08785e39bd60b8178eac8df"} | {"dependency": "sha256:648408b4c667181887194ec4dcde8231daa83026f08785e39bd60b8178eac8df"} |
| `relations` | [] (absent) | [] **← changed** |

## f30-brand-presentation

- source: `test_reports/f37/hsg/h14/documents/f30-brand-presentation.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f30-brand-presentation.md`
- source sha256: `sha256:f4129e3537dd015b6f145597763395d8e46a435df23c5d8d10713af336a720c9`
- staging sha256: `sha256:b828a158c2d11c9b54d78f34a6f22b2edbb58a8dc2f7fc7740ad90f38b8d135b`
- body_hash (unchanged): `sha256:83fe10ce910c0a34a962fbd456d07e4dcfc99dd7231e3c986c8bc43026dce3a9`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "H1 终裁（2026-10-21）：f30 已闭合" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f30-brand-presentation" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:83fe10ce910c0a34a962fbd456d07e4dcfc99dd7231e3c986c8bc43026dce3a9" | "sha256:83fe10ce910c0a34a962fbd456d07e4dcfc99dd7231e3c986c8bc43026dce3a9" |
| `authority` | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:a0e5bd76be3cd36ed341c8a2126b7f6c9c7263c9f62376764b911d819f5a5876"} | {"dependency": "sha256:a0e5bd76be3cd36ed341c8a2126b7f6c9c7263c9f62376764b911d819f5a5876"} |
| `relations` | [] (absent) | [] **← changed** |

## f31-architecture-audit

- source: `test_reports/f37/hsg/h14/documents/f31-architecture-audit.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f31-architecture-audit.md`
- source sha256: `sha256:307665ed2eb46d548c7c7415374437546b1386725d92f8ea73758d8bc5ebc5ac`
- staging sha256: `sha256:3a610204f29104e565142ae70272773ad6079b0e35eda13d150b131a411f7e43`
- body_hash (unchanged): `sha256:978ab205f1a30ed951bc551f9c374e6bb82ff310ead9479b269b5152cb0f7206`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "四锚 + note：已闭合（审计范围；2026-10-21 人类终裁）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f31-architecture-audit" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:978ab205f1a30ed951bc551f9c374e6bb82ff310ead9479b269b5152cb0f7206" | "sha256:978ab205f1a30ed951bc551f9c374e6bb82ff310ead9479b269b5152cb0f7206" |
| `authority` | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:4c58c8e56090c4bf45e3aed7e294d4ec87a3afb6f917d4633ed9558a6d7b930a"} | {"dependency": "sha256:62c3b9a125c6a6134a38ea2157264d5710de48cc3b57b7383c99effdcc8fcb07"} **← changed** |
| `relations` | [] (absent) | [] **← changed** |

## f32-guidance-reconciliation

- source: `test_reports/f37/hsg/h14/documents/f32-guidance-reconciliation.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f32-guidance-reconciliation.md`
- source sha256: `sha256:93995e140cba70531335f8271eb47cff00de8ae269c49f85319f715a09ceea0c`
- staging sha256: `sha256:ce78acd8bb94da6b78285dcb8064f4065694042ded003c2ebbce35c7e4bd1d93`
- body_hash (unchanged): `sha256:3e959abcf2275d6491fd86c613943f96e6569040ea4a640ce034fd6d26f0de84`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "已闭合（2026-10-18 人类批准「批准F32闭合」）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f32-guidance-reconciliation" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:3e959abcf2275d6491fd86c613943f96e6569040ea4a640ce034fd6d26f0de84" | "sha256:3e959abcf2275d6491fd86c613943f96e6569040ea4a640ce034fd6d26f0de84" |
| `authority` | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:1f7181e1d86a308b17e3ecfe75e783bc112a0cfa315a112b9d14af5766515380"} | {"dependency": "sha256:1f7181e1d86a308b17e3ecfe75e783bc112a0cfa315a112b9d14af5766515380"} |
| `relations` | [] (absent) | [] **← changed** |

## f33-cherry-skill-harvest

- source: `test_reports/f37/hsg/h14/documents/f33-cherry-skill-harvest.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f33-cherry-skill-harvest.md`
- source sha256: `sha256:07a0935bdab79914a09d797b20b0007fbfe032afc0887a2ea7d69976532e46f9`
- staging sha256: `sha256:58fcd8972330aabe347d185317df14cf5fb90fca300c572a9ca614528fd27129`
- body_hash (unchanged): `sha256:3f8083c3f82362edd31386b2b00436119a3e00264d4ba7ed54a62582e195af1f`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "已闭合（H1 人类 2026-10-21 批准）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f33-cherry-skill-harvest" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:3f8083c3f82362edd31386b2b00436119a3e00264d4ba7ed54a62582e195af1f" | "sha256:3f8083c3f82362edd31386b2b00436119a3e00264d4ba7ed54a62582e195af1f" |
| `authority` | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:ac08385b07927528e9c336c3e5b3760915b24813b85072d975b21d38e395bef9"} | {"dependency": "sha256:ac08385b07927528e9c336c3e5b3760915b24813b85072d975b21d38e395bef9"} |
| `relations` | [] (absent) | [] **← changed** |

## f34-subagent-hang-guard

- source: `test_reports/f37/hsg/h14/documents/f34-subagent-hang-guard.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f34-subagent-hang-guard.md`
- source sha256: `sha256:58abe2aa6a1c89a473462ee258549bf1ab0ecb0186bd5c2642fb8eae445edc45`
- staging sha256: `sha256:abf64fcf915b261b4f6c9b94465b23a291bb3fbe810d8bf75185d1120787d932`
- body_hash (unchanged): `sha256:ab591e82fe0c32dcfd6cad7018f7eb70aca7f476596862ff90977b26171aa418`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "evidence" | "evidence" |
| `asserted_status` | "pending" | "CP-f34-final \| W1-β 联合收口 \| 未闭合" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f34-subagent-hang-guard" | null **← changed** |
| `status` | "declared" | "declared" |
| `body_hash` | "sha256:ab591e82fe0c32dcfd6cad7018f7eb70aca7f476596862ff90977b26171aa418" | "sha256:ab591e82fe0c32dcfd6cad7018f7eb70aca7f476596862ff90977b26171aa418" |
| `authority` | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:5a3112048b6f7eab17f113b5d1d625e9837d7c63a4306405d8559238eb007b2b"} | {"dependency": "sha256:5a3112048b6f7eab17f113b5d1d625e9837d7c63a4306405d8559238eb007b2b"} |
| `relations` | [] (absent) | [] **← changed** |

## f35-ux-soundscape

- source: `test_reports/f37/hsg/h14/documents/f35-ux-soundscape.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f35-ux-soundscape.md`
- source sha256: `sha256:4eb3854ec13a451d3c0f7d3e0983ae02ee9d6a4dbb315296e2d8767fcea71d98`
- staging sha256: `sha256:3db99053c8866889b0fc686b45a41eea366b15c4d9e2191bec26d533b7d7b024`
- body_hash (unchanged): `sha256:6f88dcf3700dcff8da7523a4e000f8519940d25665d54fb1d3ac4c4be5d2c3d6`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "evidence" | "evidence" |
| `asserted_status` | "pending" | "三值总标：未闭合（设计面已闭合；验证面未闭合；裁决面未裁）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f35-ux-soundscape" | null **← changed** |
| `status` | "declared" | "declared" |
| `body_hash` | "sha256:6f88dcf3700dcff8da7523a4e000f8519940d25665d54fb1d3ac4c4be5d2c3d6" | "sha256:6f88dcf3700dcff8da7523a4e000f8519940d25665d54fb1d3ac4c4be5d2c3d6" |
| `authority` | {"kind": "none", "actor": "none", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "none", "actor": "none", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:7ae3240828299679a20a2da04d1ecf243ff1e1ac68a7492b10a9ef5996d12b49"} | {"dependency": "sha256:7ae3240828299679a20a2da04d1ecf243ff1e1ac68a7492b10a9ef5996d12b49"} |
| `relations` | [] (absent) | [] **← changed** |

## f36-kernel-independence

- source: `test_reports/f37/hsg/h14/documents/f36-kernel-independence.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f36-kernel-independence.md`
- source sha256: `sha256:8f3471fab594a5d980eea69083a9604043462c48d7bb4483cebe973d7262b754`
- staging sha256: `sha256:4d452fbd91cfc5335bf0ab10174ef0c45349451b0518625763156885286417cf`
- body_hash (unchanged): `sha256:15f3dbc93b3f3e25ebdd8c2c50ff893282f3212cfd83ab36cef815ecfe75c8af`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "evidence" | "evidence" |
| `asserted_status` | "pending" | "W6 集成 / W7 收口未完成，f36 未闭合" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f36-kernel-independence" | null **← changed** |
| `status` | "declared" | "declared" |
| `body_hash` | "sha256:15f3dbc93b3f3e25ebdd8c2c50ff893282f3212cfd83ab36cef815ecfe75c8af" | "sha256:15f3dbc93b3f3e25ebdd8c2c50ff893282f3212cfd83ab36cef815ecfe75c8af" |
| `authority` | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:b593967b7dc7f3936f6ab6da5929b3a59cba2bc35d8868f2259ab460f356acb6"} | {"dependency": "sha256:b593967b7dc7f3936f6ab6da5929b3a59cba2bc35d8868f2259ab460f356acb6"} |
| `relations` | [] (absent) | [] **← changed** |

## f37-b7-reconcile-overhaul

- source: `test_reports/f37/hsg/h14/documents/f37-b7-reconcile-overhaul.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f37-b7-reconcile-overhaul.md`
- source sha256: `sha256:a187846e6812a9a666162de04ae7232846b05e23843fea7d992b431950c43190`
- staging sha256: `sha256:9fa993509f3aa28addfc823ccb7dad21cb0bd30cef807828fa1770cd0bd76fa7`
- body_hash (unchanged): `sha256:32bad5cd7bf7dea8a1d4470d0b586160908e8355264a90849a5c85379705be65`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "evidence" | "evidence" |
| `asserted_status` | "pending" | "W7 共享真实回合未跑、B7 未闭合、CH-1 仍 `awaiting_human`" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f37-b7-reconcile-overhaul" | null **← changed** |
| `status` | "declared" | "declared" |
| `body_hash` | "sha256:32bad5cd7bf7dea8a1d4470d0b586160908e8355264a90849a5c85379705be65" | "sha256:32bad5cd7bf7dea8a1d4470d0b586160908e8355264a90849a5c85379705be65" |
| `authority` | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:e0c975f671cace20cdc55d0530abf1b50e48616d25322025d9764726fa4538ff"} | {"dependency": "sha256:e0c975f671cace20cdc55d0530abf1b50e48616d25322025d9764726fa4538ff"} |
| `relations` | [] (absent) | [] **← changed** |

## f37-homura-s-gun

- source: `test_reports/f37/hsg/h14/documents/f37-homura-s-gun.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f37-homura-s-gun.md`
- source sha256: `sha256:bf2d4e790ac2854c2a4dbef877b4b87bf8a482552b853bd4d6d88787496a2141`
- staging sha256: `sha256:b98573a7c09e76e201fb4c56e0bcfcd1bef7538a4478bfb87ff8081b1648cbec`
- body_hash (unchanged): `sha256:7737e6733d489551623f53a238f8ec2eaecc713abd9cdec3a78d66c0aeec6fc3`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "evidence" | "evidence" |
| `asserted_status` | "已闭合" | "W1/W2/W3/W4 已闭合（CAUTION-PASS）；W5 机器闭环 + T3 接受（警示放行）；W6/H-13 P0 产品 dev 验证通过" **← changed** |
| `generation` | 4 | 1 **← changed** |
| `supersedes` | "h14.task.f37-homura-s-gun" | null **← changed** |
| `status` | "closed" | "declared" **← changed** |
| `body_hash` | "sha256:7737e6733d489551623f53a238f8ec2eaecc713abd9cdec3a78d66c0aeec6fc3" | "sha256:7737e6733d489551623f53a238f8ec2eaecc713abd9cdec3a78d66c0aeec6fc3" |
| `authority` | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:553cf51c65f65a364f2ffc5f7c0a7d4dcb63e8340fe2bb6acffcc91374a4307c"} | {"dependency": "sha256:ff5d414ca70bff66652422a47701bae81426f4c8af40a9f71393b65f4a483ac7"} **← changed** |
| `relations` | [] (absent) | [] **← changed** |

## f7-watcher-optimization

- source: `test_reports/f37/hsg/h14/documents/f7-watcher-optimization.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f7-watcher-optimization.md`
- source sha256: `sha256:aebc4980fe5107d43a7d2dd7aed459f8ef3632d0a7877dc2d68399510bd222c3`
- staging sha256: `sha256:585566379dfb13b62f8bfa6d45c9b78c3c07c03d5757ee2fde5911f487413668`
- body_hash (unchanged): `sha256:d913e0998679b5ac3f0494ca7ac279da7e36e2036fd26413f993feadc24090ca`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "暂当 F7 完毕（柱线收束，dev-only 尾桩保留）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f7-watcher-optimization" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:d913e0998679b5ac3f0494ca7ac279da7e36e2036fd26413f993feadc24090ca" | "sha256:d913e0998679b5ac3f0494ca7ac279da7e36e2036fd26413f993feadc24090ca" |
| `authority` | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:d801bb37b0379a57b08b4bb35b21ccf1f19d9ae3ec3e9eb285d2ea94f803f5be"} | {"dependency": "sha256:d801bb37b0379a57b08b4bb35b21ccf1f19d9ae3ec3e9eb285d2ea94f803f5be"} |
| `relations` | [] (absent) | [] **← changed** |

## f8-delegation-presentation

- source: `test_reports/f37/hsg/h14/documents/f8-delegation-presentation.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f8-delegation-presentation.md`
- source sha256: `sha256:d55e2ed13988336e5c36b2892ed8386afee83075929b91d9e5cf6fdbfe9230cc`
- staging sha256: `sha256:d60686c9dbdd090871af039748284da9ef738ba68ff07bfa21465a73dcfdee05`
- body_hash (unchanged): `sha256:79639bf80337f68dcec1c4ea34b8befbae0044007205991b6598be47eaeb2891`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "**有条件闭合**（依 `current-note.md` 判「f8 有条件闭合」）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f8-delegation-presentation" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:79639bf80337f68dcec1c4ea34b8befbae0044007205991b6598be47eaeb2891" | "sha256:79639bf80337f68dcec1c4ea34b8befbae0044007205991b6598be47eaeb2891" |
| `authority` | {"kind": "gn004", "actor": "gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "gn004", "actor": "gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:75f6b51b48b313554ff9b8aa81a275af8a099b1ea5a7afeb350baf1936ec6816"} | {"dependency": "sha256:75f6b51b48b313554ff9b8aa81a275af8a099b1ea5a7afeb350baf1936ec6816"} |
| `relations` | [] (absent) | [] **← changed** |

## f9-blackbox

- source: `test_reports/f37/hsg/h14/documents/f9-blackbox.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/f9-blackbox.md`
- source sha256: `sha256:ef7cc78ab1e9b3eb259c8bbbd2f19e443060afdd01ff0cf9d6e487ca1b07b353`
- staging sha256: `sha256:9704d21641496f7a7f52e0d3d965e8a150300b7a0e6d6c68f375dcfaecf2e071`
- body_hash (unchanged): `sha256:995b2327aff67e42db0f232608d61ceaffbadf9adbbb9067e9fd416a38f3d0c2`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "已闭合（2026-09-22 人类 [V] 批准闭合，blackbox 支线全面收官）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.f9-blackbox" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:995b2327aff67e42db0f232608d61ceaffbadf9adbbb9067e9fd416a38f3d0c2" | "sha256:995b2327aff67e42db0f232608d61ceaffbadf9adbbb9067e9fd416a38f3d0c2" |
| `authority` | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:a360af21ec4fca0f6536f903eeaaa943bf0964cfed38f1c8f0ce465c30cdfed2"} | {"dependency": "sha256:a360af21ec4fca0f6536f903eeaaa943bf0964cfed38f1c8f0ce465c30cdfed2"} |
| `relations` | [] (absent) | [] **← changed** |

## popper-sword

- source: `test_reports/f37/hsg/h14/documents/popper-sword.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/popper-sword.md`
- source sha256: `sha256:54fd8cf6405af3584117e8f83ecdc88ffa339e99f7401cff986f6d4f33196b68`
- staging sha256: `sha256:035636be1ee81de673af556f489aed6fd531fe25ff76e65c5467018a58580087`
- body_hash (unchanged): `sha256:97c19e81e8f222c49b81564a4952a2ddd438090dce73016beb5a69bef49d28cf`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "T1-T6 已闭合、T7 待人类终裁" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.popper-sword" | null **← changed** |
| `status` | "closed" | "declared" **← changed** |
| `body_hash` | "sha256:97c19e81e8f222c49b81564a4952a2ddd438090dce73016beb5a69bef49d28cf" | "sha256:97c19e81e8f222c49b81564a4952a2ddd438090dce73016beb5a69bef49d28cf" |
| `authority` | {"kind": "gn004", "actor": "gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "gn004", "actor": "gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:9370c4cf4bad57073161ca6efd2f910fe4894db0df2dcdef6894c1758b0fe6c7"} | {"dependency": "sha256:9370c4cf4bad57073161ca6efd2f910fe4894db0df2dcdef6894c1758b0fe6c7"} |
| `relations` | [] (absent) | [] **← changed** |

## s0-preparation

- source: `test_reports/f37/hsg/h14/documents/s0-preparation.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/s0-preparation.md`
- source sha256: `sha256:96cab008c6c1a8c642270f2066549a40db9da9e2c1866af4ce9f27f2aebf05b2`
- staging sha256: `sha256:91a2b14798b2d7c0cfb2abc8da3c0adf7e5915c93a3ec3b4b2f8aeaf1ec8a7cd`
- body_hash (unchanged): `sha256:df3b6d30926b3599dff0c4650bd3822a405de86e19538e820429283c9302ab9b`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "S0 已闭合——GN-004 T3 交付前审查「警示放行」+ 四项警示已处理 + 人类批准" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.s0-preparation" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:df3b6d30926b3599dff0c4650bd3822a405de86e19538e820429283c9302ab9b" | "sha256:df3b6d30926b3599dff0c4650bd3822a405de86e19538e820429283c9302ab9b" |
| `authority` | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:e1f49a2543c22cffcfa17e42d30541096aa8a0e45e0cedf758d872b4399ea659"} | {"dependency": "sha256:e1f49a2543c22cffcfa17e42d30541096aa8a0e45e0cedf758d872b4399ea659"} |
| `relations` | [] (absent) | [] **← changed** |

## s1-activation

- source: `test_reports/f37/hsg/h14/documents/s1-activation.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/s1-activation.md`
- source sha256: `sha256:c4dd5c4e6476d1ba6de19b6bb4ec88880c01b774509c644f30581b8c193b055d`
- staging sha256: `sha256:4f15ce952b2157fc62d6ccc10967099e6dd3bcc135c1e7eee07ab15444768957`
- body_hash (unchanged): `sha256:4bdd33c96a5de7eefcd3180d46efb138bf664a3aead4b5774b28983a4e38c089`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "spec 状态：已闭合（2026-08-11，GN-004 T3 CAUTION-PASS 定稿）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.s1-activation" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:4bdd33c96a5de7eefcd3180d46efb138bf664a3aead4b5774b28983a4e38c089" | "sha256:4bdd33c96a5de7eefcd3180d46efb138bf664a3aead4b5774b28983a4e38c089" |
| `authority` | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:ad53d4211e255263d98d15d1997c70839905867f309f02bd74a2d5f599f4fac2"} | {"dependency": "sha256:ad53d4211e255263d98d15d1997c70839905867f309f02bd74a2d5f599f4fac2"} |
| `relations` | [] (absent) | [] **← changed** |

## s2-b-delegation

- source: `test_reports/f37/hsg/h14/documents/s2-b-delegation.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/s2-b-delegation.md`
- source sha256: `sha256:bee79b9d7c0f2089e10118c8c832cb5fc9844909301d1288192de0b708fa7d93`
- staging sha256: `sha256:7cee5883b2b5b36970a4a7f0c741c7c6585c7cb533b6f901c4b30a5b8645cf8e`
- body_hash (unchanged): `sha256:d9dead8c80056be8e03fa6c3adf715cc09c2744fe66d42ac0643e690d11c6b05`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "(2) 交接状态：已闭合" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.s2-b-delegation" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:d9dead8c80056be8e03fa6c3adf715cc09c2744fe66d42ac0643e690d11c6b05" | "sha256:d9dead8c80056be8e03fa6c3adf715cc09c2744fe66d42ac0643e690d11c6b05" |
| `authority` | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:5c9cc19a9eadb53016a0a058df1330fd645539d5636cdb59f6f04ed6f8ede267"} | {"dependency": "sha256:5c9cc19a9eadb53016a0a058df1330fd645539d5636cdb59f6f04ed6f8ede267"} |
| `relations` | [] (absent) | [] **← changed** |

## s2-continuity

- source: `test_reports/f37/hsg/h14/documents/s2-continuity.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/s2-continuity.md`
- source sha256: `sha256:5c8d22a597c8ef8a7c8be45407d2edd41df813d180823a5ca66afeb8e3e99c15`
- staging sha256: `sha256:6214d58c5fe83bedeaec0d52d3dcaf138e2e18f76ba29869a61601a6778dfd84`
- body_hash (unchanged): `sha256:6c8f40b56030a8583befb8990c0bad0a082f6326cbfec785389d1381f1f0e210`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "spec 状态：已闭合（2026-08-13）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.s2-continuity" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:6c8f40b56030a8583befb8990c0bad0a082f6326cbfec785389d1381f1f0e210" | "sha256:6c8f40b56030a8583befb8990c0bad0a082f6326cbfec785389d1381f1f0e210" |
| `authority` | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:9ac2a968dbcccc9912361f5a970995278a85c52e06bedfb775d3973b0ba00869"} | {"dependency": "sha256:9ac2a968dbcccc9912361f5a970995278a85c52e06bedfb775d3973b0ba00869"} |
| `relations` | [] (absent) | [] **← changed** |

## s3a-power-control

- source: `test_reports/f37/hsg/h14/documents/s3a-power-control.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/s3a-power-control.md`
- source sha256: `sha256:9bad2a4ab41b70427122bc8c6e226d3cf6c04bede819ba15370d127c060c38ad`
- staging sha256: `sha256:656f7c56029e369b13efb80d7e2e8069748712e46c1ff3d40923d1206db625ab`
- body_hash (unchanged): `sha256:e93ee6aab4b9ef7ee3b82ae9e4f953edb8a05c5fa019c3711ec2cc8b8f3bae68`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "spec 状态：已闭合（2026-08-21）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.s3a-power-control" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:e93ee6aab4b9ef7ee3b82ae9e4f953edb8a05c5fa019c3711ec2cc8b8f3bae68" | "sha256:e93ee6aab4b9ef7ee3b82ae9e4f953edb8a05c5fa019c3711ec2cc8b8f3bae68" |
| `authority` | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:e95d8855504d745494bec171c053afe11fe1bb661803066fbfd9f6df43ac1dd1"} | {"dependency": "sha256:e95d8855504d745494bec171c053afe11fe1bb661803066fbfd9f6df43ac1dd1"} |
| `relations` | [] (absent) | [{"type": "depends_on", "target": "h14.task.s1-activation"}, {"type": "depends_on", "target": "h14.task.s2-b-delegation"}, {"type": "depends_on", "target": "h14.task.s2-continuity"}] **← changed** |

## s3b-idempotency-branch

- source: `test_reports/f37/hsg/h14/documents/s3b-idempotency-branch.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/s3b-idempotency-branch.md`
- source sha256: `sha256:6d5078c96f30c0fcaa0fb77e515cc3393ce6fd4523e662ed6ba51d3e57bc2c95`
- staging sha256: `sha256:436e15e6b433806869939c4c7ab88549af534eb79a234b20c7158515558ce825`
- body_hash (unchanged): `sha256:a3a6670cafc886e183886ed725cd2d6fbf6d2532a1d9bfde7ad6799c64401dbe`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "evidence" | "evidence" |
| `asserted_status` | "已闭合" | "已批准并实施中（Task 1-3 已闭合）→ 2026-08-31 人类裁决：本分支被 S4.5「统一闭合」吸收" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.s3b-idempotency-branch" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:a3a6670cafc886e183886ed725cd2d6fbf6d2532a1d9bfde7ad6799c64401dbe" | "sha256:a3a6670cafc886e183886ed725cd2d6fbf6d2532a1d9bfde7ad6799c64401dbe" |
| `authority` | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:99a86b51d48a4c5f62ddc61155ebecc1f7f3656fb1d3e687f1112ffb473c281e"} | {"dependency": "sha256:99a86b51d48a4c5f62ddc61155ebecc1f7f3656fb1d3e687f1112ffb473c281e"} |
| `relations` | [] (absent) | [] **← changed** |

## s3b-independent-review

- source: `test_reports/f37/hsg/h14/documents/s3b-independent-review.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/s3b-independent-review.md`
- source sha256: `sha256:eb9655965c252f5377d9ebe9f266323046033204c8feabf82810b090ef7d5eec`
- staging sha256: `sha256:c015370962a9fa68ef82ec2078ce89534952715aedd0c4a3aeb498fccf84d16f`
- body_hash (unchanged): `sha256:d50586fa0d1ce0453db00a004a011dfb4b9e107564dfff201c9941529b146509`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "closure" | "closure" |
| `asserted_status` | "已闭合" | "2026-08-31 v4：冻结，残余吸收进 S4.5" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.s3b-independent-review" | null **← changed** |
| `status` | "closed" | "closed" |
| `body_hash` | "sha256:d50586fa0d1ce0453db00a004a011dfb4b9e107564dfff201c9941529b146509" | "sha256:d50586fa0d1ce0453db00a004a011dfb4b9e107564dfff201c9941529b146509" |
| `authority` | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:4df7da1725b0680569e0dd7d11c2be66dbe993ec00a7cfa018c241785dd597f4"} | {"dependency": "sha256:4df7da1725b0680569e0dd7d11c2be66dbe993ec00a7cfa018c241785dd597f4"} |
| `relations` | [] (absent) | [] **← changed** |

## s5-finalization

- source: `test_reports/f37/hsg/h14/documents/s5-finalization.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/s5-finalization.md`
- source sha256: `sha256:6ec5669f70dcb254abe356dfaf3a31274ee9da561cbb23501ec365d14bf5c8c1`
- staging sha256: `sha256:ab09fe900a8f97ba9feff5f1930fcde7d24d86a47a5f96fb8540423fceadcb3b`
- body_hash (unchanged): `sha256:77ddac34758c0622382401e242cc5bd24941682c94171fff50651a1ca36e7792`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "evidence" | "evidence" |
| `asserted_status` | "pending" | "规划闭合 + 人类批准（2026-10-16）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.s5-finalization" | null **← changed** |
| `status` | "declared" | "declared" |
| `body_hash` | "sha256:77ddac34758c0622382401e242cc5bd24941682c94171fff50651a1ca36e7792" | "sha256:77ddac34758c0622382401e242cc5bd24941682c94171fff50651a1ca36e7792" |
| `authority` | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "human", "actor": "human+gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:6780a4839b72f3d0892fd16063bdc5af80dba80b1fdf64dbdb40f977741aa448"} | {"dependency": "sha256:6780a4839b72f3d0892fd16063bdc5af80dba80b1fdf64dbdb40f977741aa448"} |
| `relations` | [] (absent) | [] **← changed** |

## unfreeze-tune-anchor-purification

- source: `test_reports/f37/hsg/h14/documents/unfreeze-tune-anchor-purification.md`
- staging: `test_reports/f37/hsg/migration_v2/b1/staging/unfreeze-tune-anchor-purification.md`
- source sha256: `sha256:0101777c43f0ea3fcaa5380e2656486efd8527708d3234f5431a83cd26bd05a7`
- staging sha256: `sha256:cc69b1b39ce5ba6b361c4d32bb878451c8460e235d10d6fceab35cfde1356ed1`
- body_hash (unchanged): `sha256:d805a445ff1c7909e502f18411924e7888e7c9efc91565e1ddc52fb1d4d38b92`

| field | before (v1) | after (v2) |
|---|---|---|
| `schema` | "anchor-header/v1" | "anchor-header/v2" **← changed** |
| `claim_type` | "evidence" | "evidence" |
| `asserted_status` | "pending" | "spec 状态：已执行（2026-09-13）——T1~T7 / T9 / T10 已闭合；T8 部分完成（F2 未达成）" **← changed** |
| `generation` | 3 | 1 **← changed** |
| `supersedes` | "h14.task.unfreeze-tune-anchor-purification" | null **← changed** |
| `status` | "declared" | "declared" |
| `body_hash` | "sha256:d805a445ff1c7909e502f18411924e7888e7c9efc91565e1ddc52fb1d4d38b92" | "sha256:d805a445ff1c7909e502f18411924e7888e7c9efc91565e1ddc52fb1d4d38b92" |
| `authority` | {"kind": "gn004", "actor": "gn004", "decided_at": "2026-11-01T19:20:00+08:00"} | {"kind": "gn004", "actor": "gn004", "decided_at": "2026-11-01T19:20:00+08:00"} |
| `valid_until` | {"dependency": "sha256:6b9e7feb6352804992cb591c51b564f46290de271130d2a62b3293f3f234b74f"} | {"dependency": "sha256:6b9e7feb6352804992cb591c51b564f46290de271130d2a62b3293f3f234b74f"} |
| `relations` | [] (absent) | [] **← changed** |

