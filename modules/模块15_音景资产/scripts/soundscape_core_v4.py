# -*- coding: utf-8 -*-
"""Shared synthesis primitives for the f35 **V4 candidate** soundscape.

V4 is a *polish* candidate built on top of V3. It does **not** replace V1, V2 or
V3: their WAVs, manifests and scripts stay byte-for-byte untouched, and the
runtime catalog still points at V1. Nothing in the product is wired to V4.

Human feedback (2026-11-09) drives the change: V3 already removed the gross
"electric" edge, but several cues still carry a residual **electric / buzzy
grain (电音毛刺)** in a specific region (head / middle / tail / whole file).
V4 is a de-buzz / rounding pass that keeps every V3 pitch, interval, semantic
and total duration, and only changes **timbre / harmonics / envelope / reverb /
lowpass / saturation**.

Root-cause levers V4 removes or tames (all deterministic, build-time only):

  1) **tanh soft saturation is gone** — ``sat_drive`` is always 0.  tanh adds
     odd-order harmonics ("buzz"). Warmth now comes from a **low-level 2nd
     harmonic** in the additive timbre, which is even-order and reads as body,
     not as fizz.
  2) **sine-dominant additive timbre** — the old TRIANGLE / MARIMBA waves are
     replaced by a sine fundamental plus very small 2nd/3rd harmonics with a
     steep rolloff (no upper partials to fizz).
  3) **steeper lowpass** — a 4th-order Butterworth (sosfilt) at a lower cutoff
     (operation ~6 kHz, notification ~4.5-4.8 kHz, error ~3.5-3.8 kHz).
  4) **smoothstep envelope** — attack >=12 ms and release 24-64 ms, every
     segment a smoothstep / exponential curve (no linear kinks, no clicks).
  5) **smoother, drier, shorter reverb** — the synthetic IR is a lowpassed
     exponential decay with a short smoothstep onset (few early reflections),
     at a lower wet level than V3.
  6) **explicit tail fade** — every tuned file ends on a >=30-50 ms smoothstep
     fade-out; never a hard cut.  DC is removed and no stage can clip.

The 8 frozen cues do **not** use this module's renderer: their ``sounds_v4``
generator reuses the V3 core + V3 parameters so the WAV is byte-identical to
V3 (see ``enrich_frozen_row`` only for manifest bookkeeping).

Build-time only: pytheory 0.57.13 (MIT, frozen cues only) + numpy/scipy. No
runtime dependency.
"""

from __future__ import annotations

import argparse
import json
import os

import numpy as np
from scipy.signal import butter, fftconvolve, lfilter, sosfilt

from soundscape_core import (  # V1 pure primitives, reused on purpose
    SR,
    peak_dbfs,
    rms_dbfs,
    sha256,
    trim_leading,
    write_pcm16,
)
from soundscape_core_v2 import (  # identical metric methodology as V2/V3
    attack_ms,
    decay_ms,
    spectral_centroid_hz,
)

GENERATOR_VERSION = "f35-assets-v4/4.0.0-candidate"
PYTHEORY_VERSION = "0.57.13"

# V4 timbre model: sine fundamental + a small, steeply-rolling-off harmonic set.
#   SINE      -> pure fundamental (body / pad layers)
#   TRIANGLE  -> fundamental + 2nd (warm) + tiny 3rd
#   MARIMBA   -> fundamental + slightly stronger 2nd (wooden body) + tiny 3rd
# No 4th+ partials: nothing above ~3f to fizz.  Per-sound overrides can lower
# these further for the cues that complained about "whole-file" buzz.
HARM_V4 = {
    "SINE": (0.0, 0.0),
    "TRIANGLE": (0.10, 0.035),
    "MARIMBA": (0.13, 0.05),
}

# V4 per-note envelopes.  Attack is >=12 ms and the release is a smoothstep so a
# note never starts or ends on a discontinuity.  Extra per-sound attack/release
# scales (``attack_scale`` / ``release_scale``) let head- and tail-problem cues
# round the onset or the ending without touching pitch / timing.
ENV_V4 = {
    "OP": {"attack": 0.012, "tau": 0.150, "release_ms": 40.0},
    "OP_SHORT": {"attack": 0.012, "tau": 0.080, "release_ms": 30.0},
    "OP_BODY": {"attack": 0.010, "tau": 0.055, "release_ms": 24.0},
    "NOTIF": {"attack": 0.013, "tau": 0.220, "release_ms": 48.0},
    "NOTIF_SOFT": {"attack": 0.014, "tau": 0.300, "release_ms": 64.0},
    "ERROR": {"attack": 0.013, "tau": 0.240, "release_ms": 54.0},
    "ERROR_LOW": {"attack": 0.013, "tau": 0.300, "release_ms": 64.0},
}

# Class targets (dBFS) — identical loudness ladder to V2/V3:
# operation -24.0 / notification -22.0 / error -20.7.
CLASS_TARGET_V4 = {
    "operation": {"peak": -7.0, "rms": -24.0},
    "notification": {"peak": -5.0, "rms": -22.0},
    "error": {"peak": -4.0, "rms": -20.7},
}

# Per-class default colouring.  ``lowpass_order`` is 4 (steep) and saturation is
# always off.  ``fade_out_ms`` is deliberately generous so the tail can never be
# cut on a hard edge.
CLASS_DEFAULT_FX_V4 = {
    "operation": {
        "highpass_hz": 70.0,
        "lowpass_hz": 6000.0,
        "lowpass_order": 4,
        "peaking": [],
        "reverb_ms": 40.0,
        "reverb_wet": 0.045,
        "attack_scale": 1.0,
        "release_scale": 1.0,
        "fade_in_ms": 3.0,
        "fade_out_ms": 30.0,
    },
    "notification": {
        "highpass_hz": 60.0,
        "lowpass_hz": 4800.0,
        "lowpass_order": 4,
        "peaking": [],
        "reverb_ms": 110.0,
        "reverb_wet": 0.09,
        "attack_scale": 1.0,
        "release_scale": 1.0,
        "fade_in_ms": 3.5,
        "fade_out_ms": 40.0,
    },
    "error": {
        "highpass_hz": 45.0,
        "lowpass_hz": 3800.0,
        "lowpass_order": 4,
        "peaking": [[950.0, -3.5, 1.0]],
        "reverb_ms": 90.0,
        "reverb_wet": 0.07,
        "attack_scale": 1.0,
        "release_scale": 1.0,
        "fade_in_ms": 3.0,
        "fade_out_ms": 46.0,
    },
}

# Natural-note parsing (all V4 pitches are naturals; sharps/flats supported too).
_NOTE_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def note_to_freq(pitch: str) -> float:
    """Equal-temperament frequency (A4 = 440 Hz) for a note name like ``E3``."""
    s = pitch.strip()
    pc = _NOTE_PC[s[0].upper()]
    i = 1
    if i < len(s) and s[i] in "#b":
        pc += 1 if s[i] == "#" else -1
        i += 1
    octave = int(s[i:])
    midi = (octave + 1) * 12 + pc
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


class SoundSpec(object):
    """One V4 sound: id + class + target length + layered events + FX."""

    def __init__(self, sound_id, inventory_id, cls, target_ms, events, fx=None):
        self.sound_id = sound_id
        self.inventory_id = inventory_id
        self.cls = cls
        self.target_ms = int(target_ms)
        # events: (pitch, at_ms, ms, gain, synth, env)
        self.events = [tuple(e) for e in events]
        merged = dict(CLASS_DEFAULT_FX_V4[cls])
        if fx:
            merged.update(fx)
        self.fx = merged


def _smoothstep_rise(n: int) -> np.ndarray:
    if n <= 0:
        return np.zeros(0, dtype=np.float64)
    if n == 1:
        return np.ones(1, dtype=np.float64)
    u = np.arange(n, dtype=np.float64) / float(n - 1)
    return u * u * (3.0 - 2.0 * u)


def _smoothstep_fall(n: int) -> np.ndarray:
    if n <= 0:
        return np.zeros(0, dtype=np.float64)
    return 1.0 - _smoothstep_rise(n)


def _apply_envelope_v4(
    x: np.ndarray, env: str, attack_scale: float = 1.0, release_scale: float = 1.0
) -> np.ndarray:
    shape = ENV_V4[env]
    n = len(x)
    if n == 0:
        return x
    t = np.arange(n, dtype=np.float64) / SR
    a = int(round(shape["attack"] * float(attack_scale) * SR))
    a = min(max(2, a), max(2, n // 3))
    curve = np.exp(-t / float(shape["tau"]))
    curve[:a] *= _smoothstep_rise(a)
    r = int(round(shape["release_ms"] * float(release_scale) / 1000.0 * SR))
    r = min(max(2, r), max(2, n // 2))
    curve[n - r:] *= _smoothstep_fall(r)
    return x * curve


def render_note_v4(
    pitch: str,
    ms: int,
    gain: float,
    synth: str,
    env: str,
    attack_scale: float = 1.0,
    release_scale: float = 1.0,
    harmonics=None,
) -> np.ndarray:
    """Render one note with the V4 additive, saturation-free timbre."""
    f = note_to_freq(pitch)
    n = max(1, int(round(SR * ms / 1000.0)))
    t = np.arange(n, dtype=np.float64) / SR
    a2, a3 = HARM_V4.get(synth, HARM_V4["SINE"])
    if harmonics is not None:
        a2, a3 = float(harmonics[0]), float(harmonics[1])
    wave = np.sin(2.0 * np.pi * f * t)
    if a2:
        wave = wave + a2 * np.sin(2.0 * np.pi * 2.0 * f * t)
    if a3:
        wave = wave + a3 * np.sin(2.0 * np.pi * 3.0 * f * t)
    peak = float(np.max(np.abs(wave))) if n else 0.0
    if peak > 1e-12:
        wave = wave / peak
    return _apply_envelope_v4(wave, env, attack_scale, release_scale) * float(gain)


def render_mix(
    events, attack_scale: float = 1.0, release_scale: float = 1.0, harmonics=None
) -> np.ndarray:
    """Sum all events at their absolute offsets (supports body/pad/chords)."""
    if not events:
        return np.zeros(0, dtype=np.float64)
    total = 0
    for (_p, at_ms, ms, _g, _s, _e) in events:
        end = int(round(SR * (at_ms + ms) / 1000.0))
        total = max(total, end)
    mix = np.zeros(total, dtype=np.float64)
    for (pitch, at_ms, ms, gain, synth, env) in events:
        note = render_note_v4(
            pitch, ms, gain, synth, env, attack_scale, release_scale, harmonics
        )
        start = int(round(SR * at_ms / 1000.0))
        end = start + len(note)
        if end > len(mix):
            mix = np.pad(mix, (0, end - len(mix)))
        mix[start:end] += note
    return mix


def lowpass_steep(x: np.ndarray, hz: float, order: int = 4) -> np.ndarray:
    """Steep lowpass (Butterworth in second-order sections for stability)."""
    if hz <= 0 or x.size == 0:
        return x
    sos = butter(int(order), hz / (SR / 2.0), btype="lowpass", output="sos")
    return sosfilt(sos, x)


def peaking_eq(x: np.ndarray, f0: float, gain_db: float, q: float) -> np.ndarray:
    """RBJ audio-EQ-cookbook peaking filter (negative gain = a smooth cut)."""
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


def _make_ir(reverb_ms: float, seed: int) -> np.ndarray:
    """Smooth, dark, deterministic IR: lowpassed exponential decay, soft onset."""
    n = max(2, int(round(SR * reverb_ms / 1000.0)))
    rng = np.random.default_rng(int(seed))
    t = np.arange(n, dtype=np.float64) / SR
    env = np.exp(-t / max(1e-4, (reverb_ms / 1000.0) * 0.34))
    onset_n = max(2, min(n, int(round(SR * 0.004))))
    onset = np.ones(n, dtype=np.float64)
    onset[:onset_n] = _smoothstep_rise(onset_n)
    ir = rng.standard_normal(n) * env * onset
    # Strong lowpass removes the metallic / comb-like highs; 2nd-order highpass
    # removes DC rumble.  This IR has no dense early-reflection cluster.
    ir = lowpass_steep(ir, 2600.0, order=4)
    b, a = butter(2, 140.0 / (SR / 2.0), btype="highpass")
    ir = lfilter(b, a, ir)
    energy = float(np.sqrt(np.sum(ir * ir)))
    if energy > 1e-12:
        ir = ir / energy
    return ir


def apply_reverb(x: np.ndarray, reverb_ms: float, wet: float, seed=None) -> np.ndarray:
    if wet <= 0 or reverb_ms <= 0 or x.size == 0:
        return x
    ir_seed = int(seed) if seed is not None else (5000 + int(round(reverb_ms)))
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


def fade_v4(x: np.ndarray, fade_in_ms: float, fade_out_ms: float) -> np.ndarray:
    """Smoothstep fades on both ends (zero slope at the file edges)."""
    y = x.copy()
    if len(y) == 0:
        return y
    fi = min(len(y), max(1, int(round(SR * fade_in_ms / 1000.0))))
    fo = min(max(1, int(round(SR * fade_out_ms / 1000.0))), max(1, int(len(y) * 0.5)))
    y[:fi] *= _smoothstep_rise(fi)
    y[-fo:] *= _smoothstep_fall(fo)
    return y


def post_process_v4(x: np.ndarray, fx: dict) -> np.ndarray:
    """Colouring stages only (no level calibration, no length fitting)."""
    y = trim_leading(x)
    if y.size == 0:
        raise ValueError("post-process v4: empty asset after trim")
    highpass_hz = float(fx.get("highpass_hz", 70.0))
    b, a = butter(2, highpass_hz / (SR / 2.0), btype="highpass")
    y = lfilter(b, a, y)
    for (f0, gain_db, q) in fx.get("peaking", []) or []:
        y = peaking_eq(y, float(f0), float(gain_db), float(q))
    lp = float(fx.get("lowpass_hz", 0.0))
    if lp > 0:
        y = lowpass_steep(y, lp, int(fx.get("lowpass_order", 4)))
    rv = float(fx.get("reverb_ms", 0.0))
    rw = float(fx.get("reverb_wet", 0.0))
    if rv > 0 and rw > 0:
        y = apply_reverb(y, rv, rw, fx.get("ir_seed"))
    # No saturation stage in V4 (de-buzz); remove any residual DC explicitly.
    y = y - float(np.mean(y))
    return y


def calibrate_v4(y: np.ndarray, cls: str, fx: dict) -> np.ndarray:
    """Class RMS target (with optional per-sound offset) then peak ceiling."""
    target = CLASS_TARGET_V4[cls]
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


def spectral_flatness(x: np.ndarray) -> float:
    """Spectral flatness (geometric/arithmetic mean of power) in [0, 1].

    A pure tone -> ~0; broadband fizz / electric grain -> higher.  Used as the
    "buzz / noise" proxy in the evidence CSV.
    """
    if x.size == 0:
        return 0.0
    win = np.hanning(len(x))
    spec = np.abs(np.fft.rfft(x * win))
    power = spec * spec
    power = power[1:] if power.size > 1 else power
    if power.size == 0:
        return 0.0
    mx = float(np.max(power))
    if mx <= 1e-20:
        return 0.0
    # Floor at -120 dB relative to the strongest bin so the geometric mean is
    # well defined; a pure tone stays tiny, broadband fizz reads much higher.
    p = np.maximum(power, mx * 1e-12)
    geo = float(np.exp(np.mean(np.log(p))))
    arith = float(np.mean(p))
    if arith <= 1e-20:
        return 0.0
    return float(geo / arith)


def spectral_flatness_db(x: np.ndarray) -> float:
    return 10.0 * np.log10(max(spectral_flatness(x), 1e-12))


def objective_metrics(x: np.ndarray) -> dict:
    mid = _band_energy(x, 700.0, 1300.0)
    high = _band_energy(x, 4000.0, SR / 2.0)
    low = _band_energy(x, 0.0, 250.0)
    flat = spectral_flatness(x)
    return {
        "spectralCentroidHz": round(spectral_centroid_hz(x), 1),
        "spectralFlatness": float("%.12g" % flat),
        "spectralFlatnessDb": round(10.0 * np.log10(max(flat, 1e-12)), 2),
        "attackMs": round(attack_ms(x), 2),
        "decayMs": round(decay_ms(x), 2),
        "midBandPct": mid["pct"],
        "midBandDb": mid["db"],
        "highBandPct": high["pct"],
        "highBandDb": high["db"],
        "lowBandPct": low["pct"],
    }


def _fx_row(fx: dict) -> dict:
    return {
        "highpassHz": fx.get("highpass_hz"),
        "lowpassHz": fx.get("lowpass_hz"),
        "lowpassOrder": fx.get("lowpass_order", 4),
        "peaking": [
            {"f0Hz": f0, "gainDb": gain_db, "q": q}
            for (f0, gain_db, q) in (fx.get("peaking") or [])
        ],
        "reverbMs": fx.get("reverb_ms"),
        "reverbWet": fx.get("reverb_wet"),
        "satDrive": 0.0,
        "attackScale": fx.get("attack_scale", 1.0),
        "releaseScale": fx.get("release_scale", 1.0),
        "harmonics": list(fx["harmonics"]) if fx.get("harmonics") else None,
        "rmsOffsetDb": fx.get("rms_offset_db", 0.0),
        "fadeInMs": fx.get("fade_in_ms"),
        "fadeOutMs": fx.get("fade_out_ms"),
    }


def build_row_v4(spec: SoundSpec, out_dir: str) -> dict:
    """Render one tuned V4 sound into ``out_dir`` and return its manifest row."""
    os.makedirs(out_dir, exist_ok=True)
    attack_scale = float(spec.fx.get("attack_scale", 1.0))
    release_scale = float(spec.fx.get("release_scale", 1.0))
    harmonics = spec.fx.get("harmonics")
    mix = render_mix(spec.events, attack_scale, release_scale, harmonics)
    y = post_process_v4(mix, spec.fx)
    y = fit_length(y, spec.target_ms)
    y = calibrate_v4(y, spec.cls, spec.fx)
    y = fade_v4(
        y,
        float(spec.fx.get("fade_in_ms", 3.0)),
        float(spec.fx.get("fade_out_ms", 30.0)),
    )
    filename = "f35_%s.wav" % spec.sound_id
    path = os.path.join(out_dir, filename)
    write_pcm16(path, y)
    quant = np.round(np.clip(y, -1.0, 1.0) * 32767.0) / 32768.0
    note_params = [
        {"pitch": p, "atMs": at_ms, "ms": ms, "gain": g, "synth": s, "envelope": e}
        for (p, at_ms, ms, g, s, e) in spec.events
    ]
    return {
        "id": spec.sound_id,
        "inventoryId": spec.inventory_id,
        "class": spec.cls,
        "frozenFromV3": False,
        "asset": filename,
        "durationMs": round(len(y) * 1000.0 / SR, 2),
        "peakDbfs": round(peak_dbfs(quant), 2),
        "rmsDbfs": round(rms_dbfs(quant), 2),
        "sha256": sha256(path),
        "metrics": objective_metrics(quant),
        "notes": note_params,
        "events": note_params,
        "fx": _fx_row(spec.fx),
    }


def enrich_frozen_row(row: dict, out_dir: str) -> dict:
    """Augment a V3-built row with V4 manifest bookkeeping (WAV untouched)."""
    from scipy.io import wavfile

    path = os.path.join(out_dir, row["asset"])
    _rate, data = wavfile.read(path)
    if data.ndim > 1:
        data = data.mean(axis=1)
    x = data.astype(np.float64) / 32768.0
    flat = spectral_flatness(x)
    enriched = dict(row)
    metrics = dict(row.get("metrics") or {})
    metrics["spectralFlatness"] = float("%.12g" % flat)
    metrics["spectralFlatnessDb"] = round(10.0 * np.log10(max(flat, 1e-12)), 2)
    enriched["metrics"] = metrics
    enriched["frozenFromV3"] = True
    fx = dict(row.get("fx") or {})
    fx["lowpassOrder"] = fx.get("lowpassOrder", 2)
    fx["satDrive"] = fx.get("satDrive")
    enriched["fx"] = fx
    return enriched


def run_cli(spec: SoundSpec) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    row = build_row_v4(spec, args.out)
    print(
        json.dumps(
            {"out": args.out, "id": row["id"], "asset": row["asset"], "sha256": row["sha256"]},
            ensure_ascii=False,
        )
    )
    return 0
