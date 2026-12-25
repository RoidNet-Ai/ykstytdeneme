#!/usr/bin/env python3
"""Store-page verdicts must say which fact they are.

Two failures this pins down:

1. A read that did not happen and a page that is not there used to share one item.
   "Store page unverified since the last check" read as a caution about the app when
   it was a statement about our own failed read, and a soft verdict nobody can tell
   apart from a real one is how a genuine dead page gets ignored later. Now a failed
   read is its own item, worded as the check's failure; a fresh 404 for a published
   app is the only thing that reddens.

2. One number per fact. The screenshot count is read from the Play API, which lags
   the store by up to a day, while the board's own screenshot item is read from the
   page. Two numbers for one fact is worse than one wrong number. A below-target
   count now comes from the page, stamped with when it was read, with the API number
   kept beside it.

Runs the real functions out of omar2_board.py, extracted with ast because the module
collects at import time.

    python3 .github/test_store_page_finding.py
"""
import ast
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
SRC = (HERE / 'omar2_board.py').read_text()
WANT = {'_age_hours', 'merge_store_pages', 'store_page_finding', 'page_screenshot_count',
        'play_page_read', 'refresh_play_shot_counts', 'verify_store_pages',
        'version_mentions', 'version_text_conflicts'}

tree = ast.parse(SRC)
mod = ast.Module(body=[n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in WANT],
                 type_ignores=[])
g = {'time': time, 'os': __import__('os'), 're': re, 'urllib': urllib,
     'STORE_PAGES_MAX_AGE_H': 6, 'STORE_PAGES_MIN_PASSES': 3,
     'PAGE_UA': 'test-agent', 'VERSION_TEXT_EXEMPT': ('anr_rate',),
     '_AR_DIGITS': '\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669'}
exec(compile(mod, '<omar2_board>', 'exec'), g)
store_page_finding = g['store_page_finding']
page_screenshot_count = g['page_screenshot_count']
refresh_play_shot_counts = g['refresh_play_shot_counts']
verify_store_pages = g['verify_store_pages']
version_mentions = g['version_mentions']
version_text_conflicts = g['version_text_conflicts']

APP_PUBLISHED = {'id': 'x', 'package': 'com.roidnet.x', 'play': {'state': 'completed', 'version': '4'}}
APP_DRAFT = {'id': 'y', 'package': 'com.roidnet.y', 'play': {'state': 'draft', 'version': '4'}}
APP_NONE = {'id': 'z', 'package': 'com.roidnet.z', 'play': None}

GONE = {'verdict': 'gone', 'attempts': [{'status': 404, 'locale': 'en/US'}] * 3,
        'read_at': '2026-12-22T04:18:29', 'age_hours': 44.7, 'ever_live': True}

failed = 0


def check(label, ok, got=None):
    global failed
    print(('PASS ' if ok else 'FAIL ') + label + ('' if ok else f' -> {got}'))
    failed += 0 if ok else 1


def page(**kw):
    p = dict(GONE)
    p.update(kw)
    return p


def item(app, pg):
    f = store_page_finding(app, pg)
    return (None, None, None) if f is None else (f.get('layer'), f.get('severity'), f.get('title'))


# --- who the fact belongs to -------------------------------------------------
layer, sev, title = item(APP_PUBLISHED, page(stale=False, age_hours=1.2))
check('fresh 404 for a published app is a problem', (layer, sev) == ('problem', 'high'), (layer, sev))
check('fresh 404 names the page, not the check', 'vanished' in (title or '').lower(), title)

layer, sev, title = item(APP_PUBLISHED, page(stale=True))
check('stale 404 is quiet', (layer, sev) == ('quiet', 'info'), (layer, sev))
check('stale 404 says the check is old, not that the app is missing',
      'not re-checked' in (title or '').lower(), title)

layer, sev, title = item(APP_PUBLISHED, page(verdict='unknown', attempts=[{'status': 0}] * 3))
check('a read that failed is quiet', (layer, sev) == ('quiet', 'info'), (layer, sev))
check('a read that failed is worded as our check', 'could not read' in (title or '').lower(), title)
f = store_page_finding(APP_PUBLISHED, page(verdict='unknown', attempts=[{'status': 0}] * 3))
check('a read that failed is labelled about the collector',
      (f or {}).get('evidence', {}).get('about') == 'collector', (f or {}).get('evidence'))

layer, sev, title = item(APP_PUBLISHED, page(read_failed={'status': 0}, inline_verify={'status': 0}))
check('a timeout at build time stays quiet and about the check',
      (layer, sev) == ('quiet', 'info') and 'could not read' in (title or '').lower(), (layer, sev, title))

layer, sev, title = item(APP_DRAFT, page(stale=False, age_hours=1.2, ever_live=False))
check('fresh 404 for a draft app is quiet and not a loss',
      (layer, sev) == ('quiet', 'info') and 'launched' in (title or '').lower(), (layer, sev, title))

layer, sev, title = item(APP_NONE, page(stale=False, age_hours=1.2, ever_live=False))
check('404 for an app with no release record is quiet', (layer, sev) == ('quiet', 'info'), (layer, sev))

check('a live verdict clears the item', store_page_finding(APP_PUBLISHED, page(verdict='live')) is None)


# --- one fresh read settles a carried verdict --------------------------------
def reader_200(pkg, hl='en', gl='US', timeout=30):
    return dict(status=200, count=6, title='Invoice Generator', at='2026-12-25T01:00:00')


def reader_404(pkg, hl='en', gl='US', timeout=30):
    return dict(status=404, count=None, title=None, at='2026-12-25T01:00:00')


def reader_0(pkg, hl='en', gl='US', timeout=30):
    return dict(status=0, count=None, title=None, at='2026-12-25T01:00:00', error='timeout')


pages = dict(apps={'com.roidnet.x': page(stale=True)}, summary=dict(packages=1, stale=1))
verify_store_pages(pages, reader=reader_200)
rec = pages['apps']['com.roidnet.x']
check('a 200 at build time clears a carried 404',
      rec.get('verdict') == 'live' and store_page_finding(APP_PUBLISHED, rec) is None, rec.get('verdict'))

pages = dict(apps={'com.roidnet.x': page(stale=True)}, summary=dict(packages=1, stale=1))
verify_store_pages(pages, reader=reader_404)
rec = pages['apps']['com.roidnet.x']
f = store_page_finding(APP_PUBLISHED, rec)
check('a 404 at build time confirms a carried 404 into a problem',
      f is not None and f.get('severity') == 'high' and not rec.get('stale'),
      (rec.get('stale'), (f or {}).get('severity')))

pages = dict(apps={'com.roidnet.x': page(stale=True)}, summary=dict(packages=1, stale=1))
verify_store_pages(pages, reader=reader_0)
rec = pages['apps']['com.roidnet.x']
f = store_page_finding(APP_PUBLISHED, rec)
check('a failed read at build time never becomes a problem',
      f is not None and f.get('layer') == 'quiet' and 'could not read' in (f.get('title') or '').lower(),
      (f or {}).get('title'))


# --- one number per fact ------------------------------------------------------
check('the page states its own screenshot total',
      page_screenshot_count('<img alt="Screenshot 3 of 6" />') == 6)
check('the indices are the fallback',
      page_screenshot_count('<button data-screenshot-index="0"></button>'
                            '<button data-screenshot-index="2"></button>') == 3)
check('an unreadable page gives no count, never zero', page_screenshot_count('<html></html>') is None)


def shot_reader(pkg, hl='en', gl='US', timeout=30):
    return dict(status=200, count=6, title='Invoice Generator', at='2026-12-25T01:00:00')


play = dict(available=True, read_at='2026-12-25T00:40:00', listings=[
    dict(locale='en-US', images={'phoneScreenshots': dict(count=7)}),
    dict(locale='ar', images={'phoneScreenshots': dict(count=8)}),
])
refresh_play_shot_counts('com.roidnet.invoice', play, gap=0, reader=shot_reader)
en = play['listings'][0]['images']['phoneScreenshots']
ar = play['listings'][1]['images']['phoneScreenshots']
check('a below-target count comes from the page, stamped',
      en['count'] == 6 and en['count_source'] == 'store page' and en['count_read_at'],
      en)
check('the API number is kept beside it', en.get('api_count') == 7, en)
check('a listing at target is left alone', ar['count'] == 8 and 'count_source' not in ar, ar)

# --- a finding may not name a version its own play block contradicts ----------
check('an Arabic version mention is read',
      version_mentions('\u0627\u0644\u0625\u0635\u062f\u0627\u0631 \u0663') == {'3'})
check('a tagged build is read', version_mentions('sent v1.4.1-4 to production') == {'1.4.1-4'})

apps = [
    {'id': 'stale', 'play': {'version': '4'},
     'findings': [{'kind': 'admob_policy', 'title': 't', 'detail': '\u0627\u0644\u0625\u0635\u062f\u0627\u0631 \u0663'}]},
    {'id': 'anr', 'play': {'version': '17'},
     'findings': [{'kind': 'anr_rate', 'title': 't', 'detail': '\u0627\u0644\u0625\u0635\u062f\u0627\u0631 4'}]},
    {'id': 'agrees', 'play': {'version': '6'},
     'findings': [{'kind': 'play_shots', 'title': 't', 'detail': 'version 6'}]},
    {'id': 'noversion', 'play': {'version': '9'},
     'findings': [{'kind': 'play_shots', 'title': 't', 'detail': 'no version named here'}]},
]
conf = version_text_conflicts(apps)
check('a stale version in the prose is named', [c['app'] for c in conf] == ['stale'], conf)
check('an ANR item naming the version the data belongs to is exempt',
      all(c['app'] != 'anr' for c in conf), conf)
check('a finding that agrees with its play block is silent',
      all(c['app'] != 'agrees' for c in conf), conf)

# --- an unreadable page is never a count --------------------------------------
def blank_reader(pkg, hl='en', gl='US', timeout=15, retries=1):
    return dict(status=200, count=None, has_block=False, title='x', at='2026-12-25T01:00:00')


play2 = dict(available=True, read_at='2026-12-25T00:40:00', listings=[
    dict(locale='en-US', images={'phoneScreenshots': dict(count=7)}),
])
refresh_play_shot_counts('com.roidnet.invoice', play2, gap=0, reader=blank_reader)
sh = play2['listings'][0]['images']['phoneScreenshots']
check('a page with no screenshot block does not become a count of zero', sh['count'] == 7, sh)
check('it is recorded as unread, not as the page number',
      sh.get('count_unread') is True and sh['count_source'].startswith('play api'), sh)

calls = []


def counting_reader(pkg, hl='en', gl='US', timeout=15, retries=1):
    calls.append(pkg)
    return dict(status=200, count=6, title='x', at='2026-12-25T01:00:00')


pages2 = dict(apps={'com.roidnet.a': page(verdict='live', stale=True),
                    'com.roidnet.b': page(stale=True)}, summary=dict(packages=2, stale=2))
verify_store_pages(pages2, reader=counting_reader)
check('a stale live verdict is not re-read', calls == ['com.roidnet.b'], calls)

print()
print(f'{failed} failure(s)')
sys.exit(1 if failed else 0)
