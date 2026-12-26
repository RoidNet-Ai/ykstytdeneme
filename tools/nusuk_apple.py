#!/usr/bin/env python3
"""nusuk.hajj.omra Apple lane (Muhammad order 2026-12-26 upload both stores).
Guarded to exact bundle. Modes: inspect | prepare | submit.
Release AFTER_APPROVAL only. No certificates touched."""
import os, sys, time, json, hashlib
import jwt, requests

MODE = os.environ.get('MODE', 'inspect')
BUNDLE = 'com.roidnet.nusuk.hajj.omra'
APP_ID_EXPECTED = '6760889643'
IAP_ID = 'com.roidnet.nusuk.hajj.omra.remove_ads_lifetime'
VERSION = os.environ.get('VERSION', '2.0.5')
BUILD = os.environ.get('BUILD', '1057')
API = 'https://api.appstoreconnect.apple.com'
EDITABLE = {'PREPARE_FOR_SUBMISSION','DEVELOPER_REJECTED','REJECTED','METADATA_REJECTED','INVALID_BINARY','WAITING_FOR_EXPORT_COMPLIANCE'}

def token():
    now = int(time.time())
    key = os.environ['ASC_KEY_P8'].strip()
    return jwt.encode({'iss': os.environ['ASC_ISSUER_ID'], 'iat': now, 'exp': now+900,
                       'aud': 'appstoreconnect-v1'}, key, algorithm='ES256',
                      headers={'kid': os.environ['ASC_KEY_ID'], 'typ': 'JWT'})

def call(method, path, body=None, **params):
    h = {'Authorization': 'Bearer ' + token()}
    if body is not None: h['Content-Type'] = 'application/json'
    r = requests.request(method, API + path, headers=h, params=params, json=body, timeout=90)
    try: d = r.json() if r.content else {}
    except Exception: d = {'raw': r.text[:800]}
    if r.status_code == 429:
        print('RATE_LIMITED 429 hard stop', path); sys.exit(3)
    if r.status_code >= 300:
        print(method, path, '->', r.status_code, json.dumps(d)[:2500], flush=True)
    return r.status_code, d

def getall(path, **params):
    out, url, first = [], path, True
    while url:
        if first:
            st, d = call('GET', url, **params); first = False
            if st >= 300: return out
        else:
            r = requests.get(url, headers={'Authorization': 'Bearer ' + token()}, timeout=90)
            if r.status_code == 429: print('RATE_LIMITED'); sys.exit(3)
            d = r.json()
        out += d.get('data', []) if isinstance(d.get('data'), list) else []
        url = (d.get('links') or {}).get('next')
    return out

apps = getall('/v1/apps', **{'filter[bundleId]': BUNDLE, 'limit': 5})
assert len(apps) == 1, apps
app = apps[0]['id']
print('APP', app, apps[0]['attributes'].get('name'), 'sku=', apps[0]['attributes'].get('sku'),
      'primaryLocale=', apps[0]['attributes'].get('primaryLocale'), 'expected_id_match=', app == APP_ID_EXPECTED)
assert app == APP_ID_EXPECTED

for ai in getall(f'/v1/apps/{app}/appInfos', **{'limit': 10, 'include': 'primaryCategory,secondaryCategory,ageRatingDeclaration'}):
    print('APPINFO', ai['id'], json.dumps(ai['attributes'])[:1200], 'rels=', json.dumps(ai.get('relationships'))[:800])

versions = getall(f'/v1/apps/{app}/appStoreVersions', **{'filter[platform]': 'IOS', 'limit': 20})
ver = None
for v in versions:
    a = v['attributes']
    print('VERSION', a.get('versionString'), a.get('appStoreState'), 'releaseType=', a.get('releaseType'),
          'copyright=', a.get('copyright'), 'created=', a.get('createdDate'), v['id'])
    if a.get('versionString') == VERSION: ver = v
builds = getall(f'/v1/apps/{app}/builds', **{'limit': 25, 'sort': '-uploadedDate', 'include': 'preReleaseVersion'})
for b in builds:
    ba = b['attributes']
    print('BUILD', ba.get('version'), ba.get('processingState'), 'expired=', ba.get('expired'),
          'uploaded=', ba.get('uploadedDate'), 'enc=', ba.get('usesNonExemptEncryption'), b['id'])

st, av = call('GET', f'/v1/apps/{app}/appAvailabilityV2')
terr_avail = 0; terr_total = 0
if st < 300 and (av.get('data') or {}).get('id'):
    avid = av['data']['id']
    tas = getall(f'/v2/appAvailabilities/{avid}/territoryAvailabilities', **{'limit': 200})
    terr_total = len(tas); terr_avail = sum(1 for t in tas if (t.get('attributes') or {}).get('available'))
    print('TERRITORIES total=', terr_total, 'available=', terr_avail,
          'availableInNew=', (av['data'].get('attributes') or {}).get('availableInNewTerritories'))
else:
    print('TERRITORIES availability GET ->', st)

st, ps = call('GET', f'/v1/apps/{app}/appPriceSchedule')
print('PRICE_SCHEDULE', st, (ps.get('data') or {}).get('id'))

def inspect_version(v, label):
    va = v['attributes']
    print(f'--- {label} {va.get("versionString")} {va.get("appStoreState")} releaseType={va.get("releaseType")} id={v["id"]}')
    st, bd = call('GET', f"/v1/appStoreVersions/{v['id']}/build")
    bdata = bd.get('data') or {}; ba = bdata.get('attributes') or {}
    print(' ATTACHED_BUILD', bdata.get('id'), 'version=', ba.get('version'),
          'state=', ba.get('processingState'), 'expired=', ba.get('expired'), 'uploaded=', ba.get('uploadedDate'))
    st, rd = call('GET', f"/v1/appStoreVersions/{v['id']}/appStoreReviewDetail")
    rda = (rd.get('data') or {}).get('attributes') or {}
    print(' REVIEW_DETAIL id=', (rd.get('data') or {}).get('id'), 'notes_len=', len(rda.get('notes') or ''),
          'contact=', rda.get('contactFirstName'), rda.get('contactLastName'), rda.get('contactEmail'),
          rda.get('contactPhone'), 'demoRequired=', rda.get('demoAccountRequired'))
    if rda.get('notes'): print(' NOTES_HEAD', (rda['notes'][:300]).replace('\n', ' | '))
    locs = getall(f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations", **{'limit': 50})
    for loc in locs:
        la = loc['attributes']; locale = la.get('locale')
        desc = la.get('description') or ''
        sets = getall(f"/v1/appStoreVersionLocalizations/{loc['id']}/appScreenshotSets", **{'limit': 50})
        summary = []
        for sset in sets:
            shots = getall(f"/v1/appScreenshotSets/{sset['id']}/appScreenshots", **{'limit': 50})
            complete = sum(1 for s in shots if ((s['attributes'].get('assetDeliveryState') or {}).get('state') == 'COMPLETE'))
            dims = sorted({f"{s['attributes'].get('imageAsset',{}).get('width')}x{s['attributes'].get('imageAsset',{}).get('height')}" for s in shots})
            summary.append(f"{sset['attributes'].get('screenshotDisplayType')}:{complete}/{len(shots)}{dims}")
        pls = getall(f"/v1/appStoreVersionLocalizations/{loc['id']}/placements", **{'limit': 50})
        print(' LOC', locale, 'desc_len=', len(desc), 'terms_footer=', 'roidnet.com/links/app-terms' in desc,
              'privacy_footer=', 'roidnet.com/links/app-privacy' in desc,
              'keywords_len=', len(la.get('keywords') or ''), 'subtitle=', la.get('subtitle'),
              'supportUrl=', la.get('supportUrl'), 'marketingUrl=', la.get('marketingUrl'),
              'privacyUrl=', la.get('privacyPolicyUrl'), 'whatsNew_len=', len(la.get('whatsNew') or ''),
              'promo_len=', len(la.get('promotionalText') or ''), 'shots=', summary,
              'placements=', sorted({(p.get('attributes') or {}).get('placementType') for p in pls}), 'placement_count=', len(pls))
    return locs

for v in versions:
    if v['attributes'].get('versionString') == VERSION or v['attributes'].get('appStoreState') in ('READY_FOR_SALE',) or v['attributes'].get('appStoreState') in EDITABLE:
        inspect_version(v, 'VER')

st, d = call('GET', f'/v1/apps/{app}/assetLibrary')
lid = (d.get('data') or {}).get('id')
print('ASSET_LIBRARY', st, lid)
if lid:
    assets = getall(f'/v1/appAssetLibraries/{lid}/images', **{'limit': 200})
    creative = [a for a in assets if (a.get('attributes') or {}).get('category') == 'CREATIVE_ASSETS']
    print(' ASSETS total=', len(assets), 'creative=', len(creative),
          sorted({f"{(a.get('attributes') or {}).get('width')}x{(a.get('attributes') or {}).get('height')}:{(a.get('attributes') or {}).get('state')}" for a in creative}))

iap_versions = []
for iap in getall(f'/v1/apps/{app}/inAppPurchasesV2', **{'limit': 50}):
    pid = iap['attributes'].get('productId')
    print('IAP', pid, 'state=', iap['attributes'].get('state'), 'type=', iap['attributes'].get('inAppPurchaseType'),
          'name=', iap['attributes'].get('name'), 'reviewNote_len=', len(iap['attributes'].get('reviewNote') or ''), iap['id'])
    for iv in getall(f"/v2/inAppPurchases/{iap['id']}/versions", **{'limit': 50}):
        print(' IAPVERSION', iv['id'], iv['attributes'].get('state'), 'version=', iv['attributes'].get('version'))
        iap_versions.append((iap, iv))
        st, shot = call('GET', f"/v1/inAppPurchaseVersions/{iv['id']}/appStoreReviewScreenshot")
        sd = shot.get('data') or {}
        print('  IAP_REVIEW_SCREENSHOT', st, sd.get('id'), (sd.get('attributes') or {}).get('fileName'),
              ((sd.get('attributes') or {}).get('assetDeliveryState') or {}).get('state'))
        locs = getall(f"/v1/inAppPurchaseVersions/{iv['id']}/localizations", **{'limit': 50})
        for l in locs:
            print('  IAPLOC', l['attributes'].get('locale'), l['attributes'].get('name'), 'state=', l['attributes'].get('state'))
    st, av2 = call('GET', f"/v1/inAppPurchases/{iap['id']}/inAppPurchaseAvailability")
    print(' IAP_AVAILABILITY', st, json.dumps(av2.get('data'))[:500])
    if st < 300 and (av2.get('data') or {}).get('id'):
        tas = getall(f"/v1/inAppPurchaseAvailabilities/{av2['data']['id']}/availableTerritories", **{'limit': 200})
        print('  IAP_TERRITORIES', len(tas))
    st, pr = call('GET', f"/v1/inAppPurchases/{iap['id']}/iapPriceSchedule")
    print(' IAP_PRICE_SCHEDULE', st, (pr.get('data') or {}).get('id'))
    if st < 300 and (pr.get('data') or {}).get('id'):
        manual = getall(f"/v1/inAppPurchasePriceSchedules/{pr['data']['id']}/manualPrices",
                        **{'limit': 50, 'include': 'inAppPurchasePricePoint,territory'})
        print('  IAP_MANUAL_PRICES', [(m['id'], (m.get('attributes') or {}).get('startDate')) for m in manual])

for s in getall(f'/v1/apps/{app}/reviewSubmissions', **{'filter[platform]': 'IOS', 'limit': 20}):
    print('REVIEW_SUBMISSION', s['id'], s['attributes'].get('state'), 'submitted=', s['attributes'].get('submittedDate'))
    st, d = call('GET', f"/v1/reviewSubmissions/{s['id']}/items",
                 **{'limit': 50, 'include': 'appStoreVersion,inAppPurchaseVersion,subscriptionVersion,subscriptionGroupVersion'})
    print(' ITEMS', [(i['type'], i['id']) for i in (d.get('included') or [])], 'count=', len(d.get('data') or []))

print('INSPECT_DONE mode=', MODE, 'target_version_present=', ver is not None)
