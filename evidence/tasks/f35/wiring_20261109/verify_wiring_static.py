# -*- coding: utf-8 -*-
"""f35 V4 wiring static verification (invoked via F40 only).

Checks the source-level wiring that the soundscape unit tests cannot see:
catalog V4 imports, new IDs in types, settings version 2, store version 212,
migration 212 wiring, and the question_asked source split in adapters.
"""

import io
import os
import sys
import time

ROOT = r"D:\eureka_agent\cherry-studio-v1.9\src\renderer\src"
SOUND = os.path.join(ROOT, "services", "soundscape")
STORE = os.path.join(ROOT, "store")

DEADLINE_S = 60.0
START = time.monotonic()
FAILS = []


def check(cond, label):
    if time.monotonic() - START > DEADLINE_S:
        raise TimeoutError("static verify exceeded %ss" % DEADLINE_S)
    if cond:
        print("PASS %s" % label)
    else:
        print("FAIL %s" % label)
        FAILS.append(label)


def read(path):
    with io.open(path, "r", encoding="utf-8") as f:
        return f.read()


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    catalog = read(os.path.join(SOUND, "catalog.ts"))
    types = read(os.path.join(SOUND, "types.ts"))
    settings = read(os.path.join(SOUND, "settings.ts"))
    adapters = read(os.path.join(SOUND, "adapters.ts"))
    migrate = read(os.path.join(STORE, "migrate.ts"))
    store_index = read(os.path.join(STORE, "index.ts"))

    v4_imports = catalog.count("/assets/audio/v4/f35_")
    old_imports = catalog.count("/assets/audio/f35_")
    check(v4_imports == 22, "catalog has 22 V4 WAV imports (got %d)" % v4_imports)
    check(old_imports == 0, "catalog has 0 V1-root WAV imports (got %d)" % old_imports)
    check("question_asked:" in catalog and "inventoryId: 'P-02Q'" in catalog, "catalog question_asked / P-02Q")
    check("root_pacing:" in catalog and "inventoryId: 'P-12'" in catalog, "catalog root_pacing / P-12")

    order_q = types.find("'decision_required'")
    order_a = types.find("'question_asked'")
    order_r = types.find("'root_pacing'")
    check(order_q != -1 and order_a > order_q, "types: question_asked follows decision_required")
    check(order_r != -1 and order_r > types.find("'awaiting_elsewhere'"), "types: root_pacing is last event ID")
    check("'P-02Q'" in types and "'P-12'" in types, "types: inventory P-02Q / P-12")
    check("version: 2" in types, "types: SoundscapeSettings.version = 2")

    check("SOUNDSCAPE_VERSION = 2" in settings, "settings: SOUNDSCAPE_VERSION = 2")
    check("export function backfillSoundscapeSettings" in settings, "settings: backfill helper exported")

    check("'212':" in migrate, "migrate: '212' exists")
    check(
        "backfillSoundscapeSettings(settingsSlice.soundscape)" in migrate,
        "migrate: 212 calls backfillSoundscapeSettings",
    )
    check("version: 212" in store_index, "store/index: persist version 212")

    check("source === 'permission_ask'" in adapters, "adapters: permission_ask branch")
    check("emit('question_asked'" in adapters, "adapters: emits question_asked")
    check("emit('decision_required'" in adapters, "adapters: emits decision_required")
    check("root_pacing" in adapters and "BLOCKED" in adapters, "adapters: root_pacing BLOCKED documented")

    if FAILS:
        print("RESULT FAIL (%d)" % len(FAILS))
        return 1
    print("RESULT PASS")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # noqa: BLE001
        print("RESULT UNDECIDABLE %r" % (exc,))
        sys.exit(4)
