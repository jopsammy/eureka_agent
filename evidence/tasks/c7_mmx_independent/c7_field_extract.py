#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""C7 independent extractor: recursively pull request-body field paths out of the
official OpenAPI json files, expanding $ref. Written by the C7 reviewer; it does
NOT read docs/00_*_spec.md or the adapter source, so its output is independent.

usage: python c7_field_extract.py <raw_dir> <image|video|music>
"""
import json
import os
import sys

FILE_GROUPS = {
    "image": ["image_text2image.json", "image_image2image.json", "image_h3_gen.json",
              "image_h3_edit.json", "image_h3_ctxir.json"],
    "video": ["video_t2v.json", "video_i2v.json", "video_s2v.json", "video_fl2v.json",
              "video_v2.json"],
    "music": ["music_openapi.json", "music_lyrics.json"],
}


def resolve(node, schemas, depth=0):
    """Follow $ref chains; return the concrete node (merged with sibling keys)."""
    if depth > 25 or not isinstance(node, dict):
        return node if isinstance(node, dict) else {}
    ref = node.get("$ref")
    if not ref:
        return node
    name = ref.split("/")[-1]
    target = dict(schemas.get(name, {}))
    for k, v in node.items():          # sibling keys next to $ref win
        if k != "$ref":
            target.setdefault(k, v)
    return resolve(target, schemas, depth + 1)


def walk(node, schemas, prefix, out):
    node = resolve(node, schemas)
    props = node.get("properties")
    if not isinstance(props, dict):
        items = node.get("items")
        if items:
            walk(items, schemas, prefix + "[]", out)
        for sub in node.get("allOf", []) or []:
            walk(sub, schemas, prefix, out)
        return
    for name, sub in props.items():
        path = name if not prefix else prefix + "." + name
        out.append(path)
        walk(sub, schemas, path, out)


def fields_of(fname, raw_dir):
    with open(os.path.join(raw_dir, fname), "r", encoding="utf-8") as fh:
        doc = json.load(fh)
    schemas = (doc.get("components") or {}).get("schemas") or {}
    out = []
    for _path, ops in (doc.get("paths") or {}).items():
        for method, op in ops.items():
            if method.lower() not in ("post", "get", "put", "delete"):
                continue
            rb = (op or {}).get("requestBody")
            if not rb:
                continue
            for _ct, media in ((rb.get("content") or {})).items():
                walk((media or {}).get("schema") or {}, schemas, "", out)
    seen, uniq = set(), []
    for p in out:
        if p not in seen:
            seen.add(p)
            uniq.append(p)
    return uniq


def main():
    raw_dir, group = sys.argv[1], sys.argv[2]
    for fname in FILE_GROUPS[group]:
        fpath = os.path.join(raw_dir, fname)
        if not os.path.exists(fpath):
            print("!! MISSING RAW FILE: %s" % fname)
            continue
        fl = fields_of(fname, raw_dir)
        print("\n=== %s : %d request-body field paths ===" % (fname, len(fl)))
        for p in fl:
            print("  " + p)


if __name__ == "__main__":
    main()
