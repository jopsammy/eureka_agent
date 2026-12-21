#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""C7 three-way diff (v2): official OpenAPI field path <-> adapter flag <-> spec doc table.

All three sources are re-derived by this script:
  A) official fields : recomputed from docs/_raw/*.json (walker handles
                       $ref / items / allOf / oneOf / anyOf and per-media-type bodies)
  B) adapter flags   : re-parsed from real `<sub> --help` output, argparse
                       option-definition lines only (epilog example mentions excluded)
  C) spec doc table  : API-field tokens scraped from `|` tables of docs/00_*_spec.md

Normalisation: official path -> kebab (`style.style_weight` -> style-style-weight,
`subject_reference[].image_file` -> subject-reference-image-file).
Pool for matching = subcommand flags + GLOBAL flags (globals reported separately).

usage: python c7_diff2.py <image|video|music>
"""
import json
import os
import re
import subprocess
import sys

RAW = "宣传模块/docs/_raw"
ADAPTER = {"image": "宣传模块/adapters/mmx_image.py",
           "video": "宣传模块/adapters/mmx_video.py",
           "music": "宣传模块/adapters/mmx_music.py"}
SPEC = {"image": "宣传模块/docs/00_image_spec.md",
        "video": "宣传模块/docs/00_video_spec.md",
        "music": "宣传模块/docs/00_music_spec.md"}
GROUP = {
    "image": ["image_text2image.json", "image_image2image.json", "image_h3_gen.json",
              "image_h3_edit.json", "image_h3_ctxir.json"],
    "video": ["video_t2v.json", "video_i2v.json", "video_s2v.json", "video_fl2v.json",
              "video_v2.json"],
    "music": ["music_openapi.json", "music_lyrics.json"],
}
# subcommand -> [(raw file, endpoint, media-type)]
SUB2EP = {
    "image": {
        "generate":       [("image_text2image.json", "/v1/image_generation", "application/json")],
        "subject-ref":    [("image_image2image.json", "/v1/image_generation", "application/json")],
        "h3-generate":    [("image_h3_gen.json", "/v1/images/generations", "application/json")],
        "h3-edit":        [("image_h3_edit.json", "/v1/images/edits", "application/json")],
        "h3-edit-upload": [("image_h3_edit.json", "/v1/images/edits", "multipart/form-data")],
        "h3-context-ir":  [("image_h3_ctxir.json", "/v1/h3_image_context_ir", "application/json")],
    },
    "video": {
        "generate":    [("video_t2v.json", "/v1/video_generation", "application/json"),
                        ("video_i2v.json", "/v1/video_generation", "application/json"),
                        ("video_s2v.json", "/v1/video_generation", "application/json"),
                        ("video_fl2v.json", "/v1/video_generation", "application/json")],
        "v2-generate": [("video_v2.json", "/v2/video_generation", "application/json"),
                        ("video_v2.json", "/v2/h3_context_ir", "application/json"),
                        ("video_v2.json", "/v2/video_regeneration", "application/json")],
    },
    "music": {
        "generate":   [("music_openapi.json", "/v1/music_generation", "application/json")],
        "cover":      [("music_openapi.json", "/v1/music_generation", "application/json")],
        "preprocess": [("music_openapi.json", "/v1/music_cover_preprocess", "application/json")],
        "lyrics":     [("music_lyrics.json", "/v1/lyrics_generation", "application/json")],
    },
}
# fields that only apply to a *different documented usage* of the same endpoint
CONDITIONAL = {
    ("music", "generate"): {"audio_url", "audio_base64", "cover_feature_id"},
}
OPT_RE = re.compile(r"^  (?:-[A-Za-z], )?(--[A-Za-z][A-Za-z0-9-]*)", re.MULTILINE)


def resolve(node, schemas, depth=0):
    if depth > 25 or not isinstance(node, dict):
        return node if isinstance(node, dict) else {}
    ref = node.get("$ref")
    if not ref:
        return node
    tgt = dict(schemas.get(ref.split("/")[-1], {}))
    for k, v in node.items():
        if k != "$ref":
            tgt.setdefault(k, v)
    return resolve(tgt, schemas, depth + 1)


def walk(node, schemas, prefix, out):
    node = resolve(node, schemas)
    props = node.get("properties")
    if not isinstance(props, dict):
        if node.get("items"):
            walk(node["items"], schemas, prefix + "[]", out)
        for key in ("allOf", "oneOf", "anyOf"):
            for sub in node.get(key, []) or []:
                walk(sub, schemas, prefix, out)
        return
    for name, sub in props.items():
        p = name if not prefix else prefix + "." + name
        out.append(p)
        walk(sub, schemas, p, out)


def official(fname, path, media):
    with open(os.path.join(RAW, fname), encoding="utf-8") as fh:
        doc = json.load(fh)
    schemas = (doc.get("components") or {}).get("schemas") or {}
    rb = doc["paths"][path]["post"]["requestBody"]
    sch = rb["content"][media]["schema"]
    out = []
    walk(sch, schemas, "", out)
    seen, uniq = set(), []
    for p in out:
        if p not in seen:
            seen.add(p)
            uniq.append(p)
    return uniq


def kebab(path):
    return path.replace("[]", "").replace(".", "-").replace("_", "-")


def flags_of(cap, sub):
    p = subprocess.run([sys.executable, ADAPTER[cap], sub, "--help"],
                       capture_output=True, timeout=180)
    txt = (p.stdout + b"\n" + p.stderr).decode("utf-8", "replace")
    return set(x[2:] for x in set(OPT_RE.findall(txt)) - {"--help"})


def doc_fields(cap):
    names = set()
    with open(SPEC[cap], encoding="utf-8") as fh:
        for line in fh:
            if not line.lstrip().startswith("|"):
                continue
            for cell in line.split("|"):
                c = cell.strip().strip("`")
                if re.fullmatch(r"[a-z][a-z0-9_]*(\[\])?(\.[a-z][a-z0-9_]*)*", c):
                    names.add(c)
    return names


def main():
    cap = sys.argv[1]
    print("=" * 78)
    print("C7 THREE-WAY DIFF v2 :: %s" % cap)
    print("=" * 78)
    glob = flags_of(cap, "--help")
    docf = doc_fields(cap)
    print("GLOBAL flags (%d): %s" % (len(glob), sorted("--" + g for g in glob)))
    print("spec-doc scraped API-field tokens: %d" % len(docf))
    for sub, eps in SUB2EP[cap].items():
        off = []
        for fname, path, media in eps:
            for f in official(fname, path, media):
                if f not in off:
                    off.append(f)
        cond = CONDITIONAL.get((cap, sub), set())
        off_core = [f for f in off if f not in cond]
        own = flags_of(cap, sub)
        pool = own | glob
        off_k = {kebab(f): f for f in off_core}
        miss = [off_k[k] for k in off_k if k not in pool]
        extra = sorted(own - glob - set(off_k))
        gprovided = sorted(k for k in off_k if k in glob and k not in own)
        print("\n--- %s : official core=%d | own flags=%d | mechanically matched=%d"
              % (sub, len(off_core), len(own), len(off_core) - len(miss)))
        print("    MISSING (official, no flag) : %d  %s" % (len(miss), miss))
        print("    EXTRA   (flag, no official) : %d  %s" % (len(extra), extra))
        if gprovided:
            print("    matched only via GLOBAL flag: %s" % gprovided)
        if cond:
            print("    conditional/other-usage of same endpoint (excluded): %s"
                  % sorted(cond))
        docmiss = [f for f in off_core if f not in docf and kebab(f) not in docf]
        print("    official-not-in-spec-doc : %d %s" % (len(docmiss), docmiss))


if __name__ == "__main__":
    main()
