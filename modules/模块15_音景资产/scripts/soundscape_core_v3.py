# -*- coding: utf-8 -*-
"""Shared synthesis primitives for the f35 **V3 candidate** soundscape.

V3 is a *candidate* refinement built on top of V2. It does **not** replace V1 or
V2: their WAVs, manifests and scripts stay byte-for-byte untouched, and the
runtime catalog still points at V1. Nothing in the product is wired to V3.

Human feedback (2026-11-09) drives every stage:

  * message_send / question_asked / awaiting_elsewhere: rounder, fuller;
  * tool errors / connection_lost: no "blocked-nose" nasal tone, no FM edge;
  * turn_complete / subagent_terminal: consonant tail only (no beating);
  * decision_required: no short clipped ending;
  * bringup_done: stable "ready" terminal cadence;
  * ide_panel_toggle / connection_restored / root_pacing: tighter, cleaner.

Design levers (all deterministic, build-time only):

  1) timbres: **SINE / TRIANGLE / MARIMBA only** — FM is deliberately excluded
     from ``SYNTH_V3`` (an FM-free timbre set is the single biggest de-electric
     lever).  pytheory renders the raw waveform (``Envelope.NONE``).
  2) envelope: slow attack (8-12ms) with a raised-cosine rise, exponential
     decay, and a smooth raised-cosine **release** so notes never end on a
     discontinuity.  Release length is per-envelope (25-60ms).
  3) colouring: trim -> highpass -> optional RBJ **peaking cut** (700-1300Hz,
     -2.5..-4dB, Q~1) to remove nasal tone -> tanh soft saturation -> gentle
     lowpass -> short deterministic synthetic-IR reverb (drier than V2).
  4) length fit / class RMS+peak calibration / cosine fades -> PCM16 mono 44.1k.

Pure helpers (SR, SYNTH, trim, highpass, dBFS helpers, PCM writer, sha256) are
reused from ``soundscape_core``; the objective metric functions are reused from
``soundscape_core_v2`` so the V1/V2/V3 numbers stay directly comparable.  Two
new band-energy metrics (700-1300Hz mid, >4kHz high) make the "nasal" and
"electric" complaints measurable.

Build-time only: pytheory 0.57.13 (MIT) + numpy/scipy. No runtime dependency.
"""

from __future__ import annotations

import argparse
import json
import os
import tempfile

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, lfilter

from soundscape_core import (  # V1 pure primitives, reused on purpose
    SR,
    SYNTH,
    peak_dbfs,
    rms_dbfs,
    sha256,
    trim_leading,
    write_pcm16,
)
from soundscape_core_v2 import (  # identical metric methodology as V2
    attack_ms,
    decay_ms,
    spectral_centroid_hz,
)

try:
    from pytheory import Tone
    from pytheory.play import Envelope, save
except Exception as exc:  # pragma: no cover - build env guard
    raise SystemExit(
        "pytheory 0.57.13 is required at build time (PYTHONPATH -> --no-deps site). "
        "See requirements.txt. Import error: %r" % (exc,)
    )

GENERATOR_VERSION = "f35-assets-v3/3.0.0-candidate"
PYTHEORY_VERSION = "0.57.13"

# FM-free timbre set: V3 never uses FM / reed-like timbres.  ``SYNTH`` is the
# V1 name->pytheory-enum dict; we intentionally pick only these three keys.
SYNTH_V3 = {
    "SINE": SYNTH["SINE"],
    "TRIANGLE": SYNTH["TRIANGLE"],
    "MARIMBA": SYNTH["MARIMBA"],
}

# V3 per-note envelopes.  ``attack`` 8-12ms removes the click; ``tau`` is the
# exponential decay constant; ``release_ms`` is a smooth raised-cosine taper so
# a note never ends on a hard edge (and never on a non-zero sample).
ENV_V3 = {
    "OP": {"attack": 0.010, "tau": 0.150, "release_ms": 35.0},
    "OP_SHORT": {"attack": 0.010, "tau": 0.080, "release_ms": 25.0},
    "OP_BODY": {"attack": 0.008, "tau": 0.055, "release_ms": 20.0},
    "NOTIF": {"attack": 0.011, "tau": 0.220, "release_ms": 45.0},
    "NOTIF_SOFT": {"attack": 0.012, "tau": 0.300, "release_ms": 60.0},
    "ERROR": {"attack": 0.010, "tau": 0.240, "release_ms": 50.0},
    "ERROR_LOW": {"attack": 0.011, "tau": 0.300, "release_ms": 60.0},
}

# Class targets (dBFS) — same loudness ladder as V2 (error > notif > operation).
CLASS_TARGET_V3 = {
    "operation": {"peak": -7.0, "rms": -24.0},
    "notification": {"peak": -5.0, "rms": -22.0},
    "error": {"peak": -4.0, "rms": -20.7},
}

# Per-class default colouring.  ``peaking`` is a list of [f0_hz, gain_db, q].
# The 700-1300Hz peaking cut is applied per-sound where the human reported a
# "nasal" tone; the error class carries a mild default because all three error
# cues shared the complaint.
CLASS_DEFAULT_FX_V3 = {
    "operation": {
        "highpass_hz": 70.0,
        "lowpass_hz": 6000.0,
        "peaking": [],
        "reverb_ms": 55.0,
        "reverb_wet": 0.07,
        "sat_drive": 1.08,
        "fade_in_ms": 2.0,
        "fade_out_ms": 24.0,
    },
    "notification": {
        "highpass_hz": 60.0,
        "lowpass_hz": 5200.0,
        "peaking": [],
        "reverb_ms": 170.0,
        "reverb_wet": 0.16,
        "sat_drive": 1.12,
        "fade_in_ms": 2.5,
        "fade_out_ms": 40.0,
    },
    "error": {
        "highpass_hz": 45.0,
        "lowpass_hz": 4000.0,
        "peaking": [[950.0, -4.0, 1.0]],
        "reverb_ms": 140.0,
        "reverb_wet": 0.13,
        "sat_drive": 1.45,
        "fade_in_ms": 2.0,
        "fade_out_ms": 44.0,
    },
}


class SoundSpec(object):
    """One V3 sound: id + class + target length + layered events + FX."""

    def __init__(self, sound_id, inventory_id, cls, target_ms, events, fx=None):
        self.sound_id = sound_id
        self.inventory_id = inventory_id
        self.cls = cls
        self.target_ms = int(target_ms)
        # events: (pitch, at_ms, ms, gain, synth, env)
        self.events = [tuple(e) for e in events]
        merged = dict(CLASS_DEFAULT_FX_V3[cls])
        if fx:
            merged.update(fx)
        self.fx = merged


def _raised_cosine_rise(n: int) -> np.ndarray:
    if n <= 0:
        return np.zeros(0, dtype=np.float64)
    i = np.arange(n, dtype=np.float64)
    return 0.5 - 0.5 * np.cos(np.pi * i / float(max(1, n - 1)))


def _raised_cosine_fall(n: int) -> np.ndarray:
    if n <= 0:
        return np.zeros(0, dtype=np.float64)
    i = np.arange(n, dtype=np.float64)
    return 0.5 + 0.5 * np.cos(np.pi * i / float(max(1, n - 1)))


def _apply_envelope_v3(x: np.ndarray, env: str) -> np.ndarray:
    shape = ENV_V3[env]
    n = len(x)
    if n == 0:
        return x
    t = np.arange(n, dtype=np.float64) / SR
    a = min(max(1, int(round(shape["attack"] * SR))), max(1, n // 4))
    curve = np.ones(n, dtype=np.float64)
    curve[:a] = _raised_cosine_rise(a)
    curve *= np.exp(-t / float(shape["tau"]))
    # Smooth release taper: never end a note on a hard edge / non-zero sample.
    r = min(max(1, int(round(shape["release_ms"] / 1000.0 * SR))), max(1, n // 2))
    curve[n - r:] *= _raised_cosine_fall(r)
    return x * curve


def render_note_v3(pitch: str, ms: int, gain: float, synth: str, env: str) -> np.ndarray:
    """Render a single note with the V3 envelope (FM-free timbre)."""
    if synth not in SYNTH_V3:
        raise ValueError("V3 forbids synth %r (FM-free timbre set only)" % (synth,))
    fd, path = tempfile.mkstemp(prefix="f35_v3_note_", suffix=".wav")
    os.close(fd)
    try:
        save(Tone.from_string(pitch), path, synth=SYNTH_V3[synth], t=ms, envelope=Envelope.NONE)
        _rate, data = wavfile.read(path)
        if data.ndim > 1:
            data = data.mean(axis=1)
        return _apply_envelope_v3(data.astype(np.float64) / 32768.0, env) * float(gain)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def render_mix(events) -> np.ndarray:
    """Sum all events at their absolute offsets (supports chords/body layers)."""
    if not events:
        return np.zeros(0, dtype=np.float64)
    total = 0
    for (_p, at_ms, ms, _g, _s, _e) in events:
        end = int(round(SR * (at_ms + ms) / 1000.0))
        total = max(total, end)
    mix = np.zeros(total, dtype=np.float64)
    for (pitch, at_ms, ms, gain, synth, env) in events:
        note = render_note_v3(pitch, ms, gain, synth, env)
        start = int(round(SR * at_ms / 1000.0))
        end = start + len(note)
        if end > len(mix):
            mix = np.pad(mix, (0, end - len(mix)))
        mix[start:end] += note
    return mix


def lowpass(x: np.ndarray, hz: float, order: int = 2) -> np.ndarray:
    if hz <= 0 or x.size == 0:
        return x
    b, a = butter(order, hz / (SR / 2.0), btype="lowpass")
    return lfilter(b, a, x)


def peaking_eq(x: np.ndarray, f0: float, gain_db: float, q: float) -> np.ndarray:
    """RBJ audio-EQ-cookbook peaking filter (negative gain = a smooth cut).

    Used to tame the 700-1300Hz "blocked-nose" band without touching the rest
    of the spectrum.  Deterministic, zero phase-independent state (IIR).
    """
    if x.size == 0 or abs(gain_db) < 1e-9 or f0 <= 0 or q <= 0:
        return x
    a_amp = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * np.pi * float(f0) / SR
    alpha = np.sin(w0) / (2.0 * float(q))
    cos_w0 = np.cos(w0)
    b0 = 1.0 + alpha * a_amp
    b1 = -2.0 * cos_w0
    b2 = 1.0 - alpha * a_amp
    a0 = 1.0 + alpha / a_amp
    a1 = -2.0 * cos_w0
    a2 = 1.0 - alpha / a_amp
    b = np.array([b0 / a0, b1 / a0, b2 / a0], dtype=np.float64)
    a = np.array([1.0, a1 / a0, a2 / a0], dtype=np.float64)
    return lfilter(b, a, x)


def soft_saturate(x: np.ndarray, drive: float) -> np.ndarray:
    """tanh soft saturation: adds low-mid thickness, not high-frequency edge."""
    if drive <= 0:
        return x
    return np.tanh(x * float(drive))


def _make_ir(reverb_ms: float, seed: int) -> np.ndarray:
    """Deterministic synthetic impulse response (dark, exponentially decaying)."""
    n = max(2, int(round(SR * reverb_ms / 1000.0)))
    rng = np.random.default_rng(int(seed))
    t = np.arange(n, dtype=np.float64) / SR
    env = np.exp(-t / max(1e-4, (reverb_ms / 1000.0) * 0.30))
    ir = rng.standard_normal(n) * env
    ir = lowpass(ir, 3600.0)
    b, a = butter(2, 120.0 / (SR / 2.0), btype="highpass")
    ir = lfilter(b, a, ir)
    energy = float(np.sqrt(np.sum(ir * ir)))
    if energy > 1e-12:
        ir = ir / energy
    return ir


def apply_reverb(x: np.ndarray, reverb_ms: float, wet: float, seed=None) -> np.ndarray:
    if wet <= 0 or reverb_ms <= 0 or x.size == 0:
        return x
    ir_seed = int(seed) if seed is not None else (3000 + int(round(reverb_ms)))
    ir = _make_ir(reverb_ms, ir_seed)
    wet_sig = fftconvolve(x, ir, mode="full")
    dry_rms = float(np.sqrt(np.mean(np.square(x))))
    wet_rms = float(np.sqrt(np.mean(np.square(wet_sig[: len(x)])))) if len(x) else 0.0
    if wet_rms > 1e-9:
        wet_sig = wet_sig * (dry_rms / wet_rms)
    n = max(len(x), len(wet_sig))
    dry = np.zeros(n, dtype=np.float64)
    dry[: len(x)] = x
    wetp = np.zeros(n, dtype=np.float64)
    wetp[: len(wet_sig)] = wet_sig
    return (1.0 - float(wet)) * dry + float(wet) * wetp


def fade_v3(x: np.ndarray, fade_in_ms: float, fade_out_ms: float) -> np.ndarray:
    """Smooth raised-cosine fades (softer than a linear ramp)."""
    y = x.copy()
    if len(y) == 0:
        return y
    fi = min(len(y), max(1, int(round(SR * fade_in_ms / 1000.0))))
    fo = min(max(1, int(round(SR * fade_out_ms / 1000.0))), max(1, int(len(y) * 0.5)))
    y[:fi] *= _raised_cosine_rise(fi)
    y[-fo:] *= _raised_cosine_fall(fo)
    return y


def post_process_v3(x: np.ndarray, fx: dict) -> np.ndarray:
    """Colouring stages only (no level calibration, no length fitting)."""
    y = trim_leading(x)
    if y.size == 0:
        raise ValueError("post-process v3: empty asset after trim")
    highpass_hz = float(fx.get("highpass_hz", 70.0))
    b, a = butter(2, highpass_hz / (SR / 2.0), btype="highpass")
    y = lfilter(b, a, y)
    for (f0, gain_db, q) in fx.get("peaking", []) or []:
        y = peaking_eq(y, float(f0), float(gain_db), float(q))
    drive = float(fx.get("sat_drive", 0.0))
    if drive > 0:
        y = soft_saturate(y, drive)
    lp = float(fx.get("lowpass_hz", 0.0))
    if lp > 0:
        y = lowpass(y, lp)
    rv = float(fx.get("reverb_ms", 0.0))
    rw = float(fx.get("reverb_wet", 0.0))
    if rv > 0 and rw > 0:
        y = apply_reverb(y, rv, rw, fx.get("ir_seed"))
    return y


def calibrate_v3(y: np.ndarray, cls: str, fx: dict) -> np.ndarray:
    """Class RMS target (with optional per-sound offset) then peak ceiling."""
    target = CLASS_TARGET_V3[cls]
    gain_db = (target["rms"] + float(fx.get("rms_offset_db", 0.0))) - rms_dbfs(y)
    y = y * (10.0 ** (gain_db / 20.0))
    peak_now = peak_dbfs(y)
    if peak_now > target["peak"]:
        y = y * (10.0 ** ((target["peak"] - peak_now) / 20.0))
    return y


def fit_length(x: np.ndarray, target_ms: int) -> np.ndarray:
    target = max(1, int(round(SR * target_ms / 1000.0)))
    if len(x) >= target:
        return x[:target].copy()
    return np.concatenate([x, np.zeros(target - len(x), dtype=np.float64)])


def _band_energy(x: np.ndarray, lo_hz: float, hi_hz: float) -> dict:
    """Fraction of total spectral energy inside [lo_hz, hi_hz] (Hann window)."""
    if x.size == 0:
        return {"pct": 0.0, "db": -120.0}
    win = np.hanning(len(x))
    spec = np.abs(np.fft.rfft(x * win))
    power = spec * spec
    freqs = np.fft.rfftfreq(len(x), 1.0 / SR)
    total = float(power.sum())
    if total <= 1e-12:
        return {"pct": 0.0, "db": -120.0}
    mask = (freqs >= lo_hz) & (freqs <= hi_hz)
    band = float(power[mask].sum())
    pct = 100.0 * band / total
    db = 10.0 * np.log10(max(band / total, 1e-12))
    return {"pct": round(pct, 3), "db": round(db, 2)}


def objective_metrics(x: np.ndarray) -> dict:
    mid = _band_energy(x, 700.0, 1300.0)
    high = _band_energy(x, 4000.0, SR / 2.0)
    low = _band_energy(x, 0.0, 250.0)
    return {
        "spectralCentroidHz": round(spectral_centroid_hz(x), 1),
        "attackMs": round(attack_ms(x), 2),
        "decayMs": round(decay_ms(x), 2),
        "midBandPct": mid["pct"],
        "midBandDb": mid["db"],
        "highBandPct": high["pct"],
        "highBandDb": high["db"],
        "lowBandPct": low["pct"],
    }


def build_row_v3(spec: SoundSpec, out_dir: str) -> dict:
    """Render one V3 sound into ``out_dir`` and return its manifest row."""
    os.makedirs(out_dir, exist_ok=True)
    mix = render_mix(spec.events)
    y = post_process_v3(mix, spec.fx)
    y = fit_length(y, spec.target_ms)
    y = calibrate_v3(y, spec.cls, spec.fx)
    y = fade_v3(
        y,
        float(spec.fx.get("fade_in_ms", 2.0)),
        float(spec.fx.get("fade_out_ms", 30.0)),
    )
    filename = "f35_%s.wav" % spec.sound_id
    path = os.path.join(out_dir, filename)
    write_pcm16(path, y)
    # Quantise exactly as write_pcm16 does, so the manifest metrics describe the
    # actual PCM16 asset (and match the independent evidence collector).
    quant = np.round(np.clip(y, -1.0, 1.0) * 32767.0) / 32768.0
    note_params = [
        {"pitch": p, "atMs": at_ms, "ms": ms, "gain": g, "synth": s, "envelope": e}
        for (p, at_ms, ms, g, s, e) in spec.events
    ]
    row = {
        "id": spec.sound_id,
        "inventoryId": spec.inventory_id,
        "class": spec.cls,
        "asset": filename,
        "durationMs": round(len(y) * 1000.0 / SR, 2),
        "peakDbfs": round(peak_dbfs(quant), 2),
        "rmsDbfs": round(rms_dbfs(quant), 2),
        "sha256": sha256(path),
        "metrics": objective_metrics(quant),
        "notes": note_params,
        "events": note_params,
        "fx": {
            "highpassHz": spec.fx.get("highpass_hz"),
            "lowpassHz": spec.fx.get("lowpass_hz"),
            "peaking": [
                {"f0Hz": f0, "gainDb": gain_db, "q": q}
                for (f0, gain_db, q) in (spec.fx.get("peaking") or [])
            ],
            "reverbMs": spec.fx.get("reverb_ms"),
            "reverbWet": spec.fx.get("reverb_wet"),
            "satDrive": spec.fx.get("sat_drive"),
            "rmsOffsetDb": spec.fx.get("rms_offset_db", 0.0),
            "fadeInMs": spec.fx.get("fade_in_ms"),
            "fadeOutMs": spec.fx.get("fade_out_ms"),
        },
    }
    return row


def run_cli(spec: SoundSpec) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    row = build_row_v3(spec, args.out)
    print(
        json.dumps(
            {"out": args.out, "id": row["id"], "asset": row["asset"], "sha256": row["sha256"]},
            ensure_ascii=False,
        )
    )
    return 0
