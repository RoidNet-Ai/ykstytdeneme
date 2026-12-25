#!/usr/bin/env python3
"""An app the dashboard index does not list must still reach the board, and an app the
identity guard excludes must say so.

Four apps are live on RoidNet's developer page and in neither the dashboard index nor the
board: a policy warning or a crash spike on any of them would reach nobody. They are read
from the collector's own supplement rather than added to the dashboard index, because
adding an app to the audit must not put a card on a page he reads. One of the four is not a
com.roidnet package, and the guard still keeps it out - but it is returned with its reason
instead of disappearing.

    python3 .github/test_extra_apps.py
"""
import ast
import json
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
SRC = (HERE / 'omar2_board.py').read_text()
WANT = {'load_extra_apps'}

tree = ast.parse(SRC)
mod = ast.Module(body=[n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in WANT],
                 type_ignores=[])
g = {'json': json, 'os': __import__('os'), 'EXTRA_APPS': str(HERE / 'omar2_extra_apps.json')}
exec(compile(mod, '<omar2_board>', 'exec'), g)
load_extra_apps = g['load_extra_apps']

failed = 0


def check(label, ok, got=None):
    global failed
    print(('PASS ' if ok else 'FAIL ') + label + ('' if ok else f' -> {got}'))
    failed += 0 if ok else 1


# the real file that ships with the collector
kept, skipped = load_extra_apps()
check('the shipped supplement is readable', bool(kept), len(kept))
check('every kept entry is a com.roidnet package',
      all(r['package'].startswith('com.roidnet.') for r in kept), [r['package'] for r in kept])
check('the non-com.roidnet app is skipped, not dropped', len(skipped) >= 1, skipped)
check('the skipped app carries a reason', all(s.get('why') for s in skipped), skipped)
check('the four found apps are all accounted for',
      len(kept) + len(skipped) == 4, (len(kept), len(skipped)))

# a broken file must not take the collector down with it
with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f:
    f.write('{not json')
    bad = f.name
kept_bad, skipped_bad = load_extra_apps(bad)
check('an unreadable supplement returns no apps and no crash', kept_bad == [], kept_bad)
check('an unreadable supplement says why', bool(skipped_bad and skipped_bad[0].get('why')), skipped_bad)

print()
print(f'{failed} failure(s)')
sys.exit(1 if failed else 0)
