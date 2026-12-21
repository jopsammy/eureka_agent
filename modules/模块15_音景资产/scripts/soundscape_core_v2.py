# -*- coding: utf-8 -*-
"""Shared synthesis primitives for the f35 **V2 candidate** soundscape.

V2 is a *candidate* redesign. It does **not** replace V1: V1 WAVs, V1
``manifest.json`` and the V1 scripts stay byte-for-byte untouched, and the
runtime catalog keeps pointing at V1. Nothing in the product is wired to V2.

Design goals (human feedback 2026-11-09):
  * natural / rounded / full / layered, no sharp or "electric" edges;
  * comfortable under long harness sessions (no fatigue);
  * three classes get *different* enhancement directions (not one preset).

Pipeline (deterministic, build-time only):

  1) render each note with pytheory (raw waveform, ``Envelope.NONE``)
  2) apply the V2 project envelope (per-note attack 4-12ms + decay + release)
  3) place every note at an absolute offset and **sum** (allows true layers:
     sub-octave body, harmony beds, chords)
  4) post-process: trim, highpass, soft saturation, lowpass, short synthetic
     reverb (scipy convolution), class RMS/peak calibration
  5) fit to the per-sound target length, final anti-click fades
  6) write 16-bit PCM mono 44.1kHz + hash + objective metrics

Only pure functions from ``soundscape_core`` are reused (SR, SYNTH, trim,
highpass, fade, dBFS helpers, PCM writer, sha256); the new colouring stages
live here so V1 stays frozen.

Build-time only: pytheory 0.57.13 (MIT) + numpy/scipy. No runtime dependency.
"""

from __future__ import annotations

import argparse
import json
import os
import tempfile

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, fftconvolve, hilbert, lfilter

from soundscape_core import (  # V1 pure primitives, reused on purpose
    SR,
    SYNTH,
    fade,
    highpass,
    peak_dbfs,
    rms_dbfs,
    sha256,
    trim_leading,
    write_pcm16,
)

try:
    from pytheory import Tone
    from pytheory.play import Envelope, save
except Exception as exc:  # pragma: no cover - build env guard
    raise SystemExit(
        "pytheory 0.57.13 is required at build time (PYTHONPATH -> --no-deps site). "
        "See requirements.txt. Import error: %r" % (exc,)
    )

GENERATOR_VERSION = "f35-assets-v2/2.0.0-candidate"
PYTHEORY_VERSION = "0.57.13"

# V2 per-note envelopes. ``attack`` is deliberately 4-12ms (V1 was ~2ms) so the
# transient loses its click without losing definition. ``tau`` is the
# exponential decay constant; a short release taper is always applied so a note
# never ends on a non-zero sample (no click when layered/sequenced).
ENV_V2 = {
    "OP": {"attack": 0.006, "tau": 0.140, "kind": "exp"},
    "OP_SHORT": {"attack": 0.005, "tau": 0.075, "kind": "exp"},
    "OP_BODY": {"attack": 0.007, "tau": 0.050, "kind": "exp"},
    "NOTIF": {"attack": 0.010, "tau": 0.200, "kind": "exp"},
    "NOTIF_SOFT": {"attack": 0.011, "tau": 0.300, "kind": "exp"},
    "ERROR": {"attack": 0.009, "tau": 0.220, "kind": "exp"},
    "ERROR_LOW": {"attack": 0.010, "tau": 0.280, "kind": "exp"},
}

# Class targets (dBFS). Loudness gradient is compressed on purpose so that
# error > notification > operation still holds, while nothing jumps out:
#   operation    -24.0 (kept, lightest)
#   notification -22.0 (was -20.0)
#   error        -20.7 (was -18.0)
# Peak ceilings are tightened to keep transients tame.
CLASS_TARGET_V2 = {
    "operation": {"peak": -7.0, "rms": -24.0},
    "notification": {"peak": -5.0, "rms": -22.0},
    "error": {"peak": -4.0, "rms": -20.7},
}

CLASS_DEFAULT_FX = {
    "operation": {
        "highpass_hz": 70.0,
        "lowpass_hz": 7800.0,
        "reverb_ms": 75.0,
        "reverb_wet": 0.09,
        "sat_drive": 1.15,
        "fade_in_ms": 1.5,
        "fade_out_ms": 20.0,
    },
    "notification": {
        "highpass_hz": 60.0,
        "lowpass_hz": 6000.0,
        "reverb_ms": 210.0,
        "reverb_wet": 0.20,
        "sat_drive": 1.25,
        "fade_in_ms": 2.0,
        "fade_out_ms": 30.0,
    },
    "error": {
        "highpass_hz": 45.0,
        "lowpass_hz": 4500.0,
        "reverb_ms": 150.0,
        "reverb_wet": 0.16,
        "sat_drive": 1.60,
        "fade_in_ms": 2.0,
        "fade_out_ms": 34.0,
    },
}


class SoundSpec(object):
    """One V2 sound: id + class + target length + layered events + FX."""

    def __init__(self, sound_id, inventory_id, cls, target_ms, events, fx=None):
        self.sound_id = sound_id
        self.inventory_id = inventory_id
        self.cls = cls
        self.target_ms = int(target_ms)
        # events: (pitch, at_ms, ms, gain, synth, env)
        self.events = [tuple(e) for e in events]
        merged = dict(CLASS_DEFAULT_FX[cls])
        if fx:
            merged.update(fx)
        self.fx = merged


def _apply_envelope_v2(x: np.ndarray, env: str) -> np.ndarray:
    shape = ENV_V2[env]
    n = len(x)
    if n == 0:
        return x
    t = np.arange(n, dtype=np.float64) / SR
    a = min(n, max(1, int(shape["attack"] * SR)))
    curve = np.ones(n, dtype=np.float64)
    curve[:a] = np.linspace(0.0, 1.0, a, dtype=np.float64)
    if shape["kind"] == "exp":
        curve *= np.exp(-t / float(shape["tau"]))
    else:  # pragma: no cover - V2 currently only uses exponential notes
        curve[a:] = float(shape.get("sustain", 0.8))
    # Release taper: never end a note on a discontinuity.
    r = min(max(1, int(0.012 * SR)), max(1, n // 3))
    curve[n - r:] *= np.linspace(1.0, 0.0, r, dtype=np.float64)
    return x * curve


def render_note_v2(pitch: str, ms: int, gain: float, synth: str, env: str) -> np.ndarray:
    """Render a single note with the V2 envelope (raw pytheory timbre)."""
    fd, path = tempfile.mkstemp(prefix="f35_v2_note_", suffix=".wav")
    os.close(fd)
    try:
        save(Tone.from_string(pitch), path, synth=SYNTH[synth], t=ms, envelope=Envelope.NONE)
        _rate, data = wavfile.read(path)
        if data.ndim > 1:
            data = data.mean(axis=1)
        return _apply_envelope_v2(data.astype(np.float64) / 32768.0, env) * float(gain)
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
        note = render_note_v2(pitch, ms, gain, synth, env)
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
    ir = lowpass(ir, 4200.0)
    ir = highpass(ir, 90.0)
    energy = float(np.sqrt(np.sum(ir * ir)))
    if energy > 1e-12:
        ir = ir / energy
    return ir


def apply_reverb(x: np.ndarray, reverb_ms: float, wet: float, seed=None) -> np.ndarray:
    if wet <= 0 or reverb_ms <= 0 or x.size == 0:
        return x
    ir_seed = int(seed) if seed is not None else (1000 + int(round(reverb_ms)))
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


def post_process_v2(x: np.ndarray, fx: dict) -> np.ndarray:
    """Colouring stages only (no level calibration, no length fitting)."""
    y = trim_leading(x)
    if y.size == 0:
        raise ValueError("post-process v2: empty asset after trim")
    y = highpass(y, float(fx.get("highpass_hz", 70.0)))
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


def calibrate_v2(y: np.ndarray, cls: str, fx: dict) -> np.ndarray:
    """Class RMS target (with optional per-sound offset) then peak ceiling.

    Calibration runs on the final-length signal so the reported RMS matches the
    class target instead of drifting when a long reverb tail is truncated.
    """
    target = CLASS_TARGET_V2[cls]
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


def spectral_centroid_hz(x: np.ndarray) -> float:
    if x.size == 0:
        return 0.0
    win = np.hanning(len(x))
    spec = np.abs(np.fft.rfft(x * win))
    freqs = np.fft.rfftfreq(len(x), 1.0 / SR)
    total = float(spec.sum())
    if total <= 1e-12:
        return 0.0
    return float((freqs * spec).sum() / total)


def _amplitude_envelope(x: np.ndarray) -> np.ndarray:
    if x.size == 0:
        return x
    env = np.abs(hilbert(x))
    # Normalized smoothing (``nearest`` edges) avoids the artificial ramp that
    # zero-padded convolution would introduce at the very start.
    return uniform_filter1d(env, size=max(1, int(SR * 0.005)), mode="nearest")


def attack_ms(x: np.ndarray) -> float:
    """Attack of the initial transient.

    Take the first envelope local maximum (within the first 120ms) that carries
    at least half the window energy, then measure the 10% -> 90% rise into that
    *first* peak. This measures the onset transient itself instead of the time
    to the loudest later note (V1's single-note cues were easier to measure;
    V2 layers body/harmony notes).
    """
    if x.size == 0:
        return 0.0
    env = _amplitude_envelope(x)
    seg = env[: min(len(env), int(SR * 0.12))]
    peak = float(seg.max())
    if peak <= 1e-12:
        return 0.0
    diff = np.diff(seg)
    peaks = np.where((diff[:-1] > 0) & (diff[1:] <= 0))[0] + 1
    first = None
    for pi in peaks:
        if seg[pi] >= 0.50 * peak:
            first = int(pi)
            break
    if first is None:
        first = int(np.argmax(seg))
    local = float(seg[first])
    i10 = int(np.argmax(seg[: first + 1] >= 0.10 * local))
    i90 = int(np.argmax(seg[: first + 1] >= 0.90 * local))
    return max(0.0, (i90 - i10) * 1000.0 / SR)


def decay_ms(x: np.ndarray) -> float:
    """Envelope peak to -20dB (10% amplitude), in ms."""
    if x.size == 0:
        return 0.0
    env = _amplitude_envelope(x)
    peak = float(env.max())
    if peak <= 1e-12:
        return 0.0
    ip = int(np.argmax(env))
    after = np.flatnonzero(env[ip:] <= 0.10 * peak)
    if after.size == 0:
        return (len(x) - ip) * 1000.0 / SR
    return float(after[0]) * 1000.0 / SR


def objective_metrics(y: np.ndarray) -> dict:
    return {
        "spectralCentroidHz": round(spectral_centroid_hz(y), 1),
        "attackMs": round(attack_ms(y), 2),
        "decayMs": round(decay_ms(y), 2),
    }


def build_row_v2(spec: SoundSpec, out_dir: str) -> dict:
    """Render one V2 sound into ``out_dir`` and return its manifest row."""
    os.makedirs(out_dir, exist_ok=True)
    mix = render_mix(spec.events)
    y = post_process_v2(mix, spec.fx)
    y = fit_length(y, spec.target_ms)
    y = calibrate_v2(y, spec.cls, spec.fx)
    y = fade(y, float(spec.fx.get("fade_in_ms", 2.0)), float(spec.fx.get("fade_out_ms", 22.0)))
    filename = "f35_%s.wav" % spec.sound_id
    path = os.path.join(out_dir, filename)
    write_pcm16(path, y)
    row = {
        "id": spec.sound_id,
        "inventoryId": spec.inventory_id,
        "class": spec.cls,
        "asset": filename,
        "durationMs": round(len(y) * 1000.0 / SR, 2),
        "peakDbfs": round(peak_dbfs(y), 2),
        "rmsDbfs": round(rms_dbfs(y), 2),
        "sha256": sha256(path),
        "metrics": objective_metrics(y),
        "events": [
            {"pitch": p, "atMs": at_ms, "ms": ms, "gain": g, "synth": s, "envelope": e}
            for (p, at_ms, ms, g, s, e) in spec.events
        ],
        "fx": {
            "highpassHz": spec.fx.get("highpass_hz"),
            "lowpassHz": spec.fx.get("lowpass_hz"),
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
    row = build_row_v2(spec, args.out)
    print(
        json.dumps(
            {"out": args.out, "id": row["id"], "asset": row["asset"], "sha256": row["sha256"]},
            ensure_ascii=False,
        )
    )
    return 0
