#!/usr/bin/env python3
"""Store-page verdicts must not share a severity with live failures.

The collector used to file a stale 404 - a read older than one checker run, for an app that
answers 200 today - at severity high, layer problem. Two of those sat on the board for two
days looking exactly like live failures. The rule now: a stale verdict is quiet and says
when it was read; only a fresh 404 is a problem; a fresh 200 clears the item.

This test runs the four cases against the real functions in omar2_board.py, extracted with
ast because the module does its collection at import time.

    python3 .github/test_store_page_finding.py
"""
import ast
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
SRC = (HERE / 'omar2_board.py').read_text()
WANT = {'_age_hours', 'merge_store_pages', 'store_page_finding'}

tree = ast.parse(SRC)
mod = ast.Module(body=[n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in WANT],
                 type_ignores=[])
g = {'time': time, 'os': __import__('os'), 'STORE_PAGES_MAX_AGE_H': 6, 'STORE_PAGES_MIN_PASSES': 3}
exec(compile(mod, '<omar2_board>', 'exec'), g)
store_page_finding = g['store_page_finding']

APP_PUBLISHED = {'id': 'x', 'package': 'com.roidnet.x', 'play': {'state': 'completed', 'version': '4'}}
APP_DRAFT = {'id': 'y', 'package': 'com.roidnet.y', 'play': {'state': 'draft', 'version': '4'}}
APP_NONE = {'id': 'z', 'package': 'com.roidnet.z', 'play': None}

GONE = {'verdict': 'gone', 'attempts': [{'status': 404, 'locale': 'en/US'}] * 3,
        'read_at': '2026-12-22T04:18:29', 'age_hours': 44.7, 'ever_live': True}


def page(**kw):
    p = dict(GONE)
    p.update(kw)
    return p


cases = [
    # (label, app, page, expected layer, expected severity)
    ('stale 404 for a published app', APP_PUBLISHED, page(stale=True), 'quiet', 'info'),
    ('fresh 404 for a published app', APP_PUBLISHED, page(stale=False, age_hours=1.2), 'problem', 'high'),
    ('fresh 404 for a draft app', APP_DRAFT, page(stale=False, age_hours=1.2, ever_live=False), 'quiet', 'info'),
    ('404 for an app with no release record', APP_NONE, page(stale=False, age_hours=1.2, ever_live=False), 'quiet', 'info'),
]

failed = 0
for label, app, pg, want_layer, want_sev in cases:
    got = store_page_finding(app, pg)
    ok = got is not None and got.get('layer') == want_layer and got.get('severity') == want_sev
    print(('PASS ' if ok else 'FAIL ') + label +
          f' -> {None if got is None else (got.get("layer"), got.get("severity"))}')
    failed += 0 if ok else 1

# a live verdict clears the item outright
if store_page_finding(APP_PUBLISHED, page(verdict='live')) is not None:
    print('FAIL live verdict must clear the item')
    failed += 1
else:
    print('PASS live verdict clears the item')

sys.exit(1 if failed else 0)
