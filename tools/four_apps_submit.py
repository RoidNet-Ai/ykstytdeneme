#!/usr/bin/env python3
"""Inspect / submit mileagetracker on Apple (Muhammad explicit order, upload approved 2026-12-21, App Privacy done). External tooling in ykstytdeneme; mileagetracker repo fleet guard untouched.
Guarded to exact bundle IDs. Combined submission: version + IAP versions +
subscription versions + subscription group versions not APPROVED.
Release type forced AFTER_APPROVAL (Muhammad 2026-12-21, never MANUAL).
Submit gates: SLUGS filter, build VALID attached, notes filled, territories
175, every locale has an iPhone screenshot set with >= MIN_SHOTS COMPLETE.
Inspect also prints Play products and RevenueCat products for matching.
No certificates touched, no allowProvisioningUpdates anywhere."""
import os, sys, time, json, re
import jwt, requests

MODE = os.environ.get('MODE', 'inspect')
MIN_SHOTS = int(os.environ.get('MIN_SHOTS', '10'))
SLUGS = [s.strip() for s in os.environ.get('SLUGS', 'mileagetracker').split(',') if s.strip()]
API = 'https://api.appstoreconnect.apple.com'
ALL = ['giftplanner','coparenting','citation','kneerehab']
APPS = ['com.roidnet.' + s for s in (SLUGS or ALL)]
assert all(b in ['com.roidnet.' + s for s in ALL] for b in APPS), APPS
EDITABLE = {'PREPARE_FOR_SUBMISSION', 'DEVELOPER_REJECTED', 'REJECTED',
            'METADATA_REJECTED', 'INVALID_BINARY', 'WAITING_FOR_EXPORT_COMPLIANCE'}

def token():
    now = int(time.time())
    return jwt.encode({'iss': os.environ['ASC_ISSUER_ID'], 'iat': now,
                       'exp': now + 900, 'aud': 'appstoreconnect-v1'},
                      os.environ['ASC_KEY_P8'], algorithm='ES256',
                      headers={'kid': os.environ['ASC_KEY_ID'], 'typ': 'JWT'})

def call(method, path, body=None, **params):
    h = {'Authorization': 'Bearer ' + token()}
    if body is not None:
        h['Content-Type'] = 'application/json'
    r = requests.request(method, API + path, headers=h, params=params,
                         json=body, timeout=60)
    try:
        d = r.json() if r.content else {}
    except Exception:
        d = {'raw': r.text[:500]}
    if r.status_code == 429:
        print('RATE_LIMITED 429 hard stop', path); sys.exit(3)
    if r.status_code >= 300:
        print(method, path, '->', r.status_code, json.dumps(d)[:3000])
    return r.status_code, d

def getall(path, **params):
    out, url, first = [], path, True
    while url:
        if first:
            _, d = call('GET', url, **params); first = False
        else:
            r = requests.get(url, headers={'Authorization': 'Bearer ' + token()}, timeout=60)
            if r.status_code == 429:
                print('RATE_LIMITED 429 hard stop'); sys.exit(3)
            d = r.json()
        out += d.get('data', []) if isinstance(d.get('data'), list) else []
        url = (d.get('links') or {}).get('next')
    return out

def rel_item(sub_id, kind, rid):
    body = {'data': {'type': 'reviewSubmissionItems',
                     'relationships': {
                         'reviewSubmission': {'data': {'type': 'reviewSubmissions', 'id': sub_id}},
                         kind: {'data': {'type': kind + 's', 'id': rid}}}}}
    return call('POST', '/v1/reviewSubmissionItems', body)

def play_products(pkg):
    raw = os.environ.get('PLAY_SA_JSON') or ''
    if not raw:
        print('PLAY skipped: PLAY_SA_JSON empty'); return
    try:
        from google.oauth2 import service_account
        from google.auth.transport.requests import Request
        info = json.loads(raw)
        creds = service_account.Credentials.from_service_account_info(
            info, scopes=['https://www.googleapis.com/auth/androidpublisher'])
        creds.refresh(Request())
        h = {'Authorization': 'Bearer ' + creds.token}
        base = 'https://androidpublisher.googleapis.com/androidpublisher/v3/applications'
        for kind in ('subscriptions', 'oneTimeProducts'):
            r = requests.get(f'{base}/{pkg}/{kind}', headers=h,
                             params={'pageSize': 100}, timeout=60)
            print('PLAY', pkg, kind, '->', r.status_code)
            if r.status_code < 300:
                for it in r.json().get(kind, []):
                    pid = it.get('productId')
                    states = []
                    for bp in it.get('basePlans', []) or []:
                        states.append((bp.get('basePlanId'), bp.get('state')))
                    for po in it.get('purchaseOptions', []) or []:
                        states.append((po.get('purchaseOptionId'), po.get('state')))
                    print(' PLAY_PRODUCT', pid, states)
                    for bp in it.get('basePlans', []) or []:
                        for rc in bp.get('regionalConfigs', []) or []:
                            if rc.get('regionCode') == 'US':
                                print('  PLAY_US_PRICE', pid, bp.get('basePlanId'), rc.get('price'))
                    for po in it.get('purchaseOptions', []) or []:
                        for rc in po.get('regionalPricingAndAvailabilityConfigs', []) or []:
                            if rc.get('regionCode') == 'US':
                                print('  PLAY_US_PRICE', pid, po.get('purchaseOptionId'), rc.get('price'))
            else:
                print(r.text[:800])
    except Exception as e:
        print('PLAY error', type(e).__name__, str(e)[:500])

_rc_cache = {}
def rc_products(bundle):
    key = os.environ.get('REVENUECAT_DEV_KEY') or ''
    if not key:
        print('RC skipped: REVENUECAT_DEV_KEY empty'); return
    h = {'Authorization': 'Bearer ' + key}
    try:
        if 'projects' not in _rc_cache:
            r = requests.get('https://api.revenuecat.com/v2/projects',
                             headers=h, params={'limit': 100}, timeout=60)
            print('RC projects ->', r.status_code)
            _rc_cache['projects'] = r.json().get('items', []) if r.status_code < 300 else []
        for proj in _rc_cache['projects']:
            pid = proj['id']
            if pid not in _rc_cache:
                r = requests.get(f'https://api.revenuecat.com/v2/projects/{pid}/apps',
                                 headers=h, params={'limit': 100}, timeout=60)
                _rc_cache[pid] = r.json().get('items', []) if r.status_code < 300 else []
            match = False
            for a in _rc_cache[pid]:
                ident = ((a.get('app_store') or {}).get('bundle_id') or
                         (a.get('play_store') or {}).get('package_name') or '')
                if ident == bundle:
                    match = True
                    print('RC_APP', proj.get('name'), pid, a.get('type'), ident,
                          'asc_key=', (a.get('app_store') or {}).get('app_store_connect_api_key_configured'),
                          'play_sa=', (a.get('play_store') or {}).get('play_service_account_credentials_configured'))
            if match:
                r = requests.get(f'https://api.revenuecat.com/v2/projects/{pid}/products',
                                 headers=h, params={'limit': 100}, timeout=60)
                print('RC products ->', r.status_code)
                if r.status_code < 300:
                    for p in r.json().get('items', []):
                        print(' RC_PRODUCT', p.get('store_identifier'), p.get('type'),
                              'app_id=', p.get('app_id'))
                r = requests.get(f'https://api.revenuecat.com/v2/projects/{pid}/entitlements',
                                 headers=h, params={'limit': 100}, timeout=60)
                if r.status_code < 300:
                    for e in r.json().get('items', []):
                        print(' RC_ENTITLEMENT', e.get('lookup_key'), e.get('display_name'))
                return
        print('RC no project app matches', bundle)
    except Exception as e:
        print('RC error', type(e).__name__, str(e)[:500])

results = {}
for bundle in APPS:
    slug = bundle.split('.')[-1]
    print('=' * 30, bundle, flush=True)
    apps = getall('/v1/apps', **{'filter[bundleId]': bundle})
    if len(apps) != 1:
        print('BLOCKER app lookup count', len(apps)); results[bundle] = 'lookup-failed'; continue
    app = apps[0]['id']
    print('APP', app, apps[0]['attributes'].get('name'), apps[0]['attributes'].get('sku'),
          'primaryLocale=', apps[0]['attributes'].get('primaryLocale'))
    versions = getall(f'/v1/apps/{app}/appStoreVersions',
                      **{'filter[platform]': 'IOS', 'limit': 20})
    ver = None
    for v in versions:
        a = v['attributes']
        print('VERSION', a.get('versionString'), a.get('appStoreState'),
              'releaseType=', a.get('releaseType'), 'copyright=', a.get('copyright'), v['id'])
        if a.get('appStoreState') in EDITABLE and ver is None:
            ver = v
    builds = getall(f'/v1/apps/{app}/builds', **{'limit': 20, 'sort': '-uploadedDate'})
    for b in builds:
        ba = b['attributes']
        print('BUILD_LIST', ba.get('version'), ba.get('processingState'),
              'expired=', ba.get('expired'), 'uploaded=', ba.get('uploadedDate'),
              'enc=', ba.get('usesNonExemptEncryption'), b['id'])
    if ver is None:
        waiting = [v for v in versions if v['attributes'].get('appStoreState')
                   in ('WAITING_FOR_REVIEW', 'IN_REVIEW', 'PENDING_DEVELOPER_RELEASE', 'READY_FOR_SALE')]
        print('NO_EDITABLE_VERSION waiting=', [(v['attributes'].get('versionString'),
              v['attributes'].get('appStoreState')) for v in waiting])
        results[bundle] = 'no-editable-version'; continue
    va = ver['attributes']
    print('TARGET', va.get('versionString'), va.get('appStoreState'), ver['id'])
    st, bd = call('GET', f"/v1/appStoreVersions/{ver['id']}/build")
    bdata = bd.get('data') or {}
    ba = bdata.get('attributes') or {}
    print('BUILD attached id=', bdata.get('id'), 'version=', ba.get('version'),
          'processingState=', ba.get('processingState'), 'expired=', ba.get('expired'),
          'enc=', ba.get('usesNonExemptEncryption'))
    terr_ok = False
    st, av = call('GET', f'/v1/apps/{app}/appAvailabilityV2')
    if st < 300:
        avid = (av.get('data') or {}).get('id')
        tas = getall(f'/v2/appAvailabilities/{avid}/territoryAvailabilities', **{'limit': 200})
        avail = [t for t in tas if (t.get('attributes') or {}).get('available')]
        terr_ok = len(avail) >= 175
        print('TERRITORIES total=', len(tas), 'available=', len(avail))
    if MODE == 'submit':
        stp, ps = call('GET', f'/v1/apps/{app}/appPriceSchedule')
        sched_id = ((ps.get('data') or {}).get('id')) if stp < 300 else None
        print('PRICE_SCHEDULE get ->', stp, sched_id)
        manual = []
        if sched_id:
            manual = getall(f'/v1/appPriceSchedules/{sched_id}/manualPrices', **{'limit': 50})
            print('PRICE_MANUAL existing=', [(m['id'], (m.get('attributes') or {}).get('startDate')) for m in manual])
        if not manual:
            pps = getall(f'/v1/apps/{app}/appPricePoints', **{'filter[territory]': 'USA', 'limit': 200})
            free = [x for x in pps if str((x.get('attributes') or {}).get('customerPrice')) in ('0', '0.0', '0.00')]
            print('PRICE_POINTS usa=', len(pps), 'free=', [x['id'] for x in free])
            if free:
                body = {'data': {'type': 'appPriceSchedules', 'relationships': {
                            'app': {'data': {'type': 'apps', 'id': app}},
                            'baseTerritory': {'data': {'type': 'territories', 'id': 'USA'}},
                            'manualPrices': {'data': [{'type': 'appPrices', 'id': '${price1}'}]}}},
                        'included': [{'type': 'appPrices', 'id': '${price1}',
                                      'attributes': {'startDate': None},
                                      'relationships': {'appPricePoint': {'data': {'type': 'appPricePoints', 'id': free[0]['id']}}}}]}
                stp, ps = call('POST', '/v1/appPriceSchedules', body)
                print('PRICE_SCHEDULE create ->', stp, str(ps)[:400])
            stp, ps = call('GET', f'/v1/apps/{app}/appPriceSchedule')
            sched_id = ((ps.get('data') or {}).get('id')) if stp < 300 else None
            manual = getall(f'/v1/appPriceSchedules/{sched_id}/manualPrices', **{'limit': 50}) if sched_id else []
            print('PRICE_READBACK schedule=', sched_id, 'manual=', [m['id'] for m in manual])
    if MODE == 'submit':
        for info in getall(f'/v1/apps/{app}/appInfos', **{'limit': 10}):
            print('APPINFO', info['id'], info['attributes'].get('appStoreState'))
            for iloc in getall(f"/v1/appInfos/{info['id']}/appInfoLocalizations", **{'limit': 50}):
                ia = iloc['attributes']
                print(' APPINFOLOC', ia.get('locale'), 'privacyPolicyUrl=', ia.get('privacyPolicyUrl'), iloc['id'])
                if not ia.get('privacyPolicyUrl'):
                    stp, _ = call('PATCH', f"/v1/appInfoLocalizations/{iloc['id']}",
                                  {'data': {'type': 'appInfoLocalizations', 'id': iloc['id'],
                                            'attributes': {'privacyPolicyUrl': 'https://roidnet.com/links/app-privacy.html'}}})
                    print('  PRIVACY_URL_PATCH', ia.get('locale'), '->', stp)
                    strb, rb = call('GET', f"/v1/appInfoLocalizations/{iloc['id']}")
                    print('  PRIVACY_URL_READBACK', ia.get('locale'),
                          ((rb.get('data') or {}).get('attributes') or {}).get('privacyPolicyUrl'))
    st, rd = call('GET', f"/v1/appStoreVersions/{ver['id']}/appStoreReviewDetail")
    rda = (rd.get('data') or {}).get('attributes') or {}
    notes_len = len(rda.get('notes') or '')
    if MODE == 'submit' and 'App Tracking Transparency' in (rda.get('notes') or ''):
        fixed = re.sub(r'Google AdMob with UMP\s+consent and App Tracking Transparency \(personalized ads only with\s+consent; otherwise non-personalized\)',
                       'Google AdMob with UMP consent; ads are non-personalized and the app does not track users',
                       rda['notes'])
        print('NOTES_ATT_FIX changed=', fixed != rda['notes'])
        if fixed != rda['notes']:
            rd_id = (rd.get('data') or {}).get('id')
            stn, _ = call('PATCH', f'/v1/appStoreReviewDetails/{rd_id}',
                          {'data': {'type': 'appStoreReviewDetails', 'id': rd_id,
                                    'attributes': {'notes': fixed}}})
            print('NOTES_ATT_FIX patch ->', stn)
            stn, rd2 = call('GET', f"/v1/appStoreVersions/{ver['id']}/appStoreReviewDetail")
            notes2 = ((rd2.get('data') or {}).get('attributes') or {}).get('notes') or ''
            print('NOTES_READBACK len=', len(notes2), 'att_mentioned=', 'App Tracking Transparency' in notes2)
            notes_len = len(notes2)
    print('REVIEW_DETAIL notes_len=', notes_len,
          'contact=', rda.get('contactFirstName'), rda.get('contactEmail'), rda.get('contactPhone'),
          'demoRequired=', rda.get('demoAccountRequired'))
    locs = getall(f"/v1/appStoreVersions/{ver['id']}/appStoreVersionLocalizations", **{'limit': 50})
    shots_ok = bool(locs)
    for loc in locs:
        locale = loc['attributes'].get('locale')
        sets = getall(f"/v1/appStoreVersionLocalizations/{loc['id']}/appScreenshotSets", **{'limit': 50})
        summary = []
        iphone_best = 0
        ipad_best = 0
        for sset in sets:
            shots = getall(f"/v1/appScreenshotSets/{sset['id']}/appScreenshots", **{'limit': 50})
            complete = sum(1 for s in shots
                           if ((s['attributes'].get('assetDeliveryState') or {}).get('state') == 'COMPLETE'))
            dtype = sset['attributes'].get('screenshotDisplayType')
            summary.append(f"{dtype}:{complete}/{len(shots)}")
            if dtype and 'IPHONE' in dtype:
                iphone_best = max(iphone_best, complete)
            if dtype and 'IPAD' in dtype:
                ipad_best = max(ipad_best, complete)
        if iphone_best < MIN_SHOTS or ipad_best < MIN_SHOTS:
            shots_ok = False
        print('LOC', locale, 'name=', loc['attributes'].get('name') if 'name' in loc['attributes'] else '',
              'desc_len=', len(loc['attributes'].get('description') or ''),
              'kw_len=', len(loc['attributes'].get('keywords') or ''),
              'shots=', summary, 'iphone_best=', iphone_best, 'ipad_best=', ipad_best)
    # creative placements (header/search) per localization + asset library
    for loc in locs:
        pls = getall(f"/v1/appStoreVersionLocalizations/{loc['id']}/placements", **{'limit': 50})
        print('PLACEMENTS', loc['attributes'].get('locale'),
              sorted({(p.get('attributes') or {}).get('placementType') for p in pls}),
              'count=', len(pls))
    st, d = call('GET', f'/v1/apps/{app}/assetLibrary')
    lid = (d.get('data') or {}).get('id')
    if lid:
        assets = getall(f'/v1/appAssetLibraries/{lid}/images', **{'limit': 200})
        creative = [a for a in assets if (a.get('attributes') or {}).get('category') == 'CREATIVE_ASSETS']
        print('ASSET_LIBRARY total=', len(assets), 'creative=', len(creative),
              sorted({f"{(a.get('attributes') or {}).get('width')}x{(a.get('attributes') or {}).get('height')}:{(a.get('attributes') or {}).get('state')}" for a in creative}))
    items = [('appStoreVersion', ver['id'], va.get('versionString'))]
    for iap in getall(f'/v1/apps/{app}/inAppPurchasesV2', **{'limit': 50}):
        pid = iap['attributes']['productId']
        print('IAP', pid, iap['attributes'].get('state'))
        for iv in getall(f"/v2/inAppPurchases/{iap['id']}/versions", **{'limit': 50}):
            print(' IAPVERSION', iv['id'], iv['attributes'].get('state'), iv['attributes'].get('version'))
            if iv['attributes'].get('state') not in ('APPROVED', 'REJECTED'):
                items.append(('inAppPurchaseVersion', iv['id'], pid))
    for g in getall(f'/v1/apps/{app}/subscriptionGroups', **{'limit': 50}):
        for gv in getall(f"/v1/subscriptionGroups/{g['id']}/versions", **{'limit': 50}):
            print('GROUPVERSION', gv['id'], gv['attributes'].get('state'), gv['attributes'].get('version'))
            if gv['attributes'].get('state') not in ('APPROVED', 'REJECTED'):
                items.append(('subscriptionGroupVersion', gv['id'], 'group'))
        for sub in getall(f"/v1/subscriptionGroups/{g['id']}/subscriptions", **{'limit': 50}):
            pid = sub['attributes']['productId']
            stp, pd_ = call('GET', f"/v1/subscriptions/{sub['id']}/prices",
                            include='subscriptionPricePoint,territory',
                            **{'filter[territory]': 'USA', 'limit': 5})
            for inc in pd_.get('included') or []:
                if inc['type'] == 'subscriptionPricePoints':
                    print(' APPLE_US_PRICE', pid, inc['attributes'].get('customerPrice'),
                          inc['attributes'].get('proceeds'))
            print('SUB', pid, sub['attributes'].get('state'),
                  'period=', sub['attributes'].get('subscriptionPeriod'))
            for sv in getall(f"/v1/subscriptions/{sub['id']}/versions", **{'limit': 50}):
                print(' SUBVERSION', sv['id'], sv['attributes'].get('state'), sv['attributes'].get('version'))
                if sv['attributes'].get('state') not in ('APPROVED', 'REJECTED'):
                    items.append(('subscriptionVersion', sv['id'], pid))
    draft_items = {}
    subs = getall(f'/v1/apps/{app}/reviewSubmissions',
                  **{'filter[platform]': 'IOS', 'limit': 20})
    for s in subs:
        print('REVIEW_SUBMISSION', s['id'], s['attributes'].get('state'),
              'submittedDate=', s['attributes'].get('submittedDate'))
        if s['attributes'].get('state') == 'READY_FOR_REVIEW':
            st, d = call('GET', f"/v1/reviewSubmissions/{s['id']}/items",
                         **{'limit': 50,
                            'include': 'appStoreVersion,inAppPurchaseVersion,subscriptionVersion,subscriptionGroupVersion'})
            draft_items[s['id']] = [(i['type'], i['id']) for i in (d.get('included') or [])]
            print(' DRAFT_ITEMS', s['id'], draft_items[s['id']],
                  'itemcount=', len(d.get('data') or []))
    print('ITEMS_TO_SUBMIT', items)
    print('GATES build_valid=', ba.get('processingState') == 'VALID' and not ba.get('expired'),
          'notes_ok=', notes_len > 400, 'terr_ok=', terr_ok, 'shots_ok=', shots_ok,
          'min_shots=', MIN_SHOTS)
    if MODE == 'inspect':
        play_products(bundle)
        rc_products(bundle)
        results[bundle] = 'inspected'; continue
    # submit gates
    blockers = []
    if ba.get('processingState') != 'VALID' or ba.get('expired'):
        blockers.append('build-not-valid-attached')
    if notes_len <= 400:
        blockers.append('notes-short')
    if not terr_ok:
        blockers.append('territories-under-175')
    if not shots_ok:
        blockers.append(f'iphone-or-ipad-shots-under-{MIN_SHOTS}-complete')
    if va.get('versionString') != '1.1.0':
        blockers.append(f"version-not-1.1.0:{va.get('versionString')}")
    if not str(ba.get('version') or '').isdigit() or int(ba.get('version')) < 2:
        blockers.append(f"build-under-2:{ba.get('version')}")
    if len(locs) != 2:
        blockers.append(f'locales-not-2:{len(locs)}')
    if len(items) < 2:
        blockers.append(f'items-too-few:{items}')
    if blockers:
        print('SUBMIT_BLOCKED', slug, blockers)
        results[bundle] = 'blocked:' + ','.join(blockers); continue
    if va.get('releaseType') != 'AFTER_APPROVAL':
        print('FIX releaseType -> AFTER_APPROVAL (was', va.get('releaseType'), ')')
        st, _ = call('PATCH', f"/v1/appStoreVersions/{ver['id']}",
                     {'data': {'type': 'appStoreVersions', 'id': ver['id'],
                               'attributes': {'releaseType': 'AFTER_APPROVAL'}}})
        if st >= 300:
            results[bundle] = 'releaseType-patch-failed'; continue
    drafts = [s for s in subs if s['attributes'].get('state') == 'READY_FOR_REVIEW']
    draft = max(drafts, key=lambda s: len(draft_items.get(s['id'], [])), default=None)
    for s in drafts:
        if draft and s['id'] != draft['id'] and not draft_items.get(s['id']):
            st, _ = call('DELETE', f"/v1/reviewSubmissions/{s['id']}")
            print('DELETE_EMPTY_DRAFT', s['id'], st)
    if draft:
        sub_id = draft['id']; print('REUSE_DRAFT', sub_id)
    else:
        st, d = call('POST', '/v1/reviewSubmissions',
                     {'data': {'type': 'reviewSubmissions',
                               'attributes': {'platform': 'IOS'},
                               'relationships': {'app': {'data': {'type': 'apps', 'id': app}}}}})
        if st >= 300:
            results[bundle] = 'create-submission-failed'; continue
        sub_id = d['data']['id']; print('CREATED_SUBMISSION', sub_id)
    for kind, rid, label in items:
        st, d = rel_item(sub_id, kind, rid)
        print('ADD_ITEM', kind, label, rid, '->', st, json.dumps(d)[:1200] if st >= 300 else '')
    st, d = call('PATCH', f'/v1/reviewSubmissions/{sub_id}',
                 {'data': {'type': 'reviewSubmissions', 'id': sub_id,
                           'attributes': {'submitted': True}}})
    submit_st = st
    print('SUBMIT_PATCH', bundle, st, json.dumps(d)[:3000])
    st, d = call('GET', f'/v1/reviewSubmissions/{sub_id}')
    print('READBACK_SUBMISSION', sub_id, (d.get('data') or {}).get('attributes'))
    st, d = call('GET', f"/v1/appStoreVersions/{ver['id']}")
    print('READBACK_VERSION', (d.get('data') or {}).get('attributes', {}).get('versionString'),
          (d.get('data') or {}).get('attributes', {}).get('appStoreState'),
          (d.get('data') or {}).get('attributes', {}).get('releaseType'))
    results[bundle] = f"submit-patch-{submit_st} sub={sub_id}"

print('RESULTS', json.dumps(results))
