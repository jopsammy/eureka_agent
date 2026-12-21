# THIRD-PARTY NOTICES (f35 V4 candidate audio assets)

The V4 candidate WAV assets in this directory were generated at build time by
pytheory 0.57.13 (MIT License, Copyright (c) 2026 Kenneth Reitz) for the 8 frozen
cues, and by project-owned pure-sine additive synthesis (numpy/scipy) for the
14 tuned cues. No third-party audio samples are included. pytheory source code
and its runtime dependencies are NOT shipped with the product.

V4 is a design candidate: it is not wired to the runtime; the runtime catalog
still consumes the V1 assets in the parent directory. The 8 frozen cues are
byte-for-byte identical to V3; the 14 tuned cues are saturation-free,
sine-dominant additive tones with a steep lowpass and a smooth tail fade.
