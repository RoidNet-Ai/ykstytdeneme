"""Read-only: what title does every app's Play listing carry, per language?

Walks every app under the developer account, opens a transient edit, reads the
listing titles and the feature graphic URL per language, then deletes the edit.
Nothing is written to any listing.

  python3 .github/play_audit.py                # every app the account holds
  AUDIT_LIMIT=20 python3 .github/play_audit.py # first 20 candidates, to pilot
  AUDIT_PKGS=com.roidnet.x,com.roidnet.y python3 .github/play_audit.py
"""
import concurrent.futures as cf
import json
import os
import sys

import requests
from google.auth.transport.requests import AuthorizedSession
from google.oauth2 import service_account

creds = service_account.Credentials.from_service_account_file(
    'play-sa.json', scopes=['https://www.googleapis.com/auth/androidpublisher'])
s = AuthorizedSession(creds)
B = 'https://androidpublisher.googleapis.com/androidpublisher/v3/applications'

# the repos are named after the package minus com.roidnet., so they give the
# candidate list; anything without a listing answers 401/404 and drops out
pkgs = [p for p in os.environ.get('AUDIT_PKGS', '').split(',') if p]
if not pkgs:
    tok = os.environ.get('GITHUB_TOKEN', '')
    names, page = [], 1
    while True:
        r = requests.get('https://api.github.com/orgs/RoidNet-Ai/repos',
                         params={'per_page': 100, 'page': page},
                         headers={'Authorization': 'Bearer ' + tok}, timeout=60)
        r.raise_for_status()
        j = r.json()
        if not j:
            break
        names += [x['name'] for x in j]
        page += 1
    pkgs = ['com.roidnet.' + n for n in names if n != 'skills']
limit = int(os.environ.get('AUDIT_LIMIT', '0'))
if limit:
    pkgs = pkgs[:limit]
print('candidates', len(pkgs), flush=True)


def probe(pkg):
    try:
        e = s.post(f'{B}/{pkg}/edits', json={}, timeout=60)
        if e.status_code != 200:
            return None
        eid = e.json()['id']
        out = []
        lst = s.get(f'{B}/{pkg}/edits/{eid}/listings', timeout=60)
        if lst.status_code == 200:
            for l in lst.json().get('listings', []):
                lang = l['language']
                im = s.get(f'{B}/{pkg}/edits/{eid}/listings/{lang}/featureGraphic',
                           timeout=60)
                urls = ([i['url'] for i in im.json().get('images', [])]
                        if im.status_code == 200 else [])
                out.append({'lang': lang, 'title': l.get('title', ''),
                            'short': l.get('shortDescription', ''), 'fg': urls})
        s.delete(f'{B}/{pkg}/edits/{eid}', timeout=60)
        return {'pkg': pkg, 'listings': out}
    except Exception as ex:                                    # noqa: BLE001
        return {'pkg': pkg, 'error': str(ex)}


rows = []
with cf.ThreadPoolExecutor(max_workers=8) as ex:
    for i, res in enumerate(ex.map(probe, pkgs), 1):
        if res and any(l['title'] for l in res.get('listings', [])):
            rows.append(res)
            print('APP %s %s' % (res['pkg'], ' | '.join(
                '%s:%s' % (l['lang'], l['title']) for l in res['listings'])),
                flush=True)
        if i % 100 == 0:
            print('...%d/%d, %d with a listing' % (i, len(pkgs), len(rows)),
                  flush=True)

rows.sort(key=lambda r: r['pkg'])
with open('play_audit.json', 'w') as f:
    json.dump(rows, f, ensure_ascii=False, indent=1)
print('AUDIT DONE %d apps with a listing' % len(rows))
for r in rows:
    for l in r['listings']:
        print('ROW %s\t%s\t%s\t%s' % (r['pkg'], l['lang'], l['title'],
                                      l['fg'][0] if l['fg'] else 'NO-FEATURE-GRAPHIC'))
