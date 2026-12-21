"""Independent static verification: V4 asset switch, SHA vs manifests, catalog/types static facts."""
import os, json, hashlib, re, sys

ROOT = r'D:\eureka_agent'
BASE = os.path.join(ROOT, 'modules', '模块15_音景资产', 'assets', 'audio')
CATALOG = os.path.join(ROOT, 'cherry-studio-v1.9', 'src', 'renderer', 'src', 'services', 'soundscape', 'catalog.ts')
TYPES = os.path.join(ROOT, 'cherry-studio-v1.9', 'src', 'renderer', 'src', 'services', 'soundscape', 'types.ts')

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(65536), b''):
            h.update(b)
    return h.hexdigest()

results = {}

# --- A. SHA vs manifest per version ---
manifests = [('', 'manifest.json'), ('v2', 'manifest_v2.json'), ('v3', 'manifest_v3.json'), ('v4', 'manifest_v4.json')]
sha_report = {}
all_ok = True
for sub, man in manifests:
    d = os.path.join(BASE, sub) if sub else BASE
    mp = os.path.join(d, man)
    m = json.load(open(mp, encoding='utf-8'))
    sounds = m['sounds']
    wavs = sorted(f for f in os.listdir(d) if f.endswith('.wav'))
    label = sub or 'V1root'
    detail = []
    ok = True
    for s in sounds:
        asset = s['asset']
        fp = os.path.join(d, asset)
        if not os.path.exists(fp):
            detail.append({'asset': asset, 'exists': False}); ok = False; continue
        actual = sha256(fp)
        expect = s.get('sha256')
        match = (expect is not None and actual.lower() == expect.lower())
        if not match: ok = False
        detail.append({'asset': asset, 'exists': True, 'sha_match': match, 'expect': expect, 'actual': actual})
    # every wav on disk should be in manifest
    disk_not_in_manifest = sorted(set(wavs) - set(s['asset'] for s in sounds))
    manifest_not_on_disk = sorted(set(s['asset'] for s in sounds) - set(wavs))
    if disk_not_in_manifest or manifest_not_on_disk: ok = False
    sha_report[label] = {
        'wav_count': len(wavs),
        'manifest_count_field': m.get('count'),
        'manifest_sounds_len': len(sounds),
        'all_sha_match': ok,
        'disk_not_in_manifest': disk_not_in_manifest,
        'manifest_not_on_disk': manifest_not_on_disk,
        'detail': detail,
    }
    all_ok = all_ok and ok
    print(f'[{label}] wavs={len(wavs)} manifest.count={m.get("count")} sounds={len(sounds)} all_sha_match={ok} disk-extra={disk_not_in_manifest} manifest-missing={manifest_not_on_disk}')
results['sha_vs_manifest_all_ok'] = all_ok
results['sha_report'] = sha_report

# --- A2. catalog imports ---
cat = open(CATALOG, encoding='utf-8').read()
imports = re.findall(r"import\s+(\w+)\s+from\s+'([^']+?\.wav\?url)'", cat)
print(f'\n[catalog] wav imports = {len(imports)}')
v4 = [i for i in imports if '/assets/audio/v4/' in i[1]]
non_v4 = [i for i in imports if '/assets/audio/v4/' not in i[1]]
v1_root = [i for i in imports if re.search(r'/assets/audio/f35_', i[1])]
print(f'  -> v4 = {len(v4)}, non-v4 = {len(non_v4)}, v1-root-residue = {len(v1_root)}')
# unique assets imported
uniq_assets = sorted(set(os.path.basename(i[1].split('?')[0]) for i in imports))
print(f'  -> unique asset basenames = {len(uniq_assets)}')
# every imported basename exists in v4 dir
v4dir = os.path.join(BASE, 'v4')
missing_v4 = [b for b in uniq_assets if not os.path.exists(os.path.join(v4dir, b))]
print(f'  -> imported basenames missing on disk v4 = {missing_v4}')
results['catalog'] = {
    'import_count': len(imports),
    'v4': len(v4),
    'non_v4': [x[1] for x in non_v4],
    'v1_root_residue': [x[1] for x in v1_root],
    'unique_assets': uniq_assets,
    'missing_in_v4_dir': missing_v4,
}

# --- B. types / catalog semantics ---
types = open(TYPES, encoding='utf-8').read()
def arr_between(text, start_marker, end_marker):
    i = text.index(start_marker)
    j = text.index(end_marker, i)
    return text[i:j]

# SOUND_EVENT_IDS block
blk = arr_between(types, 'SOUND_EVENT_IDS = [', '] as const')
event_ids = re.findall(r"'([^']+)'", blk)
inv_blk = arr_between(types, 'INVENTORY_IDS = [', '] as const')
inv_ids = re.findall(r"'([^']+)'", inv_blk)
print(f'\n[types] SOUND_EVENT_IDS={len(event_ids)} (question_asked={"question_asked" in event_ids}, root_pacing={"root_pacing" in event_ids})')
print(f'[types] INVENTORY_IDS={len(inv_ids)} (P-02Q={"P-02Q" in inv_ids}, P-12={"P-12" in inv_ids})')
results['types'] = {
    'sound_event_ids_len': len(event_ids),
    'has_question_asked': 'question_asked' in event_ids,
    'has_root_pacing': 'root_pacing' in event_ids,
    'inventory_ids_len': len(inv_ids),
    'has_P-02Q': 'P-02Q' in inv_ids,
    'has_P-12': 'P-12' in inv_ids,
    'sound_event_ids': event_ids,
    'inventory_ids': inv_ids,
}

# catalog entries: parse each top-level key block for className / inventoryId / chatbox
entries = {}
for m in re.finditer(r"^\s{2}(\w+):\s*\{", cat, re.M):
    name = m.group(1)
    # ensure this is within SOUND_CATALOG not other object
    start = m.start()
    # find matching closing brace by simple depth scan
    depth = 0; i = cat.index('{', m.start())
    while i < len(cat):
        if cat[i] == '{': depth += 1
        elif cat[i] == '}':
            depth -= 1
            if depth == 0: break
        i += 1
    block = cat[m.start():i+1]
    inv = re.search(r"inventoryId:\s*'([^']+)'", block)
    cls = re.search(r"className:\s*'([^']+)'", block)
    cb = re.search(r"chatbox:\s*'([^']+)'", block)
    entries[name] = {'inventoryId': inv.group(1) if inv else None,
                     'className': cls.group(1) if cls else None,
                     'chatbox': cb.group(1) if cb else None}

cat_ok = (
    'question_asked' in entries and entries['question_asked']['className'] == 'notification' and entries['question_asked']['inventoryId'] == 'P-02Q'
    and 'root_pacing' in entries and entries['root_pacing']['className'] == 'notification' and entries['root_pacing']['inventoryId'] == 'P-12'
)
chatbox = re.search(r"CHATBOX_SOUND_IDS[^=]*=\s*\[([^\]]+)\]", cat)
chatbox_ids = re.findall(r"'([^']+)'", chatbox.group(1)) if chatbox else []
chatbox_clean = ('question_asked' not in chatbox_ids) and ('root_pacing' not in chatbox_ids)
print(f'[catalog] entries parsed={len(entries)} question_asked={entries.get("question_asked")} root_pacing={entries.get("root_pacing")}')
print(f'[catalog] CHATBOX_SOUND_IDS={chatbox_ids} clean={chatbox_clean}')
print(f'[catalog] ALL_SOUND_IDS derived from Object.values(SOUND_CATALOG): {bool(re.search(r"ALL_SOUND_IDS = ALL_SOUNDS.map", cat))} ; ALL_SOUNDS = Object.values: {bool(re.search(r"ALL_SOUNDS: SoundMeta\\[\\] = Object.values\\(SOUND_CATALOG\\)", cat))}')
results['catalog_entries'] = {
    'entries_count': len(entries),
    'question_asked': entries.get('question_asked'),
    'root_pacing': entries.get('root_pacing'),
    'chatbox_ids': chatbox_ids,
    'chatbox_clean': chatbox_clean,
    'entries': entries,
    'all_sound_ids_derived': bool(re.search(r"ALL_SOUND_IDS = ALL_SOUNDS.map", cat)),
}

# --- C static settings version ---
settings = open(os.path.join(os.path.dirname(CATALOG), 'settings.ts'), encoding='utf-8').read()
m = re.search(r"SOUNDSCAPE_VERSION\s*=\s*(\d+)", settings)
print(f'\n[settings] SOUNDSCAPE_VERSION = {m.group(1) if m else None}')
results['settings_version'] = int(m.group(1)) if m else None

# --- print JSON ---
out = os.path.join(ROOT, 'test_reports', 'f35', 'verify_wiring', 'part_a_static.json')
json.dump(results, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('\nwrote', out)
