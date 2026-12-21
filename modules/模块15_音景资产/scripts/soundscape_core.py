# -*- coding: utf-8 -*-
"""Shared synthesis primitives + class-level targets for the f35 soundscape.

Every WAV in ``assets/audio`` is produced by the same deterministic pipeline:

  1) render each note with pytheory (raw waveform, ``Envelope.NONE``)
  2) apply the project-owned ADSR / exponential decay (``ENV_SHAPE``)
  3) crossfade-concatenate the notes (``OVERLAP_MS``)
  4) post-process: trim silence, 80Hz highpass, class RMS/peak target, fades
  5) pad with silence to the per-sound ``TARGET_MS``
  6) write 16-bit PCM mono 44.1kHz and hash it

The 20 per-sound parameter sets live in ``scripts/sounds/gen_<sound_id>.py``;
this module only carries the audio primitives and the class-level targets so the
assets stay byte-for-byte reproducible without duplicating logic.

Build-time only: pytheory 0.57.13 (MIT) + numpy/scipy. No runtime dependency.
"""

from __future__ import annotations

import hashlib
import os
import tempfile
import wave

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter

try:
    from pytheory import Tone
    from pytheory.play import Envelope, Synth, save
except Exception as exc:  # pragma: no cover - build env guard
    raise SystemExit(
        "pytheory 0.57.13 is required at build time (PYTHONPATH -> --no-deps site). "
        "See requirements.txt. Import error: %r" % (exc,)
    )

SR = 44_100
OVERLAP_MS = 3.0
GENERATOR_VERSION = "f35-assets/1.0.0"
PYTHEORY_VERSION = "0.57.13"

SYNTH = {
    "SINE": Synth.SINE,
    "TRIANGLE": Synth.TRIANGLE,
    "MARIMBA": Synth.MARIMBA,
    "FM": Synth.FM,
}

# pytheory's BELL/PLUCK presets collapse to silence for short notes because
# their release time exceeds the note length (release is applied before
# decay). The project therefore renders raw waves (Envelope.NONE) and applies
# a project-owned ADSR/decay shape, keeping pytheory as the timbre source.
ENV_SHAPE = {
    "PLUCK": {"attack": 0.002, "tau": 0.100, "kind": "exp"},
    "STACCATO": {"attack": 0.002, "tau": 0.035, "kind": "exp"},
    "MALLET": {"attack": 0.002, "tau": 0.160, "kind": "exp"},
    "BELL": {"attack": 0.001, "tau": 0.220, "kind": "exp"},
    "PAD": {"attack": 0.050, "sustain": 0.75, "release": 0.080, "kind": "asr"},
}

# Peak / RMS targets from W3-F brief 5.2 (dBFS).
CLASS_TARGET = {
    "operation": {"peak": -7.0, "rms": -24.0},
    "notification": {"peak": -4.0, "rms": -20.0},
    "error": {"peak": -3.0, "rms": -18.0},
}


def _apply_project_envelope(x: np.ndarray, env: str) -> np.ndarray:
    shape = ENV_SHAPE[env]
    n = len(x)
    if n == 0:
        return x
    t = np.arange(n, dtype=np.float64) / SR
    a = min(n, max(1, int(shape["attack"] * SR)))
    env_curve = np.ones(n, dtype=np.float64)
    env_curve[:a] = np.linspace(0.0, 1.0, a, dtype=np.float64)
    if shape["kind"] == "exp":
        env_curve *= np.exp(-t / float(shape["tau"]))
    else:
        sustain = float(shape["sustain"])
        r = min(n - a, max(1, int(shape["release"] * SR)))
        env_curve[a:] = sustain
        if r > 0:
            env_curve[n - r:] = np.linspace(sustain, 0.0, r, dtype=np.float64)
    return x * env_curve


def render_note(pitch: str, ms: int, gain: float, synth: str, env: str) -> np.ndarray:
    fd, path = tempfile.mkstemp(prefix="f35_note_", suffix=".wav")
    os.close(fd)
    try:
        # Raw waveform only; project-owned envelope is applied below.
        save(Tone.from_string(pitch), path, synth=SYNTH[synth], t=ms, envelope=Envelope.NONE)
        _rate, data = wavfile.read(path)
        if data.ndim > 1:
            data = data.mean(axis=1)
        return _apply_project_envelope(data.astype(np.float64) / 32768.0, env) * float(gain)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def crossfade_concat(notes: list[np.ndarray]) -> np.ndarray:
    if not notes:
        return np.zeros(0, dtype=np.float64)
    overlap = max(1, int(SR * OVERLAP_MS / 1000.0))
    out = notes[0].copy()
    for nxt in notes[1:]:
        k = min(overlap, len(out), len(nxt))
        if k <= 0:
            out = np.concatenate([out, nxt])
            continue
        fade_out = np.linspace(1.0, 0.0, k, dtype=np.float64)
        fade_in = np.linspace(0.0, 1.0, k, dtype=np.float64)
        head = out[:-k]
        mixed = out[-k:] * fade_out + nxt[:k] * fade_in
        out = np.concatenate([head, mixed, nxt[k:]])
    return out


def trim_leading(x: np.ndarray) -> np.ndarray:
    if x.size == 0:
        return x
    eps = 10 ** (-60.0 / 20.0)
    idx = np.flatnonzero(np.abs(x) > eps)
    if idx.size == 0:
        return x
    pre = int(SR * 0.002)
    start = max(0, int(idx[0]) - pre)
    return x[start:]


def pad_to(x: np.ndarray, target_ms: int) -> np.ndarray:
    target = int(round(SR * target_ms / 1000.0))
    if len(x) >= target:
        return x
    return np.concatenate([x, np.zeros(target - len(x), dtype=np.float64)])


def highpass(x: np.ndarray, hz: float = 80.0) -> np.ndarray:
    b, a = butter(2, hz / (SR / 2.0), btype="highpass")
    return lfilter(b, a, x)


def fade(x: np.ndarray, fade_in_ms: float = 2.0, fade_out_ms: float = 20.0) -> np.ndarray:
    y = x.copy()
    if len(y) == 0:
        return y
    fi = min(len(y), max(1, int(SR * fade_in_ms / 1000.0)))
    fo = min(max(1, int(SR * fade_out_ms / 1000.0)), max(1, int(len(y) * 0.3)))
    y[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float64)
    y[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float64)
    return y


def rms_dbfs(x: np.ndarray) -> float:
    if x.size == 0:
        return -120.0
    rms = float(np.sqrt(np.mean(np.square(x))))
    return 20.0 * np.log10(max(rms, 1e-12))


def peak_dbfs(x: np.ndarray) -> float:
    if x.size == 0:
        return -120.0
    return 20.0 * np.log10(max(float(np.max(np.abs(x))), 1e-12))


def post_process(x: np.ndarray, cls: str) -> np.ndarray:
    y = trim_leading(x)
    if y.size == 0:
        raise ValueError("post-process: empty asset after trim")
    y = highpass(y)
    target = CLASS_TARGET[cls]
    rms_now = rms_dbfs(y)
    gain_db = target["rms"] - rms_now
    y = y * (10 ** (gain_db / 20.0))
    peak_now = peak_dbfs(y)
    if peak_now > target["peak"]:
        y = y * (10 ** ((target["peak"] - peak_now) / 20.0))
    y = fade(y)
    return y


def write_pcm16(path: str, x: np.ndarray) -> None:
    clipped = np.clip(x, -1.0, 1.0)
    pcm = np.round(clipped * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def build_row(
    sound_id: str,
    inventory_id: str,
    cls: str,
    target_ms: int,
    notes: list[tuple],
    out_dir: str,
) -> dict:
    """Render one sound into ``out_dir`` and return its manifest row."""
    os.makedirs(out_dir, exist_ok=True)
    rendered = [
        render_note(pitch, ms, gain, synth, env)
        for (pitch, ms, gain, synth, env) in notes
    ]
    y = post_process(crossfade_concat(rendered), cls)
    y = pad_to(y, target_ms)
    filename = "f35_%s.wav" % sound_id
    path = os.path.join(out_dir, filename)
    write_pcm16(path, y)
    return {
        "id": sound_id,
        "inventoryId": inventory_id,
        "class": cls,
        "asset": filename,
        "durationMs": round(len(y) * 1000.0 / SR, 2),
        "peakDbfs": round(peak_dbfs(y), 2),
        "rmsDbfs": round(rms_dbfs(y), 2),
        "sha256": sha256(path),
        "notes": [
            {"pitch": p, "ms": ms, "gain": g, "synth": s, "envelope": e}
            for (p, ms, g, s, e) in notes
        ],
    }
