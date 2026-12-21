"""Static HSG marker measurements. Run via test_entry_adapter.py, one phase per evidence subdirectory."""

import asyncio
import http.server
import json
import os
import random
import shutil
import subprocess
import sys
import threading
from contextlib import redirect_stdout
from functools import partial
from itertools import combinations
from pathlib import Path

from playwright.async_api import async_playwright

sys.dont_write_bytecode = True
from probe_doc_button_embed import SNAPSHOT, STATE_JS, UI, expected_groups

BASELINE_ROOT = UI.parents[2] / '.trae' / 'documents' / 'test_reports' / 'frontend_gate_20261217_131325'


MEASURE = """() => {
  const roster = new Map([...document.querySelectorAll('.roster-cluster-toggle')].map(b =>
    [b.dataset.clusterToggle, [b.querySelector('.rct-key').textContent, b.querySelector('.rct-count').textContent]]));
  const markers = [...document.querySelectorAll('#clusterLayer .cluster-marker')].map(g => {
    const {x, y, width, height} = g.getBoundingClientRect();
    const box = g.getBBox();
    const {e, f} = g.transform.baseVal.getItem(0).matrix;
    return {key:g.dataset.clusterKey, count:+g.dataset.clusterCount, text:g.querySelector('text').textContent,
      title:g.querySelector('title').textContent, aria:g.getAttribute('aria-label'), roster:roster.get(g.dataset.clusterKey),
      role:g.getAttribute('role'), tab:g.tabIndex, expanded:g.getAttribute('aria-expanded'),
      center:[e,f], radius:Math.round(Math.hypot(e-500, f-350)), svg:[box.width,box.height], x,y,width,height};
  });
  const stars = [...document.querySelectorAll('#expandedLayer .claim')].map(g => [g.dataset.claim,g.getAttribute('transform')]);
  const labels = [...document.querySelectorAll('#ringLayer text')].map(t => {
    const {x, y, width, height} = t.getBoundingClientRect();
    return {text:t.textContent, x,y,width,height};
  });
  return {markers,stars,labels};
}"""


def overlaps(a, b):
    return (a['x'] < b['x'] + b['width'] and b['x'] < a['x'] + a['width'] and
            a['y'] < b['y'] + b['height'] and b['y'] < a['y'] + a['height'])


def compact(markers):
    assert all(0 < min(m['svg']) <= max(m['svg']) <= 36 for m in markers), 'SVG outside (0,36]'
    assert all(m['text'] == str(m['count']) for m in markers), 'non-numeric marker'


def check(label, ok):
    print(f"- [{'x' if ok else ' '}] {'PASS' if ok else 'FAIL'} {label}", flush=True)
    if not ok:
        raise AssertionError(label)


def check_markers(dom, data):
    markers = dom['markers']
    expected = {k: n for k, n in expected_groups(data).items() if n >= 2}
    check('One button per foldable family', len(markers) == len(expected) > 0 and
          {m['key']: m['count'] for m in markers} == expected)
    compact(markers)
    check('Bounded numeric markers, no intersecting DOM rectangles', dom['overlaps'] == 0 and
          all(0 < m['width'] <= 37 and 0 < m['height'] <= 37 for m in markers))
    check('Fixed ring labels remain readable', not dom['obscured'])
    check('Collapsed keyboard targets', all(m['role'] == 'button' and m['tab'] == 0 and
          m['expanded'] == 'false' for m in markers))
    check('Complete key, count and action in SVG title, ARIA and roster', all(
        m['roster'] == [m['key'], f"×{m['count']}"] and
        all(m['key'] in s and '展开同族' in s for s in [m['title'], m['aria']]) and
        f"（{m['count']} 个锚点）" in m['title'] and m['aria'].endswith(f"×{m['count']}") for m in markers))


async def measure(page, out, phase, data):
    try:
        await page.wait_for_selector('#app[data-load-state=ready] .cluster-marker')
    except Exception:
        state = await page.evaluate("({load:document.getElementById('app')?.getAttribute('data-load-state'), error:document.getElementById('loadErrorMsg')?.textContent})")
        raise AssertionError(f"page did not become ready: {state}")
    await page.evaluate('document.fonts.ready')
    dom = await page.evaluate(MEASURE)
    state = await page.evaluate(STATE_JS)
    markers = dom['markers']
    dom.update(counts=state['counts'], relations=state['realCount'], root=data['root'],
               overlaps=sum(overlaps(a, b) for a, b in combinations(markers, 2)),
               obscured=[t['text'] for m in markers for t in dom['labels'] if overlaps(m, t)])
    await page.screenshot(path=out / f'{phase}.png')
    (out / f'{phase}.json').write_text(json.dumps(dom, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"{phase} {len(markers)} markers, max {max(m['width'] for m in markers):.3f} × "
          f"{max(m['height'] for m in markers):.3f} px, min width {min(m['width'] for m in markers):.3f} px, "
          f"overlaps {dom['overlaps']}, covered labels {dom['obscured']}", flush=True)
    return dom


def dense_snapshot(data, groups, largest):
    # Pairs share a scope across two different claim types. Exercise long keys and a four-digit count.
    members = []
    for i in range(groups):
        for j in range(largest if i == 0 else 2):
            name = f'mock-{i:03}-{j}'
            members.append(dict(id=name, document_ref=f'{name}.md', family='other', status='closed', lens='closed',
                                scope=f'project-{i//2:03}-' + 'long-scope-' * (10 if i < 2 else 1),
                                claim_type='closure' if i % 2 else 'evidence'))
    total = len(members)
    return dict(schema=data['schema'], source='fixture', generated_at=data['generated_at'], scope='mock',
                producer='probe_cluster_markers', provenance={}, document_root='mock', root='mock',
                members=members, counts=dict(documents=total, claims=total), root_leaf_count=total,
                lens={'global': total, 'unclosed': 0, 'archive': total, 'archive_band': 0,
                      'rings': dict(closed=total, open=0, unknown=0)})


async def check_interactions(page, dom, out):
    before = out / 'before.json'
    if before.exists():
        original = json.loads(before.read_text(encoding='utf-8'))
        check('Original snapshot root, star coordinates, lens and relation totals',
              all(dom[k] == original[k] for k in ('root', 'stars', 'counts', 'relations')))
        check('Default family centers unchanged', [m['center'] for m in dom['markers']] ==
              [m['center'] for m in original['markers']])
    first = page.locator('.cluster-marker').first
    orbit = first.locator('.cluster-orbit')
    fill = await orbit.evaluate('e => getComputedStyle(e).fill')
    await first.hover()
    check('Hover highlights the orbit', await orbit.evaluate('e => getComputedStyle(e).fill') != fill)
    await page.mouse.move(0, 0)
    await first.focus()
    await page.keyboard.press('Tab')
    await page.keyboard.press('Shift+Tab')
    check('Tab focus is visible', await first.evaluate("e => e.matches(':focus-visible')") and
          await orbit.evaluate('e => parseFloat(getComputedStyle(e).strokeWidth) >= 2'))
    for i, marker in enumerate(dom['markers']):
        button = page.locator('.cluster-marker').nth(i)
        key, n = marker['key'], marker['count']
        await button.press('Enter')
        state = await page.evaluate(STATE_JS)
        check(f'{key} Enter reveals members and clue lines only',
              state['linkCount'] == state['linkNodes'] == n and not state['linkHasRealAttr'] and
              state['hiddenClaims'] == sum(m['count'] for m in dom['markers']) - n and
              state['realCount'] == dom['relations'] and state['counts'] == dom['counts'])
        expanded = (await page.evaluate(MEASURE))['markers'][i]
        check(f'{key} expanded title, ARIA and dashed orbit', expanded['expanded'] == 'true' and
              expanded['title'] == f'同族折叠：收起 {key}（{n} 个锚点）' and expanded['aria'] == f'同族折叠 {key} ×{n}' and
              expanded['text'] == str(n) and expanded['svg'] == marker['svg'] and
              await button.locator('.cluster-orbit').evaluate("e => getComputedStyle(e).strokeDasharray !== 'none'"))
        if i == 0:
            await page.screenshot(path=out / 'expanded.png')
        await button.press('Space')
        check(f'{key} Space collapses', await button.get_attribute('aria-expanded') == 'false' and
              await page.locator('.cluster-link').count() == 0)
    await first.click()
    member = await page.locator('.cluster-link').first.get_attribute('data-cluster-member')
    await page.locator(f'.claim[data-claim="{member}"]').click()
    check('Pointer opens the matching dossier', await page.locator('#dossier').is_visible() and
          await page.locator('#app').get_attribute('data-selected-claim') == member)
    await page.locator('.roster-cluster-toggle[aria-expanded=true]').click()
    check('Roster collapses the same family and closes its dossier', await page.locator('#dossier').is_hidden() and
          (await page.evaluate(MEASURE)) == {k: dom[k] for k in ('markers', 'stars', 'labels')})


def static_server():
    # This host's ephemeral range includes Chromium-restricted low ports.
    handler = partial(http.server.SimpleHTTPRequestHandler, directory=str(UI))
    for port in random.sample(range(50000, 60000), 5):
        try:
            server = http.server.ThreadingHTTPServer(('127.0.0.1', port), handler)
        except OSError:
            continue
        threading.Thread(target=server.serve_forever, daemon=True).start()
        return server
    raise OSError('No local static port available')


async def browser_case(phase, out):
    data = json.loads(SNAPSHOT.read_text(encoding='utf-8'))
    errors = []
    server = static_server()
    try:
        port = server.server_port
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(headless=True, timeout=8000)
            try:
                page = await browser.new_page(viewport={'width': 1280, 'height': 800}, reduced_motion='reduce')
                page.set_default_timeout(5000)
                page.on('pageerror', lambda error: errors.append(str(error)))
                url = f'http://127.0.0.1:{port}/constellation.html'
                if phase == 'label-red':
                    mock = dense_snapshot(data, 3, 2)
                    await page.route('**/data/real_snapshot.json', lambda route: route.fulfill(json=mock))
                    await page.goto(url)
                    dom = await measure(page, out, phase, mock)
                    assert len(dom['markers']) == 3 and not errors
                    try:
                        assert not dom['obscured'], dom['obscured']
                    except AssertionError as exc:
                        print('Expected RED', exc)
                    else:
                        raise AssertionError('Expected an occluded label on the initial three-family layout')
                    return
                if phase == 'mock':
                    print('# Synthetic v3 family markers')
                    for groups, largest in [(24, 2), (39, 2), (67, 3), (96, 1000)]:
                        mock = dense_snapshot(data, groups, largest)
                        await page.route('**/data/real_snapshot.json', lambda route: route.fulfill(json=mock), times=1)
                        await page.goto(url)
                        served = await page.evaluate("fetch('./src/constellation.js').then(r => r.text())")
                        check('Served source includes reserved-slot planner',
                              'tracksLeft' in served and 'CLUSTER_LABEL_ZONES' in served)
                        dom = await measure(page, out, f'mock-{groups}', mock)
                        check_markers(dom, mock)
                        check('Distinct orbits and all requested groups', len(dom['markers']) == groups and
                              len({m['radius'] for m in dom['markers']}) > 1)
                        check('Badges remain within chart', all(18 <= x <= 982 and 18 <= y <= 682
                              for x, y in (m['center'] for m in dom['markers'])))
                    assert not errors, errors
                    return
                await page.goto(url)
                dom = await measure(page, out, phase, data)
                markers = dom['markers']
                if phase == 'before':
                    print([(m['text'], m['width'], m['height']) for m in markers])
                    try:
                        compact(markers)
                    except AssertionError as exc:
                        print('Expected RED', exc)
                    else:
                        raise AssertionError('Original long labels should fail the size bound')
                else:
                    check_markers(dom, data)
                    await check_interactions(page, dom, out)
                assert not errors, errors
            finally:
                await browser.close()
    finally:
        server.shutdown()
        server.server_close()


async def main():
    # <frontend_gate>/<adapter run>/<case>/case_result.json
    result = Path(os.environ['TEST_WALL_CASE_RESULT_FILE'])
    out = result.parents[2]
    assert out.name.startswith('frontend_gate_')
    phase = sys.argv[1]
    logs = {'unit': 'test1_streamlit.log', 'after': 'test2_playwright.log', 'mock': 'test3_mock_checklist.md',
            'before': 'before.log', 'label-red': 'label-red.log'}
    raw = result.parent / logs[phase]
    if phase == 'after':
        for name in ('before.json', 'before.png'):
            source = BASELINE_ROOT / name
            if source.is_file():
                shutil.copyfile(source, out / name)
    with raw.open('x', encoding='utf-8') as log, redirect_stdout(log):
        if phase == 'unit':
            cmd = ['node.exe', '--test', '--test-reporter=tap', '--test-concurrency=1', '--test-timeout=10000',
                   'tests/family_fold.test.mjs', 'tests/three_lens.test.mjs', 'tests/relations.v3.test.mjs',
                   'tests/constellation.relations.pin.test.mjs', 'tests/hsg_repo_root.pin.test.mjs']
            print('此 UI 无 Streamlit，使用 Node 单测。', UI, '\n', subprocess.list2cmdline(cmd), flush=True)
            subprocess.run(cmd, cwd=UI, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=22,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        else:
            async with asyncio.timeout(25):
                await browser_case(phase, out)
    with (out / logs[phase]).open('xb') as report:
        report.write(raw.read_bytes())
    print(raw.read_text(encoding='utf-8'))
    result.write_text(json.dumps({'status': 'PASS'}), encoding='utf-8')


if __name__ == '__main__':
    asyncio.run(main())
