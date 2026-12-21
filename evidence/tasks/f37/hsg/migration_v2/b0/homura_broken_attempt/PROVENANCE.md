# homura_broken_attempt — preserved prior B0 staging (evidence, not an input)

> Preserved: 2026-11-19 (B0 deterministic-writer round). **Nothing here is edited or consumed by the new build.**

## What this directory is

Verbatim copies of the **previous B0 staging attempt** (`b0/staging/*.md`) plus the two prior
JSON artifacts (`BASELINE.json`, `B0_VALIDATE.json`) that were produced alongside it.

Reason for preservation: the previous attempt was reported to contain UTF-8 corruption
(e.g. `已闭�?`) while its structural validator still returned PASS — a false-green.
This directory keeps the exact prior bytes so the incident stays auditable.

## Observed state of the preserved bytes (honest note)

At copy time (2026-11-19) the preserved files decode cleanly as strict UTF-8 and contain
**zero** U+FFFD replacement characters. The reported corruption is therefore **not present in
this snapshot**; it may have been a transient/earlier copy, or a console-decoding artifact
of the reporting run. The bytes are preserved unchanged regardless — this note records what
was actually observed rather than rewriting history.

The new build does not depend on this directory: `b0/staging/` is rebuilt from the three
v1 source documents by `b0/b0_builder.py`.

## Preserved file fingerprints (sha256)

| file | bytes | sha256 |
|---|---|---|
| s1-activation.md | 6819 | 55f98ee29c7229c260f419d50182f59feb50903452dc82fb248db209e8ba2e1f |
| s2-b-delegation.md | 6426 | 83c9fea29348478c304e4ecf2b3c7fc684bcd7a0eb321f4f72b2bb48ba386195 |
| s3a-power-control.md | 7324 | 194f4d5f5a53ebd85e6319da51b3fa0febc45096483cc6ae1f8a831ff19d0c68 |
| BASELINE.json | 7956 | ba235557ae926e48f928cd512a990ae9e8093f5c358a615b82f8a71042be94cb |
| B0_VALIDATE.json | 4403 | 0e916f41e66bb4f06446d1944bfafabf48fec11dc54a3ac8b1932d8795c0d837 |
