# -*- coding: utf-8 -*-
"""w4 provider config classification: empty key = degrade; malformed = fail-loud.

Pure function-level probe (no process starts); uses temporary JSON files.
"""
import argparse
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, c_root := os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
import w4_common as c  # noqa: E402


def load_start_dev():
    import importlib.util
    spec = importlib.util.spec_from_file_location('start_dev_probe', c.START_DEV)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def write_cfg(obj):
    fd, path = tempfile.mkstemp(suffix='.json')
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        if isinstance(obj, str):
            f.write(obj)
        else:
            json.dump(obj, f, ensure_ascii=False)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--red', action='store_true')
    args = ap.parse_args()
    m = load_start_dev()
    empty_key = {'provider': {'Cherry-deepseek': {'options': {
        'apiKey': '', 'baseURL': 'https://api.deepseek.com'}}}}
    missing_options = {'provider': {'Cherry-deepseek': {}}}
    bad_base = {'provider': {'Cherry-deepseek': {'options': {
        'apiKey': 'x', 'baseURL': ''}}}}
    good = {'provider': {'Cherry-deepseek': {'options': {
        'apiKey': 'x', 'baseURL': 'https://api.deepseek.com/'}}}}
    paths = [write_cfg(x) for x in (empty_key, missing_options, bad_base, good, '{not json')]
    try:
        if args.red:
            try:
                m.read_provider_config(paths[0])
            except Exception:
                return c.red_assert_false(False, 'empty key did not raise (unexpected)')
            return c.red_assert_false(True, 'empty key did not raise')
        try:
            m.read_provider_config(paths[0])
            raise AssertionError('empty key did not raise')
        except m.ProviderCredentialAbsent as exc:
            c.log(f'PASS empty-key -> ProviderCredentialAbsent: {str(exc)[:90]}')
        except m.ProviderConfigError as exc:
            raise AssertionError(f'empty key raised generic ProviderConfigError: {exc}')
        for idx, label in ((1, 'missing options'), (2, 'empty baseURL'), (4, 'bad JSON')):
            try:
                m.read_provider_config(paths[idx])
                raise AssertionError(f'{label} did not raise')
            except m.ProviderCredentialAbsent as exc:
                raise AssertionError(f'{label} wrongly classified as credential absent: {exc}')
            except m.ProviderConfigError:
                c.log(f'PASS {label} -> ProviderConfigError (fail-loud)')
        cfg = m.read_provider_config(paths[3])
        assert cfg['base_url'] == 'https://api.deepseek.com', cfg
        c.log(f'PASS good config -> key_len={len(cfg["api_key"])} base={cfg["base_url"]}')
        c.log('PASS provider config classification')
        return 0
    finally:
        for p in paths:
            try:
                os.remove(p)
            except OSError:
                pass


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(f'FAIL {exc}', file=sys.stderr)
        raise SystemExit(1)
    except Exception as exc:  # noqa: BLE001
        print(f'FAIL {type(exc).__name__}: {exc}', file=sys.stderr)
        raise SystemExit(1)
