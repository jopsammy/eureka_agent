# New standard constellation sample verification

- assertions: **388 / 388 passed**
- failures: **0**
- elapsed: 21.55s (deadline 300s)
- sample: `D:\eureka_agent\test_reports\f37\hsg\ui-redesign\samples\new_standard\index.html`
- screenshots: 14

## Data facts verified

- 1 cluster `f37/b7::closure`, 86 members, 0 active, 86 archived
- asserted status 74 当前不可判定 / 8 未闭合 / 4 已闭合
- 0 supported, authority none 86, evidence 86/86
- legacy buckets remain provenance only; they never become a cluster

## Default global view

One archived constellation, collapsed to a glyph: 86 at the core, three status arcs, 8 amber gap ticks with the only named members, 4 ink sealed dots, hollow core for 0 supported, thin evidence ring, broken cartouche for authority none, and an empty dashed active slot.

## Fold and detail

Single SVG scene; the collapsed glyph and the expanded three-band constellation crossfade and scale over 320ms. Expanded = 74 outer-band undetermined stars, 8 amber open stars, 4 ink closed dots inside one boundary. Status arcs and counts filter exactly. Member click opens a 320px three-section dossier with 2 collapsibles, 3 actions, 2 aria-disabled reasons, and legacy provenance.

## Red-first proof

`redgreen_log.txt` and `redgreen_report.json`: 4 mutations (3 legacy bucket clusters, active written as 1, default expanded, 86 default labels) each raise AssertionError in RED; the untouched load passes in GREEN.

## Screenshots

- `new_standard-1600x980-collapsed.png`
- `new_standard-1600x980-expanded.png`
- `new_standard-1600x980-detail.png`
- `new_standard-1280x800-collapsed.png`
- `new_standard-1280x800-expanded.png`
- `new_standard-1280x800-detail.png`
- `new_standard-1100x760-collapsed.png`
- `new_standard-1100x760-expanded.png`
- `new_standard-1100x760-detail.png`
- `new_standard-380x720-collapsed.png`
- `new_standard-380x720-expanded.png`
- `new_standard-380x720-detail.png`
- `stability-a.png`
- `stability-b.png`

## Notes

- The requested relative script `../../new_standard/snapshot.js` is resolved by `<base href="../">` to the real input at `hsg/new_standard/snapshot.js`; the sample lives one directory below `samples/`.
- At 380px the dossier becomes full-screen instead of a 320px side panel; the 320px measurement is asserted at 1600/1280/1100.
- Sample-only work: no dev stack, kernel, bridge, module, public contract, or anchor state was touched.

## Passed checks

- [x] `data` A01 snapshot loaded | {'ok': True, 'schema': 'hsg-new-standard-snapshot/v1', 'clusters': 1, 'claims': 86, 'counts': {'active': 0, 'archived': 86, 'total': 86}, 'cluster': {'key': 'f37/b7::closure', 'scope': 'f37/b7', 'claim_type': 'closure', 'members': 86, 'status_counts': {'当前不可判定': 74, '未闭合': 8, '已闭合': 4}, 'evidence_present': 86, 'authority_none': 86, 'supported': 0, 'source': 'archive', 'note': '唯一 cluster；旧三桶只作 claims[].legacy_bucket provenance，不是 topology。'}, 'status': {'当前不可判定': 74, '未闭合': 8, '已闭合': 4}, 'supported': 0, 'authorityNone': 86, 'evidence': 86, 'legacy': 86}
- [x] `data` A02 data has exactly 1 cluster | 1
- [x] `data` A03 data has 86 claims | 86
- [x] `data` A04 counts active 0 archived 86 total 86 | {'active': 0, 'archived': 86, 'total': 86}
- [x] `data` A05 cluster members 86 | 86
- [x] `data` A06 cluster status 74/8/4 | {'当前不可判定': 74, '未闭合': 8, '已闭合': 4}
- [x] `data` A07 cluster supported 0 | 0
- [x] `data` A08 cluster authority none 86 | 86
- [x] `data` A09 cluster evidence 86 | 86
- [x] `data` A10 claims status totals 74/8/4 | {'当前不可判定': 74, '未闭合': 8, '已闭合': 4}
- [x] `data` A11 claims supported true 0 | 0
- [x] `data` A12 claims authority none 86 | 86
- [x] `data` A13 claims evidence present 86 | 86
- [x] `data` A14 all claims carry legacy provenance | 86
- [x] `dom` B01 exactly one data-cluster element | ['f37/b7::closure']
- [x] `dom` B02 cluster key f37/b7::closure | ['f37/b7::closure']
- [x] `dom` B03 cluster count 86 | 86
- [x] `dom` B04 active count 0 | 0
- [x] `dom` B05 archived count 86 | 86
- [x] `dom` B06 supported count 0 | 0
- [x] `dom` B07 evidence hook 86/86 | 86/86
- [x] `dom` B08 authority none hook 86 | 86
- [x] `dom` B09 86 claim elements | 86
- [x] `dom` B10 86 unique claim ids | 86
- [x] `dom` B11 dom status totals 74/8/4 | {'当前不可判定': 74, '未闭合': 8, '已闭合': 4}
- [x] `dom` B12 no supported claim | 0
- [x] `dom` B13 no active claim | 0
- [x] `dom` B14 all claims evidence true | 86
- [x] `dom` B15 all claims authority none | 86
- [x] `dom` B16 one evidence ring | 2
- [x] `dom` B17 hollow core present | 2
- [x] `dom` B18 three status arcs | [1, 1, 1]
- [x] `dom` B19 eight amber gap ticks | 8
- [x] `dom` B20 core says 0 supported | 0 supported
- [x] `dom` B21 evidence caption 86/86 | evidence 86/86
- [x] `dom` B22 cartouche says authority none | authority none
- [x] `dom` B23 active slot is empty | active
- [x] `dom` B24 fold collapsed by default | collapsed
- [x] `dom` B25 topbar height <= 44 | 44
- [x] `text` C01 default persistent text <= 130 chars | 108: Atlas1cluster·0active·86archived展开?f37/b7authoritynoneactive86members74当前不可判定8未闭合4已闭合0supportedevidence86/86
- [x] `text` C02 archived appears once | ['archived']
- [x] `text` C03 no duplicated zhongguo-guidang | 0
- [x] `text` C04 no em dash in visible text | Atlas
1 cluster · 0 active · 86 archived
展开
?
f37/b7
authority none
active
86
members
74当前不可判定
8未闭合
4已闭合
0 supported
evidence 86/86
F24:CG:C1:B…-3835538
F24:CG:C1:V…-3669199
F24:CG:C1:V…-6535524
S3a:C
- [x] `text` C05 no em dash in document html
- [x] `text` C06 no legacy bucket in default view | Atlas1cluster·0active·86archived展开?f37/b7authoritynoneactive86members74当前不可判定8未闭合4已闭合0supportedevidence86/86
- [x] `text` C07 no manual far/mid/near control
- [x] `surface` C08 no left rail | 0
- [x] `surface` C09 no focusbar | 0
- [x] `surface` C10 no bottom bar | 0
- [x] `surface` C11 no question strip | 0
- [x] `surface` C12 no three bucket shells | 0
- [x] `surface` C13 legacy never a cluster | 0
- [x] `surface` C14 no canvas starfield
- [x] `layout` C15 label and caption text not clipped | []
- [x] `labels` D01 visible key labels == 8 | [8, 8]
- [x] `labels` D02 every named label is an open claim | []
- [x] `labels` D03 closed claims carry no names
- [x] `visual` E01 no purple/blue colors | []
- [x] `visual` E02 no glow shadow or filter | []
- [x] `motion` E03 no idle looping animation | []
- [x] `layout` F01 annotations stay inside map | []
- [x] `layout` F02 no horizontal overflow | [1600, 1600]
- [x] `layout` F03 no vertical overflow | [980, 980]
- [x] `layout` F04 no data warning | True
- [x] `layout` F05 help hidden by default | True
- [x] `data` A15 only snapshot external script | ['../../new_standard/snapshot.js']
- [x] `dom` B01 exactly one data-cluster element | ['f37/b7::closure']
- [x] `dom` B02 cluster key f37/b7::closure | ['f37/b7::closure']
- [x] `dom` B03 cluster count 86 | 86
- [x] `dom` B04 active count 0 | 0
- [x] `dom` B05 archived count 86 | 86
- [x] `dom` B06 supported count 0 | 0
- [x] `dom` B07 evidence hook 86/86 | 86/86
- [x] `dom` B08 authority none hook 86 | 86
- [x] `dom` B09 86 claim elements | 86
- [x] `dom` B10 86 unique claim ids | 86
- [x] `dom` B11 dom status totals 74/8/4 | {'当前不可判定': 74, '未闭合': 8, '已闭合': 4}
- [x] `dom` B12 no supported claim | 0
- [x] `dom` B13 no active claim | 0
- [x] `dom` B14 all claims evidence true | 86
- [x] `dom` B15 all claims authority none | 86
- [x] `dom` B16 one evidence ring | 2
- [x] `dom` B17 hollow core present | 2
- [x] `dom` B18 three status arcs | [1, 1, 1]
- [x] `dom` B19 eight amber gap ticks | 8
- [x] `dom` B20 core says 0 supported | 0 supported
- [x] `dom` B21 evidence caption 86/86 | evidence 86/86
- [x] `dom` B22 cartouche says authority none | authority none
- [x] `dom` B23 active slot is empty | active
- [x] `dom` B24 fold collapsed by default | collapsed
- [x] `dom` B25 topbar height <= 44 | 44
- [x] `text` C01 default persistent text <= 130 chars | 108: Atlas1cluster·0active·86archived展开?f37/b7authoritynoneactive86members74当前不可判定8未闭合4已闭合0supportedevidence86/86
- [x] `text` C02 archived appears once | ['archived']
- [x] `text` C03 no duplicated zhongguo-guidang | 0
- [x] `text` C04 no em dash in visible text | Atlas
1 cluster · 0 active · 86 archived
展开
?
f37/b7
authority none
active
86
members
74当前不可判定
8未闭合
4已闭合
0 supported
evidence 86/86
F24:CG:C1:B…-3835538
F24:CG:C1:V…-3669199
F24:CG:C1:V…-6535524
S3a:C
- [x] `text` C05 no em dash in document html
- [x] `text` C06 no legacy bucket in default view | Atlas1cluster·0active·86archived展开?f37/b7authoritynoneactive86members74当前不可判定8未闭合4已闭合0supportedevidence86/86
- [x] `text` C07 no manual far/mid/near control
- [x] `surface` C08 no left rail | 0
- [x] `surface` C09 no focusbar | 0
- [x] `surface` C10 no bottom bar | 0
- [x] `surface` C11 no question strip | 0
- [x] `surface` C12 no three bucket shells | 0
- [x] `surface` C13 legacy never a cluster | 0
- [x] `surface` C14 no canvas starfield
- [x] `layout` C15 label and caption text not clipped | []
- [x] `labels` D01 visible key labels == 8 | [8, 8]
- [x] `labels` D02 every named label is an open claim | []
- [x] `labels` D03 closed claims carry no names
- [x] `visual` E01 no purple/blue colors | []
- [x] `visual` E02 no glow shadow or filter | []
- [x] `motion` E03 no idle looping animation | []
- [x] `layout` F01 annotations stay inside map | []
- [x] `layout` F02 no horizontal overflow | [1600, 1600]
- [x] `layout` F03 no vertical overflow | [980, 980]
- [x] `layout` F04 no data warning | True
- [x] `layout` F05 help hidden by default | True
- [x] `state` G01 1600x980 collapsed initial | collapsed
- [x] `state` G02 1600x980 no console errors | {'pageerror': [], 'console': []}
- [x] `fold` G03 1600x980 expand sets expanded | expanded
- [x] `fold` G04 1600x980 86 members visible when expanded | 86
- [x] `fold` G05 1600x980 fold button text is close | 收起
- [x] `fold` G06 1600x980 fold transition is 320ms | ['0.32s, 0.32s', '0.32s, 0.32s']
- [x] `fold` G07 1600x980 labels survive expansion | [8, 8]
- [x] `detail` G08 1600x980 dossier opens | False
- [x] `detail` G09 1600x980 dossier width 320 | 320
- [x] `detail` G10 1600x980 three sections present | [True, True, True]
- [x] `detail` G11 1600x980 two collapsibles | 2
- [x] `detail` G12 1600x980 three enabled actions | 3
- [x] `detail` G13 1600x980 two aria-disabled with reasons | [['背书', True, 'authority none，缺少背书主体'], ['提升支持', True, 'supported false，缺少见证支持']]
- [x] `detail` G14 1600x980 legacy provenance shown in dossier | provenance · legacy_open
- [x] `detail` G15 1600x980 provenance is not a cluster | 0
- [x] `detail` G16 1600x980 first screen <= 10 lines | 10
- [x] `detail` G17 1600x980 focus enters dossier
- [x] `detail` G18 1600x980 dossier fits viewport | [1280, 1600]
- [x] `detail` G19 1600x980 Escape closes dossier | True
- [x] `detail` G20 1600x980 focus returns to member | {'hidden': True, 'focusClaim': 'legacy.F24:CG:C1:B03-D08-3835538', 'focusTag': 'g', 'sel': 'legacy.F24:CG:C1:B03-D08-3835538'}
- [x] `state` G20b 1600x980 selection survives fold | {'id': 'legacy.F24:CG:C1:B03-D08-3835538', 'selectedClass': True, 'fold': 'expanded'}
- [x] `fold` G21 1600x980 collapse returns to collapsed | collapsed
- [x] `fold` G22 1600x980 collapsed hides expanded members | 0
- [x] `fold` G23 1600x980 filter cleared after escape chain | none
- [x] `dom` B01 exactly one data-cluster element | ['f37/b7::closure']
- [x] `dom` B02 cluster key f37/b7::closure | ['f37/b7::closure']
- [x] `dom` B03 cluster count 86 | 86
- [x] `dom` B04 active count 0 | 0
- [x] `dom` B05 archived count 86 | 86
- [x] `dom` B06 supported count 0 | 0
- [x] `dom` B07 evidence hook 86/86 | 86/86
- [x] `dom` B08 authority none hook 86 | 86
- [x] `dom` B09 86 claim elements | 86
- [x] `dom` B10 86 unique claim ids | 86
- [x] `dom` B11 dom status totals 74/8/4 | {'当前不可判定': 74, '未闭合': 8, '已闭合': 4}
- [x] `dom` B12 no supported claim | 0
- [x] `dom` B13 no active claim | 0
- [x] `dom` B14 all claims evidence true | 86
- [x] `dom` B15 all claims authority none | 86
- [x] `dom` B16 one evidence ring | 2
- [x] `dom` B17 hollow core present | 2
- [x] `dom` B18 three status arcs | [1, 1, 1]
- [x] `dom` B19 eight amber gap ticks | 8
- [x] `dom` B20 core says 0 supported | 0 supported
- [x] `dom` B21 evidence caption 86/86 | evidence 86/86
- [x] `dom` B22 cartouche says authority none | authority none
- [x] `dom` B23 active slot is empty | active
- [x] `dom` B24 fold collapsed by default | collapsed
- [x] `dom` B25 topbar height <= 44 | 44
- [x] `text` C01 default persistent text <= 130 chars | 108: Atlas1cluster·0active·86archived展开?f37/b7authoritynoneactive86members74当前不可判定8未闭合4已闭合0supportedevidence86/86
- [x] `text` C02 archived appears once | ['archived']
- [x] `text` C03 no duplicated zhongguo-guidang | 0
- [x] `text` C04 no em dash in visible text | Atlas
1 cluster · 0 active · 86 archived
展开
?
f37/b7
authority none
active
86
members
74当前不可判定
8未闭合
4已闭合
0 supported
evidence 86/86
F24:CG:C1:B…-3835538
F24:CG:C1:V…-3669199
F24:CG:C1:V…-6535524
S3a:C
- [x] `text` C05 no em dash in document html
- [x] `text` C06 no legacy bucket in default view | Atlas1cluster·0active·86archived展开?f37/b7authoritynoneactive86members74当前不可判定8未闭合4已闭合0supportedevidence86/86
- [x] `text` C07 no manual far/mid/near control
- [x] `surface` C08 no left rail | 0
- [x] `surface` C09 no focusbar | 0
- [x] `surface` C10 no bottom bar | 0
- [x] `surface` C11 no question strip | 0
- [x] `surface` C12 no three bucket shells | 0
- [x] `surface` C13 legacy never a cluster | 0
- [x] `surface` C14 no canvas starfield
- [x] `layout` C15 label and caption text not clipped | []
- [x] `labels` D01 visible key labels == 8 | [8, 8]
- [x] `labels` D02 every named label is an open claim | []
- [x] `labels` D03 closed claims carry no names
- [x] `visual` E01 no purple/blue colors | []
- [x] `visual` E02 no glow shadow or filter | []
- [x] `motion` E03 no idle looping animation | []
- [x] `layout` F01 annotations stay inside map | []
- [x] `layout` F02 no horizontal overflow | [1280, 1280]
- [x] `layout` F03 no vertical overflow | [800, 800]
- [x] `layout` F04 no data warning | True
- [x] `layout` F05 help hidden by default | True
- [x] `state` G01 1280x800 collapsed initial | collapsed
- [x] `state` G02 1280x800 no console errors | {'pageerror': [], 'console': []}
- [x] `fold` G03 1280x800 expand sets expanded | expanded
- [x] `fold` G04 1280x800 86 members visible when expanded | 86
- [x] `fold` G05 1280x800 fold button text is close | 收起
- [x] `fold` G06 1280x800 fold transition is 320ms | ['0.32s, 0.32s', '0.32s, 0.32s']
- [x] `fold` G07 1280x800 labels survive expansion | [8, 8]
- [x] `detail` G08 1280x800 dossier opens | False
- [x] `detail` G09 1280x800 dossier width 320 | 320
- [x] `detail` G10 1280x800 three sections present | [True, True, True]
- [x] `detail` G11 1280x800 two collapsibles | 2
- [x] `detail` G12 1280x800 three enabled actions | 3
- [x] `detail` G13 1280x800 two aria-disabled with reasons | [['背书', True, 'authority none，缺少背书主体'], ['提升支持', True, 'supported false，缺少见证支持']]
- [x] `detail` G14 1280x800 legacy provenance shown in dossier | provenance · legacy_open
- [x] `detail` G15 1280x800 provenance is not a cluster | 0
- [x] `detail` G16 1280x800 first screen <= 10 lines | 10
- [x] `detail` G17 1280x800 focus enters dossier
- [x] `detail` G18 1280x800 dossier fits viewport | [960, 1280]
- [x] `detail` G19 1280x800 Escape closes dossier | True
- [x] `detail` G20 1280x800 focus returns to member | {'hidden': True, 'focusClaim': 'legacy.F24:CG:C1:B03-D08-3835538', 'focusTag': 'g', 'sel': 'legacy.F24:CG:C1:B03-D08-3835538'}
- [x] `state` G20b 1280x800 selection survives fold | {'id': 'legacy.F24:CG:C1:B03-D08-3835538', 'selectedClass': True, 'fold': 'expanded'}
- [x] `fold` G21 1280x800 collapse returns to collapsed | collapsed
- [x] `fold` G22 1280x800 collapsed hides expanded members | 0
- [x] `fold` G23 1280x800 filter cleared after escape chain | none
- [x] `dom` B01 exactly one data-cluster element | ['f37/b7::closure']
- [x] `dom` B02 cluster key f37/b7::closure | ['f37/b7::closure']
- [x] `dom` B03 cluster count 86 | 86
- [x] `dom` B04 active count 0 | 0
- [x] `dom` B05 archived count 86 | 86
- [x] `dom` B06 supported count 0 | 0
- [x] `dom` B07 evidence hook 86/86 | 86/86
- [x] `dom` B08 authority none hook 86 | 86
- [x] `dom` B09 86 claim elements | 86
- [x] `dom` B10 86 unique claim ids | 86
- [x] `dom` B11 dom status totals 74/8/4 | {'当前不可判定': 74, '未闭合': 8, '已闭合': 4}
- [x] `dom` B12 no supported claim | 0
- [x] `dom` B13 no active claim | 0
- [x] `dom` B14 all claims evidence true | 86
- [x] `dom` B15 all claims authority none | 86
- [x] `dom` B16 one evidence ring | 2
- [x] `dom` B17 hollow core present | 2
- [x] `dom` B18 three status arcs | [1, 1, 1]
- [x] `dom` B19 eight amber gap ticks | 8
- [x] `dom` B20 core says 0 supported | 0 supported
- [x] `dom` B21 evidence caption 86/86 | evidence 86/86
- [x] `dom` B22 cartouche says authority none | authority none
- [x] `dom` B23 active slot is empty | active
- [x] `dom` B24 fold collapsed by default | collapsed
- [x] `dom` B25 topbar height <= 44 | 44
- [x] `text` C01 default persistent text <= 130 chars | 108: Atlas1cluster·0active·86archived展开?f37/b7authoritynoneactive86members74当前不可判定8未闭合4已闭合0supportedevidence86/86
- [x] `text` C02 archived appears once | ['archived']
- [x] `text` C03 no duplicated zhongguo-guidang | 0
- [x] `text` C04 no em dash in visible text | Atlas
1 cluster · 0 active · 86 archived
展开
?
f37/b7
authority none
active
86
members
74当前不可判定
8未闭合
4已闭合
0 supported
evidence 86/86
F24:CG:C1:B…-3835538
F24:CG:C1:V…-3669199
F24:CG:C1:V…-6535524
S3a:C
- [x] `text` C05 no em dash in document html
- [x] `text` C06 no legacy bucket in default view | Atlas1cluster·0active·86archived展开?f37/b7authoritynoneactive86members74当前不可判定8未闭合4已闭合0supportedevidence86/86
- [x] `text` C07 no manual far/mid/near control
- [x] `surface` C08 no left rail | 0
- [x] `surface` C09 no focusbar | 0
- [x] `surface` C10 no bottom bar | 0
- [x] `surface` C11 no question strip | 0
- [x] `surface` C12 no three bucket shells | 0
- [x] `surface` C13 legacy never a cluster | 0
- [x] `surface` C14 no canvas starfield
- [x] `layout` C15 label and caption text not clipped | []
- [x] `labels` D01 visible key labels == 6 | [6, 6]
- [x] `labels` D02 every named label is an open claim | []
- [x] `labels` D03 closed claims carry no names
- [x] `visual` E01 no purple/blue colors | []
- [x] `visual` E02 no glow shadow or filter | []
- [x] `motion` E03 no idle looping animation | []
- [x] `layout` F01 annotations stay inside map | []
- [x] `layout` F02 no horizontal overflow | [1100, 1100]
- [x] `layout` F03 no vertical overflow | [760, 760]
- [x] `layout` F04 no data warning | True
- [x] `layout` F05 help hidden by default | True
- [x] `state` G01 1100x760 collapsed initial | collapsed
- [x] `state` G02 1100x760 no console errors | {'pageerror': [], 'console': []}
- [x] `fold` G03 1100x760 expand sets expanded | expanded
- [x] `fold` G04 1100x760 86 members visible when expanded | 86
- [x] `fold` G05 1100x760 fold button text is close | 收起
- [x] `fold` G06 1100x760 fold transition is 320ms | ['0.32s, 0.32s', '0.32s, 0.32s']
- [x] `fold` G07 1100x760 labels survive expansion | [6, 6]
- [x] `detail` G08 1100x760 dossier opens | False
- [x] `detail` G09 1100x760 dossier width 320 | 320
- [x] `detail` G10 1100x760 three sections present | [True, True, True]
- [x] `detail` G11 1100x760 two collapsibles | 2
- [x] `detail` G12 1100x760 three enabled actions | 3
- [x] `detail` G13 1100x760 two aria-disabled with reasons | [['背书', True, 'authority none，缺少背书主体'], ['提升支持', True, 'supported false，缺少见证支持']]
- [x] `detail` G14 1100x760 legacy provenance shown in dossier | provenance · legacy_open
- [x] `detail` G15 1100x760 provenance is not a cluster | 0
- [x] `detail` G16 1100x760 first screen <= 10 lines | 10
- [x] `detail` G17 1100x760 focus enters dossier
- [x] `detail` G18 1100x760 dossier fits viewport | [780, 1100]
- [x] `detail` G19 1100x760 Escape closes dossier | True
- [x] `detail` G20 1100x760 focus returns to member | {'hidden': True, 'focusClaim': 'legacy.F24:CG:C1:B03-D08-3835538', 'focusTag': 'g', 'sel': 'legacy.F24:CG:C1:B03-D08-3835538'}
- [x] `state` G20b 1100x760 selection survives fold | {'id': 'legacy.F24:CG:C1:B03-D08-3835538', 'selectedClass': True, 'fold': 'expanded'}
- [x] `fold` G21 1100x760 collapse returns to collapsed | collapsed
- [x] `fold` G22 1100x760 collapsed hides expanded members | 0
- [x] `fold` G23 1100x760 filter cleared after escape chain | none
- [x] `dom` B01 exactly one data-cluster element | ['f37/b7::closure']
- [x] `dom` B02 cluster key f37/b7::closure | ['f37/b7::closure']
- [x] `dom` B03 cluster count 86 | 86
- [x] `dom` B04 active count 0 | 0
- [x] `dom` B05 archived count 86 | 86
- [x] `dom` B06 supported count 0 | 0
- [x] `dom` B07 evidence hook 86/86 | 86/86
- [x] `dom` B08 authority none hook 86 | 86
- [x] `dom` B09 86 claim elements | 86
- [x] `dom` B10 86 unique claim ids | 86
- [x] `dom` B11 dom status totals 74/8/4 | {'当前不可判定': 74, '未闭合': 8, '已闭合': 4}
- [x] `dom` B12 no supported claim | 0
- [x] `dom` B13 no active claim | 0
- [x] `dom` B14 all claims evidence true | 86
- [x] `dom` B15 all claims authority none | 86
- [x] `dom` B16 one evidence ring | 2
- [x] `dom` B17 hollow core present | 2
- [x] `dom` B18 three status arcs | [1, 1, 1]
- [x] `dom` B19 eight amber gap ticks | 8
- [x] `dom` B20 core says 0 supported | 0 supported
- [x] `dom` B21 evidence caption 86/86 | evidence 86/86
- [x] `dom` B22 cartouche says authority none | authority none
- [x] `dom` B23 active slot is empty | active
- [x] `dom` B24 fold collapsed by default | collapsed
- [x] `dom` B25 topbar height <= 44 | 44
- [x] `text` C01 default persistent text <= 130 chars | 102: 1cluster·0active·86archived展开?f37/b7::closure86members74当前不可判定8未闭合4已闭合0activeempty0supportedhollowcore
- [x] `text` C02 archived appears once | ['archived']
- [x] `text` C03 no duplicated zhongguo-guidang | 0
- [x] `text` C04 no em dash in visible text | 1 cluster · 0 active · 86 archived
展开
?
f37/b7::closure
86 members
74 当前不可判定
8 未闭合
4 已闭合
0 active
empty
0 supported
hollow core
- [x] `text` C05 no em dash in document html
- [x] `text` C06 no legacy bucket in default view | 1cluster·0active·86archived展开?f37/b7::closure86members74当前不可判定8未闭合4已闭合0activeempty0supportedhollowcore
- [x] `text` C07 no manual far/mid/near control
- [x] `surface` C08 no left rail | 0
- [x] `surface` C09 no focusbar | 0
- [x] `surface` C10 no bottom bar | 0
- [x] `surface` C11 no question strip | 0
- [x] `surface` C12 no three bucket shells | 0
- [x] `surface` C13 legacy never a cluster | 0
- [x] `surface` C14 no canvas starfield
- [x] `layout` C15 label and caption text not clipped | []
- [x] `labels` D01 visible key labels == 0 | [0, 0]
- [x] `labels` D03 closed claims carry no names
- [x] `visual` E01 no purple/blue colors | []
- [x] `visual` E02 no glow shadow or filter | []
- [x] `motion` E03 no idle looping animation | []
- [x] `layout` F01 annotations stay inside map | []
- [x] `layout` F02 no horizontal overflow | [380, 380]
- [x] `layout` F03 no vertical overflow | [720, 720]
- [x] `layout` F04 no data warning | True
- [x] `layout` F05 help hidden by default | True
- [x] `state` G01 380x720 collapsed initial | collapsed
- [x] `state` G02 380x720 no console errors | {'pageerror': [], 'console': []}
- [x] `fold` G03 380x720 expand sets expanded | expanded
- [x] `fold` G04 380x720 86 members visible when expanded | 86
- [x] `fold` G05 380x720 fold button text is close | 收起
- [x] `fold` G06 380x720 fold transition is 320ms | ['0.32s, 0.32s', '0.32s, 0.32s']
- [x] `fold` G07 380x720 labels survive expansion | [0, 0]
- [x] `detail` G08 380x720 dossier opens | False
- [x] `detail` G09 380x720 dossier takes full width | 380
- [x] `detail` G10 380x720 three sections present | [True, True, True]
- [x] `detail` G11 380x720 two collapsibles | 2
- [x] `detail` G12 380x720 three enabled actions | 3
- [x] `detail` G13 380x720 two aria-disabled with reasons | [['背书', True, 'authority none，缺少背书主体'], ['提升支持', True, 'supported false，缺少见证支持']]
- [x] `detail` G14 380x720 legacy provenance shown in dossier | provenance · legacy_open
- [x] `detail` G15 380x720 provenance is not a cluster | 0
- [x] `detail` G16 380x720 first screen <= 10 lines | 10
- [x] `detail` G17 380x720 focus enters dossier
- [x] `detail` G18 380x720 dossier fits viewport | [0, 380]
- [x] `detail` G19 380x720 Escape closes dossier | True
- [x] `detail` G20 380x720 focus returns to member | {'hidden': True, 'focusClaim': None, 'focusTag': 'BUTTON', 'sel': 'legacy.F24:CG:C1:B03-D08-3835538'}
- [x] `state` G20b 380x720 selection survives fold | {'id': 'legacy.F24:CG:C1:B03-D08-3835538', 'selectedClass': True, 'fold': 'expanded'}
- [x] `fold` G21 380x720 collapse returns to collapsed | collapsed
- [x] `fold` G22 380x720 collapsed hides expanded members | 0
- [x] `fold` G23 380x720 filter cleared after escape chain | none
- [x] `filter` H01 filter 未闭合 -> 8 | ['未闭合', 8, 78]
- [x] `filter` H01 filter 已闭合 -> 4 | ['已闭合', 4, 82]
- [x] `filter` H01 filter 当前不可判定 -> 74 | ['当前不可判定', 74, 12]
- [x] `filter` H02 clicking active status clears filter | ['none', 86]
- [x] `filter` H03 Escape clears filter | ['none', 86]
- [x] `filter` H04 filter from collapsed auto-expands | ['expanded', 8]
- [x] `filter` H05 clear chip restores 86 | ['none', 86]
- [x] `filter` H06 filter survives collapse | ['未闭合', 'collapsed']
- [x] `filter` H07 filter restored on re-expand | ['未闭合', 8]
- [x] `filter` H08 collapsed amber arc filters open and expands | ['未闭合', 8, 'expanded']
- [x] `filter` H09 expanded closed ring filters closed | ['已闭合', 4]
- [x] `glyph` K01 clicking the glyph expands it | ['expanded', 86]
- [x] `glyph` K02 clicking the open constellation collapses it | ['collapsed', 0]
- [x] `motion` I01 idle screenshots identical after 650ms | ['e87bfe01c1fc', 'e87bfe01c1fc']
- [x] `motion` I02 idle does not run animation frames | [0, 0]
- [x] `motion` I03 no meta refresh
- [x] `motion` I04 reduced motion expands instantly | {'fold': 'expanded', 'a': '0s', 'b': '0s', 'anim': '0s'}
- [x] `motion` I05 reduced motion transition 0s | {'fold': 'expanded', 'a': '0s', 'b': '0s', 'anim': '0s'}
- [x] `mobile` J01 380 has no named labels | 0
- [x] `mobile` J02 380 keeps cluster/active/archived chip | 1 cluster · 0 active · 86 archived
- [x] `mobile` J03 380 shows fingerprint plus list | {'display': 'flex', 'rows': 1, 'text': 'f37/b7::closure\n86 members\n74 当前不可判定\n8 未闭合\n4 已闭合\n0 active\nempty\n0 supported\nhollow core'}
- [x] `mobile` J04 380 expanded lists 86 rows | 86
- [x] `mobile` J05 380 roster can scroll | {'rows': 86, 'scrollTop': 3410, 'before': 0, 'sh': 3784, 'ch': 374}

