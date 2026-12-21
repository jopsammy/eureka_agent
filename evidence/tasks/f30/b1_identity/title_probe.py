"""f30 R1 D3 channel-B title probe (CDP 9353, dev-20).

RED  = counterfactual assertion document.title == 'Cherry Studio' -> must raise AssertionError
GREEN= positive assertion document.title == 'Eureka Agent'       -> must pass

Writes evidence/title_probe_output.json.
"""

import asyncio
import json
import pathlib
import sys
import urllib.request

CDP_BASE = 'http://127.0.0.1:9353'
EV = pathlib.Path(r'D:\eureka_agent\test_reports\f30\b1_identity\evidence')
EXPECT_HREF_TOKEN = '127.0.0.1:5193'

EXPR = """({
  title: document.title,
  href: location.href,
  titleEls: document.querySelectorAll('title').length
})"""


async def evaluate(ws_url):
    import websockets

    async with websockets.connect(ws_url, max_size=1 << 24, open_timeout=10) as sock:
        await sock.send(json.dumps({
            'id': 1,
            'method': 'Runtime.evaluate',
            'params': {'expression': EXPR, 'returnByValue': True, 'awaitPromise': True},
        }))
        reply = json.loads(await sock.recv())
    result = reply.get('result', {})
    if 'exceptionDetails' in result:
        raise RuntimeError('CDP evaluate exception: ' + json.dumps(result['exceptionDetails'])[:800])
    return result.get('result', {}).get('value')


def main():
    targets = json.load(urllib.request.urlopen(CDP_BASE + '/json/list', timeout=5))
    pages = [t for t in targets if t.get('type') == 'page']
    matching = [p for p in pages if EXPECT_HREF_TOKEN in (p.get('url') or '')]
    instrument = {
        'cdp': CDP_BASE,
        'pages_total': len(pages),
        'page_urls': [p.get('url') for p in pages],
        'matching_page_found': bool(matching),
        'connect_target_url': matching[0].get('url') if matching else None,
        'matching_page_has_ws': bool(matching and matching[0].get('webSocketDebuggerUrl')),
    }
    if not matching:
        out = {'instrument': instrument, 'verdict': 'inconclusive-no-target'}
        EV.mkdir(parents=True, exist_ok=True)
        (EV / 'title_probe_output.json').write_text(
            json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 2

    observed = asyncio.run(evaluate(matching[0]['webSocketDebuggerUrl']))
    instrument['title_els'] = observed['titleEls']
    instrument['dom_anchor_ok'] = observed['titleEls'] > 0
    instrument['observed_title'] = observed['title']
    instrument['observed_href'] = observed['href']

    red_raised = False
    try:
        assert observed['title'] == 'Cherry Studio', 'counterfactual failed'
    except AssertionError:
        red_raised = True

    green_pass = False
    green_error = None
    try:
        assert observed['title'] == 'Eureka Agent', 'expected Eureka Agent, got %r' % observed['title']
        green_pass = True
    except AssertionError as exc:
        green_error = str(exc)

    out = {
        'title': observed['title'],
        'href': observed['href'],
        'titleEls': observed['titleEls'],
        'red_expected_assertion_error': red_raised,
        'red_ok': red_raised,
        'green_expected_pass': green_pass,
        'green_pass': green_pass,
        'green_error': green_error,
        'instrument': instrument,
        'verdict': 'red-green-ok' if (red_raised and green_pass) else 'inconclusive-or-fail',
    }
    EV.mkdir(parents=True, exist_ok=True)
    (EV / 'title_probe_output.json').write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if (red_raised and green_pass and instrument['dom_anchor_ok']) else 1


if __name__ == '__main__':
    sys.exit(main())
