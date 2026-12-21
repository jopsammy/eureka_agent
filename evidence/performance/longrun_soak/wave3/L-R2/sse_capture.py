# -*- coding: utf-8 -*-
"""Lightweight SSE frame-capture client (httpx streaming) for L-R2 triangulation.

Captures what a given SSE endpoint actually emits during live turns:
  - bridge `/api/event`  (what renderer GlobalEventStream receives, post-mapping)
  - kernel `/api/event` (native durable rows, pre-mapping)
  - kernel `/event`     (compat V1 rows, pre-adapter-mapping)

Threaded daemon reader; counts frame `type` values and appends raw
`{ts, type, sid, dlen, snippet}` rows to a jsonl for inspection.
Never raises into the driver; on stop the daemon thread is simply abandoned.
"""
from __future__ import annotations

import json
import threading
import time

import httpx


def _iter_frames(text_iter, stop: threading.Event):
    buf = ""
    for chunk in text_iter:
        if stop.is_set():
            return
        buf += chunk
        while "\n\n" in buf:
            frame, buf = buf.split("\n\n", 1)
            data_lines = []
            for line in frame.splitlines():
                if line.startswith("data:"):
                    data_lines.append(line[len("data:"):].lstrip())
            if not data_lines:
                continue
            raw = "\n".join(data_lines)
            try:
                obj = json.loads(raw)
            except Exception:
                continue
            if isinstance(obj, dict):
                yield obj


def _event_type(obj):
    t = obj.get("type")
    if isinstance(t, str):
        return t
    data = obj.get("data")
    if isinstance(data, dict) and isinstance(data.get("type"), str):
        return data["type"]
    return "?"


def _session_id(obj):
    for k in ("aggregate_id", "sessionID", "sessionId"):
        v = obj.get(k)
        if isinstance(v, str) and v:
            return v
    data = obj.get("data")
    if isinstance(data, dict):
        for k in ("aggregate_id", "sessionID", "sessionId"):
            v = data.get(k)
            if isinstance(v, str) and v:
                return v
    return ""


def _dlen(obj):
    data = obj.get("data") if isinstance(obj.get("data"), dict) else {}
    for k in ("delta", "text", "content"):
        v = data.get(k)
        if isinstance(v, str):
            return len(v)
    return 0


def _snippet(obj):
    data = obj.get("data") if isinstance(obj.get("data"), dict) else {}
    for k in ("content", "text", "delta"):
        v = data.get(k)
        if isinstance(v, str):
            return v[:120]
    return ""


class SSECapture:
    def __init__(self, url: str, *, tag: str, raw_path: str | None = None,
                 max_seconds: float = 1200.0):
        self.url = url
        self.tag = tag
        self.raw_path = raw_path
        self.max_seconds = max_seconds
        self.counts: dict[str, int] = {}
        self.by_sid: dict[str, dict] = {}
        self.session_ids: set[str] = set()
        self.frames = 0
        self.started = False
        self.error = None
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = None
        self._raw_fh = None

    def start(self):
        if self.raw_path:
            self._raw_fh = open(self.raw_path, "w", encoding="utf-8")
        self._thread = threading.Thread(target=self._run, name=f"sse-{self.tag}", daemon=True)
        self._thread.start()
        self.started = True
        return self

    def _run(self):
        deadline = time.monotonic() + self.max_seconds
        try:
            timeout = httpx.Timeout(connect=5.0, read=30.0, write=5.0, pool=5.0)
            with httpx.Client(timeout=timeout) as client:
                with client.stream("GET", self.url) as resp:
                    if resp.status_code != 200:
                        self.error = f"HTTP {resp.status_code}"
                        return
                    for obj in _iter_frames(resp.iter_text(), self._stop):
                        if time.monotonic() > deadline:
                            break
                        self._record(obj)
        except Exception as exc:  # noqa: BLE001
            if not self._stop.is_set():
                self.error = repr(exc)

    def _record(self, obj):
        t = _event_type(obj)
        sid = _session_id(obj)
        with self._lock:
            self.counts[t] = self.counts.get(t, 0) + 1
            self.frames += 1
            if sid:
                self.session_ids.add(sid)
                b = self.by_sid.setdefault(sid, {})
                b[t] = b.get(t, 0) + 1
            if self._raw_fh is not None:
                rec = {"ts": time.time(), "type": t, "sid": sid, "dlen": _dlen(obj),
                       "snip": _snippet(obj)}
                try:
                    self._raw_fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    self._raw_fh.flush()
                except Exception:
                    pass

    def stop(self):
        self._stop.set()
        if self._raw_fh is not None:
            try:
                self._raw_fh.flush()
                self._raw_fh.close()
            except Exception:
                pass

    def summary(self) -> dict:
        with self._lock:
            return {"tag": self.tag, "url": self.url, "frames": self.frames,
                    "counts": dict(sorted(self.counts.items())),
                    "session_ids": sorted(self.session_ids),
                    "by_sid": {k: dict(sorted(v.items())) for k, v in self.by_sid.items()},
                    "error": self.error}


def fetch_json(url: str, timeout: float = 5.0):
    try:
        with httpx.Client(timeout=timeout) as c:
            r = c.get(url)
            if r.status_code >= 400:
                return {"_error": f"HTTP {r.status_code}", "__body": r.text[:300]}
            return r.json()
    except Exception as exc:  # noqa: BLE001
        return {"_error": repr(exc)}
