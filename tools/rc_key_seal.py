#!/usr/bin/env python3
"""Fetch one exam app's RevenueCat iOS public SDK key (appl_) via API v2
and print it only as a GitHub-secrets sealed-box ciphertext (safe in logs).
Caller PUTs ciphertext as repo secret RC_IOS_KEY. Muhammad 2026-12-22:
realestateprep iOS build failed RC_IOS_KEY empty; keys are per-app."""
import os, sys, base64, requests
from nacl import encoding, public

SLUG = os.environ['SLUG']
BUNDLE = 'com.roidnet.' + SLUG
assert SLUG in ('asvabprep', 'ielts', 'nclexrn', 'realestateprep', 'satprep', 'pmpprep')
h = {'Authorization': 'Bearer ' + os.environ['REVENUECAT_DEV_KEY']}
base = 'https://api.revenuecat.com/v2'
r = requests.get(base + '/projects', headers=h, params={'limit': 100}, timeout=60)
print('projects ->', r.status_code)
assert r.status_code == 200
found = None
for proj in r.json().get('items', []):
    pid = proj['id']
    r = requests.get(f'{base}/projects/{pid}/apps', headers=h,
                     params={'limit': 100}, timeout=60)
    if r.status_code != 200:
        continue
    for a in r.json().get('items', []):
        ident = (a.get('app_store') or {}).get('bundle_id') or ''
        if ident == BUNDLE:
            found = (pid, a['id'], proj.get('name'))
            break
    if found:
        break
assert found, 'no RC app_store app for ' + BUNDLE
pid, app_id, name = found
print('RC project', name, pid, 'app', app_id)
r = requests.get(f'{base}/projects/{pid}/apps/{app_id}/public_api_keys',
                 headers=h, timeout=60)
print('public_api_keys ->', r.status_code)
assert r.status_code == 200, r.text[:500]
items = r.json().get('items', [])
print('key items', len(items), [sorted(i.keys()) for i in items[:1]])
key = None
for i in items:
    v = i.get('key') or i.get('public_api_key') or i.get('api_key') or ''
    if v.startswith('appl_'):
        key = v
        break
assert key, 'no appl_ key in items'
print('appl_ key found, len', len(key))
pub = public.PublicKey(os.environ['GH_PUBLIC_KEY'], encoding.Base64Encoder())
sealed = public.SealedBox(pub).encrypt(key.encode())
print('SEALED_RC_IOS_KEY', SLUG, base64.b64encode(sealed).decode())
