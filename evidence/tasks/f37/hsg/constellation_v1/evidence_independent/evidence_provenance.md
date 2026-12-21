# Evidence provenance note

Date: 2026-11-18 (local, UTC+08:00)

## Implementer screenshots (pre-verification SHA256)

These hashes were taken immediately before the independent F40 re-run of
`probe_v1.py`. The backup copy used `Copy-Item -LiteralPath "...\screens\*"`
which did not expand the wildcard, so the backup was empty; the re-run then
overwrote `screens/*.png`. The original screenshot bytes are not recoverable
from this workspace. The machine evidence (`result.json`) was preserved
(sha256 CE19AE5C4FF6C6F71ABA9BD6D5D73D24E0634A4457B83543082B7EA21C465991).

```
1024x768.png                 15E96A36ABDB2895F1E01E5EA0B522B10848E7A3F2A225484C8C15074E0717CE
1440x900-collapsed.png       07E93D6000FA9D62296395EEA06D03AFA7B3F680BB4D8DABEA8689954CA6FBAA
1440x900-dossier.png         74EE7067DE27931CF3B09F24C0D9B71593FCF36705C12CC9D0EBC5D8FEAF9184
1440x900-help.png            F507E83E3FC86B41E26AE69C8D95E2EFE8B91688D5D478F3D637F4E7E1150769
1440x900-interaction-end.png A0E3ADF1CCF0A2E82164F92AC37526F75DF8CE770227820946E026FA19788646
1440x900.png                 4CCFBD7A9E9BA55A65ADEA781F2C2052C214233CE4B5E10EE664828FC3A6BD82
760x900-dossier.png          FE7F58848C9A08654AA03361DB19250B353DCA58B9ADBB90AB9D2DEAFEA9CA39
760x900.png                  FCD89942758F16DBC17B768EA790D536798AA3437C0C60AA971C59AD05078F33
```

Current `screens/*.png` are from the F40 re-run (same UI states; the `as-of`
relative age text advanced from "37 小时前" to "38 小时前" because wall-clock
time passed). They are used only for visual review, not as independent
machine assertions. Independent screenshots are in `evidence_independent/screens/`.

## UI files untouched (sha256 after verification)

```
constellation.html  1F6FF49853F490156F5706F06B49D898C751A81D4ED795A5B45AB8C0AE02C724
src/constellation.js 1A1B1430E2A2133FF5086BCC9ECF187A910219CFCE369E54394D1A761BA6AF50
README.md           F5E3F2B8F792FE165935574BD04C39207A86C61ABDBC0A4386876824F29A578B
data/real_snapshot.json CABD0154C57C16B65BEC7B99F9AA24D69D2CE2CB151065A41C9B79C60C29D29B
```

The three UI hashes match REPORT.md §6 post-change fingerprints; the snapshot
hash and mtime (2026-11-16 22:57:13) are unchanged.
