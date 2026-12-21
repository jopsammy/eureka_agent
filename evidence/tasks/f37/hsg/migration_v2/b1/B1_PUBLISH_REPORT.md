# B1_PUBLISH_REPORT — H-14 44 篇 v2 发布与 oracle 重钉

> 角色：B1 发布/重钉组 lead（中层）。逐字召回 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）；
> 组级契约：冻结 44 篇头字段口径 → 发布 → 独立重算 → state44 采用 → 显式 pin → selfcheck → F40。
> 本报告不宣称 H-14 闭合：H-14f 人类签收未发生。

## 1. 判定

**PUBLISHED — 44/44 已发布到 `test_reports/f37/hsg/h14/documents/`（仅 header），0 violations，body_hash 44/44 不变。**

| 验收项 | 结果 |
|---|---|
| 发布数 | **44/44** |
| pre-flight（asserted_at / valid_until / body / source） | **PASS** |
| post-publish 验证（body 不变 / SHA 对上 / 无残留） | **PASS** |
| v2 validator（staging） | **PASS / failed=0 / relations=3 / evidence=184** |
| `anchor_validate`（published 44） | **PASS / files=44 / claims=44 / violations=0 / hash_recomputations=184** |
| root | `sha256:874ec35b5d2330d410c391aa4cf0f785c001a90da2194447c5c03c4aa2d309a8` → `sha256:3af74ba9dcbad2cd0e5bf16bd97a8cc64682bf0a1cf153374bda9eb7d0a039ba` |
| 独立重算对照新 snapshot | **PASS / diff=0** |
| state44（独立重算采用） | rows=44 / counts={'closed': 30, 'declared': 13, 'unverified': 1} |
| oracle 独立复核 | **APPROVE** |
| oracle 显式 pin | **sha256:3af74ba9dcbad2cd0e5bf16bd97a8cc64682bf0a1cf153374bda9eb7d0a039ba** |
| `real_snapshot.py --selfcheck` | **PASS**（oracle match + audit_crosscheck diff=[] + red-first 9/9 + green） |
| F40（适用 UI snapshot probe） | **PASS**（{'PASS': 1, 'FAIL': 0, 'BLOCKED': 0, 'UNDECIDABLE': 0, 'STALL': 0, 'TIMEOUT': 0}） |
| F40 probe_v3 | **FAIL 10/463**（全部为发布前旧预期，见 §9；非产品红） |
| H-14f 人类签收 | **未发生 → 不宣称 H-14 闭合** |

## 2. 用户裁决落地

“H-14 44 篇是演示锚点；直接让机械头对齐真相。” 本批不改 44 篇正文，只重钉 header 到 H-14a/H-14b/H-14c 既有事实。Homura 的 `ACCEPT_FOR_PUBLISH（附条件）` 按条件执行。

### 2.1 先决修正

1. **asserted_at 对齐首代**：44/44 统一为 `2026-11-01T19:20:00+08:00`；依据 `test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)`。
   不再使用 2026-11-16 的重折时间（41 篇 22:41:21、3 篇 21:20:46）作为首代。
2. **valid_until 依据补登**：valid_until.dependency == evidence[0].hash for 44/44 (f31 note.md = current source hash, owner unconfirmed)；pre-flight 44/44 断言通过。
3. **f8 gn004 单侧 authority**：`f8-delegation-presentation` 保持 `kind=gn004 / actor=gn004`（H-14b/H-14c 既有口径，不升格 human）。
4. **f31 owner_unconfirmed**：证据首条 `.trae/specs/f31-architecture-audit/note.md` 采用当前 hash `sha256:62c3b9a1…`，显式登记 owner 未确认，不阻塞发布。

## 3. 发布变更面（changed_fields 汇总）

| field | 篇数 |
|---|---|
| `schema` | 44 |
| `asserted_at` | 44 |
| `asserted_status` | 44 |
| `status` | 2 |
| `generation` | 44 |
| `supersedes` | 44 |
| `claim_type` | 0 |
| `authority` | 0 |
| `valid_until` | 3 |
| `relations` | 44 |

说明：`valid_until` 仅依赖值实际变化的 3 篇被计为 changed（其余原文已等于证据首条 hash）；`status` 仅两处纠正（`f37-homura-s-gun` open→declared、`popper-sword` partial→declared）。`evidence` 不属本台账的 changed_fields 列表；f31 唯一一处证据 hash 修正记录在 `truth_map.json` 的 `stale_evidence` 与 `B1_PUBLISH_CHECKS.json`。

## 4. 逐篇发布台账（before/after SHA / body_hash / changed_fields）

| # | slug | before_sha256（发布前源） | after_sha256（已发布） | body_hash（不变） | changed_fields |
|---|---|---|---|---|---|
| 1 | `converge-s3a-runtime` | `sha256:805c91eacf729642c0c1e7106465d1f1f0d89f326adc736aff1dd9b54b01b443` | `sha256:e6325879f49f937fd02bb14a48f0e6a2546b295bb7e9435b2575a9389acde61b` | `sha256:81a23a1e96c60bb459247fcd885497decbe82e984484c5bb016375fe8446737b` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 2 | `converge-s45-render-alignment` | `sha256:1fe681c56f579ec2d6d3bcd3d8376ebaa3d50c43a0491f2a47f3dce14f0a7996` | `sha256:a35de40390630670580f479dcec7bc8677fc1807658ae750da3692746aede1ee` | `sha256:a55acfff70538141baf4bbcf07b6cd3fdb4522f76ffaae6a918279542931f08f` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 3 | `converge-s45-unified` | `sha256:7ecc39ad12ae5f3596c7c21ed290f705e24f08207b63c5ea996c0c23dbcca8ab` | `sha256:0868bc6bc58b5a36172ee5315546ccb7c5279170cac147d920e6bad6d1c9913f` | `sha256:f02adee295e051cf8724561a21cd3c22e464d4b1a1206ccd21da31c4a4958593` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 4 | `f10-website-progress-tree` | `sha256:34c1550c93e35f742b195ef9a6f5df51c011d4ba9d09dca16c363e1827ffb795` | `sha256:3099146326295786a47cf2ba2a7ff8e884241afe353c757868669c4e5ef2f103` | `sha256:5d0e02b9b2ed03170fbb1dd80450f5cbc2cb1e976e7d837a06fc1f3705b1d56f` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 5 | `f12-anchor-system` | `sha256:1ba9cbf9659a869d088001f94fbc311dc9556acd569bfcbda599e50db7835913` | `sha256:4f8f7f65bcd752a66501699f3d247bebc5ee1f9654feea817dbda5aeef65ca91` | `sha256:1b60b61b918b49c7c0a66d07be0a1f4cace12abe089a3f60f8993f1650c2bc20` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 6 | `f13-infra-sweep` | `sha256:e1ea14e2bb1bce2fea9d2bfe3c49bfe19e6e383c7131b58449e152cebeef1122` | `sha256:32d5fd2a8f78096d5fda15b4f5148bf2fd0c570a95e4b34f252361b1b1ba36c4` | `sha256:e8205dccaa3875027098c9285034cfd56efd2a87fcac3916e9485bf5c3d8a0e2` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 7 | `f14-session-abstraction` | `sha256:7404c7923ddfc1c618580092c78ffcc1050e58ab50979be9cd46736b8592e680` | `sha256:5693865697f115bb1665e84832896ce2b46692fc9edd87688822768be7e26dd1` | `sha256:137726f695f2b772bde3fb4609bc619557c380bfbbd47c863146f8028347ca65` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 8 | `f16-human-viewpoint-livetest` | `sha256:7f450739ddf79ecf34c0c20465190c236121bb6d593413e5616fd727b4676f60` | `sha256:159b50a15da0a7fb9ed60b5e2ea0fb8eda7732218a36d290f0164b67813ee73d` | `sha256:95044bf3970145967ef0b9e42397714132d20f83e7c70a9aea1708751b615147` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 9 | `f17-core-render-consistency` | `sha256:0d382868e5737e3d03b9342f527bf50e49c1429b2f775c8886f4f132f333e000` | `sha256:9d4f5fda3d84c9ff7250e0e39cec07027cf7aa2609720906af5f716a1260c6ad` | `sha256:0f0a4cadf20f64cfaa6291f8395089cb0750e4453f5475ee9314c25e6fe32869` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 10 | `f18-delegation-area-presentation` | `sha256:0139b660cf8148a2bd11d45ecef0d0defb8ddf1f0ea06145c5c0267696deb2fd` | `sha256:ed2e8d7433f30a5fe45d06df9c0a5614c6bcad6dcc94ce4ef99d2b864da18527` | `sha256:a7e54bc26e3856f501710a2b4d8ff022b191fe1b3bd9de9e3173b60944831128` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 11 | `f19-delegation-state-lifecycle` | `sha256:d001426c7e2d1a16506ba5a84ca7c79850fc690445a82db704a77a505109303d` | `sha256:3179c951e78e355675772aeabd4efa2595bac14a375f0de68c2560bd1e2a6bf8` | `sha256:dc0a62624588275acd526fbafe3972c9d60ebe733e7bfa6a2f5988f11a1f954e` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 12 | `f20-abort-and-subagent-tooling` | `sha256:b29fcc0569926addb9d83cf46e8c207b1879bde545cb18bb2bb50a341269faed` | `sha256:8396d1de3540fe12af6bd39ca70aa4047afff72165edb8614ebac176f3270583` | `sha256:e98e9c8fe1739b029ac6b8e0b7867672b7601dcfd4e74ae7a53a78ae386f7302` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 13 | `f21-ide-workbench` | `sha256:a38fdc1010b5c081ab5bf42f3e966d18643db611d487e173af5e0e9ba9af7758` | `sha256:bcdf2d8fe0da30f9d57b143630141631c304b4cffdc23a96dd849220b45ca780` | `sha256:f3c74f187536845b29c71745ba696cdf6a83e3d8f681d741bea358fc2f94b76a` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 14 | `f22-cross-branch-coordination` | `sha256:f9436738a1b5b179bb42cdf0d7de0754128a51df18666af955f113258e6fb45e` | `sha256:8d9b339912493331d8f592e2157311245161a8348f448525edcaf5a43ae3b392` | `sha256:b212a1f754adc66dcb191b9d4abc66becc954f72fd247c970ab1905f77723516` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 15 | `f23-ac-paradigm-migration` | `sha256:997e3e84da5ee54638d97e791fe1ccb16a9e1d6a42254608851cf29853619b7e` | `sha256:386ff430cc40c1dfb6614abb95e108dcc81287e98f5136ccd06be1f33afbaf36` | `sha256:d2ba9cd2fef46f64a8fc4b049ed6b4b523b5e442704792a3bb2ff645acb4df07` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 16 | `f24-beta-final-freeze` | `sha256:072332b4900cd534314f336231bbc8d1d2d2761ee77c6fe061c66952cd200237` | `sha256:e498a221e9f772816df9b813117c94b3d33d72e465b47f4f2482ec9172bc5e48` | `sha256:7dd04ae63e40643268ac23afc6a80c26566e7287a384b7f470e120c7fcfc67a4` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 17 | `f24-dual-channel-suite` | `sha256:b4cf302c4a34d0f139b603c5baca29b9477b72f4f9493d3f375d619feb968cf9` | `sha256:bff77ec85408c80b82c539b79d1688ebd219bfb1d7919ac6267651abc8929ecd` | `sha256:dd9f11abb2d90ed53ad3319d69da9e299955f3c19bb23735f117c3bd794c396e` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 18 | `f25-eureka-planning-system` | `sha256:160f81f21c8d260e640c69713aaf99d1ec2390db06a2474a54aff6754b09b45b` | `sha256:6d5e15b51c46372b15a69410c63943827d8cf38492e299f5d4b57c1fb4845655` | `sha256:61222bf10970e67dcf446ba54b2d5f8fb3c9f75fcb274b07770c1347df82a1da` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 19 | `f26-mode-switch-system` | `sha256:70d4368e56310492504ae4ab668f7d13e212d877bc426b12a51378fa72245090` | `sha256:c08a29ee1ac40095bcd5ae06201848dca357e9e0e427e039efe2942f9afac1e6` | `sha256:128132285fb401e2797e2891a236be1dd6101f54baed8a7a0bede403213e6918` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 20 | `f27-agent-cluster-tree` | `sha256:a921ba064d94811042d51d63fb3c98006471e25bf44526ffd3d71c874bc6f920` | `sha256:03fc24d823fc9d0b218a1e95fda61f698b0c4b10a74d38c433442b532b096c94` | `sha256:525c1ee84c2dc3f2b95a61dee79083fc02147df836f46aa8fa6285fca5dcdfaf` | schema, asserted_status, asserted_at, generation, supersedes, valid_until, relations |
| 21 | `f28-capability-fusion` | `sha256:dfdfda84f1bbc50256cc39a66f09ed292f96ada1970da318f9e049c75c54ebd9` | `sha256:f0b8505e6719011a75e9c05f53d8b4a1968f9be873e2d5461e0d994777490757` | `sha256:75f3ad8d1e78a09832b42d305f60cde4e14839dea0fce8ac47b56b4e921ac504` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 22 | `f29-runtime-config` | `sha256:aec45f9d62cf9d7f1d5789e55500eb54c673a17d2650a7776cf17dfd30446680` | `sha256:ee3e2720a621d45ab1cd0a9dfdf6eda4f0663467f488130e2dd98b0db0de6e88` | `sha256:473dbab90012098c8af01464e8d81a237b6bdc0035f714c93f01c73d3669e375` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 23 | `f30-brand-presentation` | `sha256:f4129e3537dd015b6f145597763395d8e46a435df23c5d8d10713af336a720c9` | `sha256:b828a158c2d11c9b54d78f34a6f22b2edbb58a8dc2f7fc7740ad90f38b8d135b` | `sha256:83fe10ce910c0a34a962fbd456d07e4dcfc99dd7231e3c986c8bc43026dce3a9` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 24 | `f31-architecture-audit` | `sha256:307665ed2eb46d548c7c7415374437546b1386725d92f8ea73758d8bc5ebc5ac` | `sha256:3a610204f29104e565142ae70272773ad6079b0e35eda13d150b131a411f7e43` | `sha256:978ab205f1a30ed951bc551f9c374e6bb82ff310ead9479b269b5152cb0f7206` | schema, asserted_status, asserted_at, generation, supersedes, valid_until, relations |
| 25 | `f32-guidance-reconciliation` | `sha256:93995e140cba70531335f8271eb47cff00de8ae269c49f85319f715a09ceea0c` | `sha256:ce78acd8bb94da6b78285dcb8064f4065694042ded003c2ebbce35c7e4bd1d93` | `sha256:3e959abcf2275d6491fd86c613943f96e6569040ea4a640ce034fd6d26f0de84` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 26 | `f33-cherry-skill-harvest` | `sha256:07a0935bdab79914a09d797b20b0007fbfe032afc0887a2ea7d69976532e46f9` | `sha256:58fcd8972330aabe347d185317df14cf5fb90fca300c572a9ca614528fd27129` | `sha256:3f8083c3f82362edd31386b2b00436119a3e00264d4ba7ed54a62582e195af1f` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 27 | `f34-subagent-hang-guard` | `sha256:58abe2aa6a1c89a473462ee258549bf1ab0ecb0186bd5c2642fb8eae445edc45` | `sha256:abf64fcf915b261b4f6c9b94465b23a291bb3fbe810d8bf75185d1120787d932` | `sha256:ab591e82fe0c32dcfd6cad7018f7eb70aca7f476596862ff90977b26171aa418` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 28 | `f35-ux-soundscape` | `sha256:4eb3854ec13a451d3c0f7d3e0983ae02ee9d6a4dbb315296e2d8767fcea71d98` | `sha256:3db99053c8866889b0fc686b45a41eea366b15c4d9e2191bec26d533b7d7b024` | `sha256:6f88dcf3700dcff8da7523a4e000f8519940d25665d54fb1d3ac4c4be5d2c3d6` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 29 | `f36-kernel-independence` | `sha256:8f3471fab594a5d980eea69083a9604043462c48d7bb4483cebe973d7262b754` | `sha256:4d452fbd91cfc5335bf0ab10174ef0c45349451b0518625763156885286417cf` | `sha256:15f3dbc93b3f3e25ebdd8c2c50ff893282f3212cfd83ab36cef815ecfe75c8af` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 30 | `f37-b7-reconcile-overhaul` | `sha256:a187846e6812a9a666162de04ae7232846b05e23843fea7d992b431950c43190` | `sha256:9fa993509f3aa28addfc823ccb7dad21cb0bd30cef807828fa1770cd0bd76fa7` | `sha256:32bad5cd7bf7dea8a1d4470d0b586160908e8355264a90849a5c85379705be65` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 31 | `f37-homura-s-gun` | `sha256:bf2d4e790ac2854c2a4dbef877b4b87bf8a482552b853bd4d6d88787496a2141` | `sha256:b98573a7c09e76e201fb4c56e0bcfcd1bef7538a4478bfb87ff8081b1648cbec` | `sha256:7737e6733d489551623f53a238f8ec2eaecc713abd9cdec3a78d66c0aeec6fc3` | schema, asserted_status, asserted_at, generation, supersedes, status, valid_until, relations |
| 32 | `f7-watcher-optimization` | `sha256:aebc4980fe5107d43a7d2dd7aed459f8ef3632d0a7877dc2d68399510bd222c3` | `sha256:585566379dfb13b62f8bfa6d45c9b78c3c07c03d5757ee2fde5911f487413668` | `sha256:d913e0998679b5ac3f0494ca7ac279da7e36e2036fd26413f993feadc24090ca` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 33 | `f8-delegation-presentation` | `sha256:d55e2ed13988336e5c36b2892ed8386afee83075929b91d9e5cf6fdbfe9230cc` | `sha256:d60686c9dbdd090871af039748284da9ef738ba68ff07bfa21465a73dcfdee05` | `sha256:79639bf80337f68dcec1c4ea34b8befbae0044007205991b6598be47eaeb2891` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 34 | `f9-blackbox` | `sha256:ef7cc78ab1e9b3eb259c8bbbd2f19e443060afdd01ff0cf9d6e487ca1b07b353` | `sha256:9704d21641496f7a7f52e0d3d965e8a150300b7a0e6d6c68f375dcfaecf2e071` | `sha256:995b2327aff67e42db0f232608d61ceaffbadf9adbbb9067e9fd416a38f3d0c2` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 35 | `popper-sword` | `sha256:54fd8cf6405af3584117e8f83ecdc88ffa339e99f7401cff986f6d4f33196b68` | `sha256:035636be1ee81de673af556f489aed6fd531fe25ff76e65c5467018a58580087` | `sha256:97c19e81e8f222c49b81564a4952a2ddd438090dce73016beb5a69bef49d28cf` | schema, asserted_status, asserted_at, generation, supersedes, status, relations |
| 36 | `s0-preparation` | `sha256:96cab008c6c1a8c642270f2066549a40db9da9e2c1866af4ce9f27f2aebf05b2` | `sha256:91a2b14798b2d7c0cfb2abc8da3c0adf7e5915c93a3ec3b4b2f8aeaf1ec8a7cd` | `sha256:df3b6d30926b3599dff0c4650bd3822a405de86e19538e820429283c9302ab9b` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 37 | `s1-activation` | `sha256:c4dd5c4e6476d1ba6de19b6bb4ec88880c01b774509c644f30581b8c193b055d` | `sha256:4f15ce952b2157fc62d6ccc10967099e6dd3bcc135c1e7eee07ab15444768957` | `sha256:4bdd33c96a5de7eefcd3180d46efb138bf664a3aead4b5774b28983a4e38c089` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 38 | `s2-b-delegation` | `sha256:bee79b9d7c0f2089e10118c8c832cb5fc9844909301d1288192de0b708fa7d93` | `sha256:7cee5883b2b5b36970a4a7f0c741c7c6585c7cb533b6f901c4b30a5b8645cf8e` | `sha256:d9dead8c80056be8e03fa6c3adf715cc09c2744fe66d42ac0643e690d11c6b05` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 39 | `s2-continuity` | `sha256:5c8d22a597c8ef8a7c8be45407d2edd41df813d180823a5ca66afeb8e3e99c15` | `sha256:6214d58c5fe83bedeaec0d52d3dcaf138e2e18f76ba29869a61601a6778dfd84` | `sha256:6c8f40b56030a8583befb8990c0bad0a082f6326cbfec785389d1381f1f0e210` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 40 | `s3a-power-control` | `sha256:9bad2a4ab41b70427122bc8c6e226d3cf6c04bede819ba15370d127c060c38ad` | `sha256:656f7c56029e369b13efb80d7e2e8069748712e46c1ff3d40923d1206db625ab` | `sha256:e93ee6aab4b9ef7ee3b82ae9e4f953edb8a05c5fa019c3711ec2cc8b8f3bae68` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 41 | `s3b-idempotency-branch` | `sha256:6d5078c96f30c0fcaa0fb77e515cc3393ce6fd4523e662ed6ba51d3e57bc2c95` | `sha256:436e15e6b433806869939c4c7ab88549af534eb79a234b20c7158515558ce825` | `sha256:a3a6670cafc886e183886ed725cd2d6fbf6d2532a1d9bfde7ad6799c64401dbe` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 42 | `s3b-independent-review` | `sha256:eb9655965c252f5377d9ebe9f266323046033204c8feabf82810b090ef7d5eec` | `sha256:c015370962a9fa68ef82ec2078ce89534952715aedd0c4a3aeb498fccf84d16f` | `sha256:d50586fa0d1ce0453db00a004a011dfb4b9e107564dfff201c9941529b146509` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 43 | `s5-finalization` | `sha256:6ec5669f70dcb254abe356dfaf3a31274ee9da561cbb23501ec365d14bf5c8c1` | `sha256:ab09fe900a8f97ba9feff5f1930fcde7d24d86a47a5f96fb8540423fceadcb3b` | `sha256:77ddac34758c0622382401e242cc5bd24941682c94171fff50651a1ca36e7792` | schema, asserted_status, asserted_at, generation, supersedes, relations |
| 44 | `unfreeze-tune-anchor-purification` | `sha256:0101777c43f0ea3fcaa5380e2656486efd8527708d3234f5431a83cd26bd05a7` | `sha256:cc69b1b39ce5ba6b361c4d32bb878451c8460e235d10d6fceab35cfde1356ed1` | `sha256:d805a445ff1c7909e502f18411924e7888e7c9efc91565e1ddc52fb1d4d38b92` | schema, asserted_status, asserted_at, generation, supersedes, relations |

## 5. 正文不变 / 源 SHA 变更说明

- `body_bytes`：44/44 发布前/后完全相同（`B1_PUBLISH_CHECKS.json` 与 `B1_PUBLISH_VERIFY.json` 双证）。
- `body_hash`：44/44 declared == recomputed == 发布前源（未变）。
- `document_bytes_sha256`（整文件）：因 header 变更而变，逐篇记录于 §4 的 before/after；这是 header-only 发布的预期。
- 发布前 44 篇完整字节已备份：`test_reports/f37/hsg/migration_v2/b1/rollback/20261119_pre_publish/docs/`（含 `MANIFEST.json` 的 SHA/body_hash）。

## 6. Relations

- 仅 `s3a-power-control` 有 3 条 `depends_on`：`h14.task.s1-activation` / `h14.task.s2-b-delegation` / `h14.task.s2-continuity`。
- 其余 43 篇 `relations=[]`（显式空，不推断）。
- 无 self / 无派生 / 无 demo 边 / 无 `supersedes` 重复边；最大 3 ≤ 8。

## 7. Snapshot 重算（before / after）

| 字段 | before | after |
|---|---|---|
| root | `sha256:874ec35b5d2330d410c391aa4cf0f785c001a90da2194447c5c03c4aa2d309a8` | `sha256:3af74ba9dcbad2cd0e5bf16bd97a8cc64682bf0a1cf153374bda9eb7d0a039ba` |
| state | {"I": "intact", "V": "suspect(1)", "C": "complete", "S": "open(1)"} | {"I": "intact", "V": "unknown", "C": "complete", "S": "open(1)"} |
| counts.status | {"closed": 32, "declared": 11, "unverified": 1} | {"closed": 30, "declared": 13, "unverified": 1} |
| settled | {"settled": 32, "open": 11, "unknown": 1, "conflict": 0} | {"settled": 30, "open": 13, "unknown": 1, "conflict": 0} |
| state_counts | {"I": {"intact": 43, "unknown": 1}, "V": {"suspect": 12, "valid": 32}, "C": {"complete": 44}, "S": {"settled": 32, "open": 11, "unknown": 1, "conflict": 0}} | {"I": {"intact": 43, "unknown": 1}, "V": {"unknown": 44}, "C": {"complete": 44}, "S": {"settled": 30, "open": 13, "unknown": 1, "conflict": 0}} |
| view constellation | 46/44 | 46/47 |
| view task | 47/46 | 47/46 |
| view evidence | 101/228 | 101/228 |
| view time | 46/87 | 46/87 |
| view responsibility | 50/95 | 50/95 |

- before root == 旧 pin `874ec35b…`；after root = `3af74ba9…`（由 header 的 asserted_at/status/generation/relations 变化驱动）。
- 视图仅 constellation 边数 44→47（+3 条 v2 declared relations）；其余视图不变。
- V 分量由 `suspect(1)` → `unknown`：这是 asserted_status 恢复 H-14a 原文后的真实结果（原文长句不命中 valid/suspect 词表），不是回归。

## 8. 独立重算与 oracle

- 独立复核叶：`general`，`task_id = ses_e0d13aa88ffeJI6B0jG820DjDj`。
- 独立结论：**PASS**，diff=0；独立 root `sha256:3af74ba9dcbad2cd0e5bf16bd97a8cc64682bf0a1cf153374bda9eb7d0a039ba` == snapshot root。
- 脚本 `publish/b1_independent_review.py`（stdlib-only，不 import producer/core/extractors/views）。
- state44 采用独立重算：`B1_STATE44_ADOPTION.json`（preimage `sha256:00a5ce6f9bb083cb190cd65b5d61cb2c851d0e35aad69993739c5475cca04f73` → after `sha256:5daccfa5cbabfb42d69100872da254788d53754a516e26f23fdf4386187e141d`）。
- oracle 提案：`publish/oracle_repin_proposal.json`；独立复核 **APPROVE**（`ORACLE_REPIN_REVIEW.json`）。
- 显式 pin：旧 `sha256:874ec35b5d2330d410c391aa4cf0f785c001a90da2194447c5c03c4aa2d309a8`（immutable preimage: `test_reports/f37/hsg/migration_v2/b1/rollback/20261119_pre_publish/preimage/oracle_frozen.json`）→ 新 `sha256:3af74ba9dcbad2cd0e5bf16bd97a8cc64682bf0a1cf153374bda9eb7d0a039ba`（`sha256:d1992ce4e74c545f2d199a27e1f7c0d7e678ea36e30de751b35808238bf957ad`）。
- `real_snapshot.py --selfcheck`：exit 0，oracle match、audit_crosscheck `diff=[]`、red-first 9/9 passed、green passed。

## 9. F40 / UI 8779

- 适用 F40 probe（`publish/probe_ui_snapshot.py`）：**PASS**，run `20261119T084716Z_14880`；
  经 F40 适配器启动 `ui/serve.py`（静态服务，非 dev/核/桥）验证 8779：页面 200、snapshot 200、schema v2、44 members、root 匹配、counts/state/relations 匹配。
- `probe_v3`：**FAIL 10/463**（run `20261119T084746Z_18628`）。
  10 条失败全部是**发布前旧预期**被真相发布证伪，不是产品缺陷：
  - `1440x900.relation_from_snapshot` → stale copy: expects 'v2 声明 0 条 / 待正式录入'; now 3 declared v2 relations
  - `1440x900.verdict_demo_endpoint` → intended status correction: f37-homura-s-gun open->declared => '推进中'
  - `1440x900.demo_nonendpoint_zero` → stale copy: v1 '本批尚未记录' -> v2 'v2 未声明关系'
  - `1440x900.stats_no_claim` → stale forbidden-word: new legit line '3 条声明关系（v2）' contains '声明'
  - `demo_missing.badge_real_zero` → real relations are now 3 (demo file removed does not zero declared relations)
  - `demo_missing.zero_relation` → same: real relations are now 3
  - `relations.fixture_model` → fixture baseline assumed real-relation count 0; now +3 declared depends_on
  - `relations.fixture_dossier_h14.task.converge-s45-unified` → stale copy: '本批尚未记录' -> 'v2 未声明关系'
  - `relations.boundary_model` → fixture baseline assumed real-relation count 0; now +3 declared depends_on
  - `relations.boundary_dossier_h14.task.f10-website-progress-tree` → stale copy: '本批尚未记录' -> 'v2 未声明关系'
  - 处置：不把失败改写成 PASS；登记为 **probe_v3 预期重基线（新行为测试扩展）** 残余，另行处理。发布 gate 采用适用 snapshot probe。
  - 8779 静态服务已按自身 PID 树关闭（`taskkill /PID 3252 /T/F`），端口已释放。

## 10. 回滚证据

- 目录：`test_reports/f37/hsg/migration_v2/b1/rollback/20261119_pre_publish/`
- `docs/`：44 篇发布前完整字节；`MANIFEST.json` 记录每篇 `sha256` / `body_hash` / `bytes`。
- `preimage/`：`real_snapshot.json` / `oracle_frozen.json` / `state44.json` 发布前字节。
- 回滚口径：只恢复发布批 44 篇 + snapshot/oracle/state44 preimage；不触 public/prompt/Cherry/.eureka/.anchors。
- 本批未触发回滚。

## 11. 残余 / 限制（显式）

1. **H-14f 人类签收未发生** → 不宣称 H-14 闭合。
2. **f31 owner 未确认**：证据 hash 已对齐当前源；owner 复核待办。
3. **43 篇 relations 为空**：未做逐篇 relation curation，不推断。
4. **B2/B3 未迁**：本批只发布 44 篇 v2 header。
5. **probe_v3 预期重基线**：10 条旧预期需按新真相更新（新行为测试扩展），当前不作为 post-publish gate。
6. **V=unknown 为真相结果**：asserted_status 原文长句未命中状态词表；若后续希望 V 有语义，需另批状态词表/断言规范化决策，不得在本批偷偷回写。

## 12. 证据索引

| 文件 | 内容 |
|---|---|
| `publish/B1_PUBLISH.json` | — |
| `publish/B1_PUBLISH_CHECKS.json` | — |
| `publish/B1_PUBLISH_VERIFY.json` | — |
| `publish/B1_SNAPSHOT_BEFORE_AFTER.json` | — |
| `publish/B1_INDEPENDENT_PUBLISH.json` | — |
| `publish/state44_independent_v2.json` | — |
| `publish/B1_STATE44_ADOPTION.json` | — |
| `publish/oracle_repin_proposal.json` | — |
| `publish/ORACLE_REPIN_REVIEW.json` | — |
| `publish/B1_ORACLE_REPIN.json` | — |
| `publish/B1_F40.json` | — |
| `publish/runner_last.log` | — |
| `publish/anchor_validate_published.json` | 发布后 44 篇 L-01..L-08 机械合法性（0 violations） |
| `adapter_runs/ui_snapshot_v3/**` | 适用 F40 probe 的 result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans |
| `adapter_runs/probe_v3/**` | probe_v3 全量结果与 10 条失败明细 |
| `rollback/20261119_pre_publish/**` | 44 篇 + 3 个 preimage + MANIFEST |

