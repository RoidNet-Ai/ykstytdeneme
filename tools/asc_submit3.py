#!/usr/bin/env python3
"""Inspect / submit three Apple apps for review (Muhammad completed his
manual App Privacy / medical-device steps 2026-12-21 14:46 and standing
order is send ready versions immediately, automatic release after approval; releaseType is never MANUAL (rule of 2026-12-21).
Apps guarded to exact bundle IDs. Combined submission: version + IAP
versions + subscription versions + subscription group versions that are
not APPROVED. Prints ASC errors verbatim. No certificates touched."""
import os, sys, time, json, hashlib
import jwt, requests

MODE = os.environ.get('MODE', 'inspect')
API = 'https://api.appstoreconnect.apple.com'
APPS = ['com.roidnet.smallbusinessdeductions',
        'com.roidnet.sleepresetcoach',
        'com.roidnet.anxietytoolkit']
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
    print(method, path, '->', r.status_code)
    if r.status_code >= 300:
        print(json.dumps(d)[:4000])
    return r.status_code, d

def getall(path, **params):
    out, url, first = [], path, True
    while url:
        if first:
            _, d = call('GET', url, **params); first = False
        else:
            d = requests.get(url, headers={'Authorization': 'Bearer ' + token()},
                             timeout=60).json()
        out += d.get('data', []) if isinstance(d.get('data'), list) else []
        url = (d.get('links') or {}).get('next')
    return out

def rel_item(sub_id, kind, rid):
    body = {'data': {'type': 'reviewSubmissionItems',
                     'relationships': {
                         'reviewSubmission': {'data': {'type': 'reviewSubmissions', 'id': sub_id}},
                         kind: {'data': {'type': kind + 's' if not kind.endswith('Version') else kind + 's', 'id': rid}}}}}
    # relationship type names: appStoreVersions, inAppPurchaseVersions,
    # subscriptionVersions, subscriptionGroupVersions
    return call('POST', '/v1/reviewSubmissionItems', body)

results = {}
for bundle in APPS:
    print('=' * 30, bundle)
    apps = getall('/v1/apps', **{'filter[bundleId]': bundle})
    if len(apps) != 1:
        print('BLOCKER app lookup count', len(apps)); results[bundle] = 'lookup-failed'; continue
    app = apps[0]['id']
    print('APP', app, apps[0]['attributes'].get('name'), apps[0]['attributes'].get('sku'))
    versions = getall(f'/v1/apps/{app}/appStoreVersions',
                      **{'filter[platform]': 'IOS', 'limit': 20})
    ver = None
    for v in versions:
        a = v['attributes']
        print('VERSION', a.get('versionString'), a.get('appStoreState'),
              'releaseType=', a.get('releaseType'), 'copyright=', a.get('copyright'), v['id'])
        if a.get('appStoreState') in EDITABLE and ver is None:
            ver = v
    if ver is None:
        # maybe already waiting for review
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
          'processingState=', ba.get('processingState'), 'expired=', ba.get('expired'))
    # territories (non-fatal)
    st, av = call('GET', f'/v1/apps/{app}/appAvailabilityV2')
    if st < 300:
        avid = (av.get('data') or {}).get('id')
        tas = getall(f'/v2/appAvailabilities/{avid}/territoryAvailabilities', **{'limit': 200})
        avail = [t for t in tas if (t.get('attributes') or {}).get('available')]
        print('TERRITORIES total=', len(tas), 'available=', len(avail),
              'availableInNewTerritories=', ((av.get('data') or {}).get('attributes') or {}).get('availableInNewTerritories'))
    for ai in getall(f'/v1/apps/{app}/appInfos', **{'limit': 10}):
        print('APPINFO', ai['id'], json.dumps(ai['attributes'])[:1500])
    # review notes
    st, rd = call('GET', f"/v1/appStoreVersions/{ver['id']}/appStoreReviewDetail")
    rda = (rd.get('data') or {}).get('attributes') or {}
    print('REVIEW_DETAIL notes_len=', len(rda.get('notes') or ''),
          'contact=', rda.get('contactFirstName'), rda.get('contactEmail'), rda.get('contactPhone'))
    # localizations + screenshots summary
    for loc in getall(f"/v1/appStoreVersions/{ver['id']}/appStoreVersionLocalizations", **{'limit': 50}):
        locale = loc['attributes'].get('locale')
        sets = getall(f"/v1/appStoreVersionLocalizations/{loc['id']}/appScreenshotSets", **{'limit': 50})
        summary = []
        for sset in sets:
            shots = getall(f"/v1/appScreenshotSets/{sset['id']}/appScreenshots", **{'limit': 50})
            complete = sum(1 for s in shots
                           if ((s['attributes'].get('assetDeliveryState') or {}).get('state') == 'COMPLETE'))
            for s in shots:
                ads = s['attributes'].get('assetDeliveryState') or {}
                if ads.get('state') != 'COMPLETE':
                    print(' SHOT_NOT_COMPLETE', locale, sset['attributes'].get('screenshotDisplayType'),
                          s['id'], json.dumps(ads)[:800], s['attributes'].get('fileName'),
                          s['attributes'].get('fileSize'))
            summary.append(f"{sset['attributes'].get('screenshotDisplayType')}:{complete}/{len(shots)}")
            # Stuck-processing screenshot repair (2026-12-21): sleepresetcoach
            # en-US APP_IPHONE_61 01.png sat UPLOAD_COMPLETE and blocked the
            # version add (ASSET_IN_POST_PROCESSING). Delete the stuck asset,
            # re-upload the same designed image from its public repo, restore
            # order, wait for COMPLETE. Guarded to this exact bundle/locale/set.
            if (MODE == 'submit' and bundle == 'com.roidnet.sleepresetcoach'
                    and locale == 'en-US'
                    and sset['attributes'].get('screenshotDisplayType') == 'APP_IPHONE_61'):
                for s in list(shots):
                    ads = s['attributes'].get('assetDeliveryState') or {}
                    if ads.get('state') == 'COMPLETE':
                        continue
                    fname = s['attributes'].get('fileName') or '01.png'
                    url = ('https://raw.githubusercontent.com/RoidNet-Ai/sleepresetcoach'
                           '/main/fastlane/screenshots/en-US/designed-1179x2556/' + fname)
                    img = requests.get(url, timeout=120).content
                    print('SHOTFIX download', url, len(img))
                    order = [x['id'] for x in shots]
                    st, _ = call('DELETE', f"/v1/appScreenshots/{s['id']}")
                    print('SHOTFIX delete stuck', s['id'], st)
                    st, d = call('POST', '/v1/appScreenshots', {'data': {
                        'type': 'appScreenshots',
                        'attributes': {'fileName': fname, 'fileSize': len(img)},
                        'relationships': {'appScreenshotSet': {'data': {
                            'type': 'appScreenshotSets', 'id': sset['id']}}}}})
                    if st >= 300:
                        print('SHOTFIX create failed'); continue
                    nid = d['data']['id']
                    for op in d['data']['attributes'].get('uploadOperations') or []:
                        hdrs = {h['name']: h['value'] for h in op.get('requestHeaders') or []}
                        chunk = img[op['offset']:op['offset'] + op['length']]
                        r = requests.request(op['method'], op['url'], headers=hdrs,
                                             data=chunk, timeout=300)
                        print('SHOTFIX upload part', op['offset'], op['length'], r.status_code)
                    st, d = call('PATCH', f'/v1/appScreenshots/{nid}', {'data': {
                        'type': 'appScreenshots', 'id': nid,
                        'attributes': {'uploaded': True,
                                       'sourceFileChecksum': hashlib.md5(img).hexdigest()}}})
                    print('SHOTFIX commit', nid, st)
                    new_order = [nid if x == s['id'] else x for x in order]
                    st, _ = call('PATCH', f"/v1/appScreenshotSets/{sset['id']}/relationships/appScreenshots",
                                 {'data': [{'type': 'appScreenshots', 'id': x} for x in new_order]})
                    print('SHOTFIX reorder', st, new_order)
                    for i in range(24):
                        time.sleep(15)
                        st, d = call('GET', f'/v1/appScreenshots/{nid}')
                        state = ((d.get('data') or {}).get('attributes') or {}).get(
                            'assetDeliveryState', {}).get('state')
                        print('SHOTFIX poll', i, state)
                        if state == 'COMPLETE':
                            break
        print('LOC', locale, 'desc_len=', len(loc['attributes'].get('description') or ''),
              'shots=', summary)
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
            print('SUB', pid, sub['attributes'].get('state'))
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
            print(' DRAFT_ITEMS', s['id'],
                  [(i['type'], i['id']) for i in (d.get('included') or [])],
                  'itemcount=', len(d.get('data') or []))
    print('ITEMS_TO_SUBMIT', items)
    if MODE != 'submit':
        results[bundle] = 'inspected'; continue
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
    existing = getall(f'/v1/reviewSubmissions/{sub_id}/items', **{'limit': 50})
    print('EXISTING_ITEMS', [(i['id'], (i.get('relationships') or {}).keys()) for i in existing])
    for kind, rid, label in items:
        st, d = rel_item(sub_id, kind, rid)
        print('ADD_ITEM', kind, label, rid, '->', st, json.dumps(d)[:1200] if st >= 300 else '')
    st, d = call('PATCH', f'/v1/reviewSubmissions/{sub_id}',
                 {'data': {'type': 'reviewSubmissions', 'id': sub_id,
                           'attributes': {'submitted': True}}})
    submit_st = st
    print('SUBMIT_PATCH', bundle, st, json.dumps(d)[:2000])
    # independent read-back
    st, d = call('GET', f'/v1/reviewSubmissions/{sub_id}')
    print('READBACK_SUBMISSION', sub_id, (d.get('data') or {}).get('attributes'))
    st, d = call('GET', f"/v1/appStoreVersions/{ver['id']}")
    print('READBACK_VERSION', (d.get('data') or {}).get('attributes', {}).get('versionString'),
          (d.get('data') or {}).get('attributes', {}).get('appStoreState'),
          (d.get('data') or {}).get('attributes', {}).get('releaseType'))
    results[bundle] = f"submit-patch-{submit_st} sub={sub_id}"

print('RESULTS', json.dumps(results))
