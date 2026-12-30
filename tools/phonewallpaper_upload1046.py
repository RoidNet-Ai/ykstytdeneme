#!/usr/bin/env python3
"""phonewallpaper 2.0.17+1046 store upload (Muhammad order 2026-12-30).
Modes: play | apple-images | apple-submit | apple-state
Play: new icon+feature (en-US/ar + every locale that accepts images),
AAB upload, production completed, notes all locales, validate,
commit changesNotSentForReview=false, independent read-back.
Apple-images: upload header/search creative assets + placements, read-back.
Apple-submit: metadata (whatsNew, copyright, AFTER_APPROVAL, review notes),
combined review submission (version+group+subscriptions), submit, read-back.
"""
import hashlib, json, os, sys, time
import requests

MODE = sys.argv[1]
PKG = 'com.roidnet.phonewallpaper'
VNAME, VCODE = '2.0.17', 1046
NOTE_EN = ("🚀 What's New\n✨ A fresh new app icon\n🔎 Search wallpapers by name\n"
           "🖼️ Smoother browsing and faster previews\n🛠️ Stability and performance fixes\n"
           "⭐ Loving the wallpapers? Your rating helps us grow!")
NOTE_AR = ("🚀 ما الجديد\n✨ أيقونة جديدة للتطبيق\n🔎 ابحث عن الخلفيات بالاسم\n"
           "🖼️ تصفح أسرع ومعاينة أخف\n🛠️ إصلاحات في الثبات والأداء\n"
           "⭐ عجبتك الخلفيات؟ تقييمك يساعدنا نكبر!")
WHATSNEW_EN = "- Fresh new app icon\n- Search wallpapers by name\n- Smoother browsing, faster previews and fixes"
WHATSNEW_AR = "- أيقونة جديدة للتطبيق\n- ابحث عن الخلفيات بالاسم\n- تصفح أسرع ومعاينة أخف وإصلاحات"
REVIEW_NOTES = (
 "Luxury Phone Wallpapers 4K is a wallpaper app in English and Arabic. Browse categories, "
 "search by name, preview a wallpaper full screen or in a phone frame, save it to Photos, "
 "share it, and keep favorites. Audience: anyone who wants an elegant phone wallpaper. "
 "No account or sign-in is needed.\n\n"
 "Free wallpapers open immediately. Premium wallpapers are marked and locked for "
 "non-subscribers. Open Settings > Premium, or tap a premium wallpaper, to see the paywall. "
 "Closing the first paywall shows the real discount offer; closing the discount offer returns "
 "to the app. Restore Purchases is in Settings.\n\n"
 "Subscriptions in the Premium Access group: phonewallpaper.mo monthly USD 1.99, "
 "phonewallpaper.yr yearly USD 14.99, phonewallpaper.mo.discount monthly USD 0.99, and "
 "phonewallpaper.yr.discount yearly USD 9.99. Each unlocks all premium wallpapers and removes "
 "ads while active. RevenueCat verifies entitlement, renewal, expiry and restore. A rewarded "
 "ad can temporarily unlock one selected premium wallpaper; it does not grant Premium.\n\n"
 "Ads: Google AdMob banner, interstitial, app-open, native and rewarded ads may appear for "
 "free users. Ads are non-personalized; the app does not track users and shows no tracking "
 "prompt. Premium removes ads.\n\n"
 "On iOS, Save writes the image to Photos after permission. iOS does not allow apps to set "
 "wallpaper directly, so the app tells the user to choose the saved image in Settings or Photos.\n\n"
 "External services: Cloudflare hosts the wallpaper catalog/images and download/favorite "
 "counters for trending; Firebase Analytics and Crashlytics; Google AdMob; RevenueCat and "
 "Apple In-App Purchase. No regional feature differences. No regulated content and no "
 "protected third-party material; wallpapers are provided by the developer. This is a general "
 "phone-wallpaper app, distinct from the developer's themed wallpaper apps by its broad "
 "categories, Arabic/English interface, search, favorites, trending and premium catalog.")

def play():
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request
    sa = os.environ.get('GOOGLE_PLAY_SERVICE_ACCOUNT_JSON') or os.environ['FIREBASE_SA_JSON']
    open('play-sa.json', 'w').write(sa)
    creds = service_account.Credentials.from_service_account_file(
        'play-sa.json', scopes=['https://www.googleapis.com/auth/androidpublisher'])
    creds.refresh(Request())
    H = {'Authorization': f'Bearer {creds.token}'}
    BASE = f'https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}'
    UP = f'https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/{PKG}'
    def call(m, url, **kw):
        r = requests.request(m, url, headers=H, timeout=900, **kw)
        print(m, url.split(PKG)[-1][:90], r.status_code, flush=True)
        if r.status_code >= 400:
            print(r.text[:1200], flush=True)
        return r
    def new_edit():
        r = call('POST', f'{BASE}/edits', json={}); assert r.status_code < 400
        return r.json()['id']
    def images_state(edit, locales, label):
        out = {}
        for lang in locales:
            for typ in ['icon', 'featureGraphic', 'phoneScreenshots']:
                r = requests.get(f'{BASE}/edits/{edit}/listings/{lang}/{typ}', headers=H, timeout=120)
                n = len(r.json().get('images', [])) if r.status_code < 400 else -1
                out.setdefault(typ, {})[lang] = n
        for typ, d in out.items():
            ok = {k: v for k, v in d.items() if v > 0}
            print(label, typ, 'locales_with', len(ok), 'en-US', d.get('en-US'), 'ar', d.get('ar'))
        return out
    edit = new_edit()
    try:
        listings = call('GET', f'{BASE}/edits/{edit}/listings').json().get('listings', [])
        locales = [l['language'] for l in listings]
        print('LOCALES', len(locales), locales)
        bundles = call('GET', f'{BASE}/edits/{edit}/bundles').json().get('bundles', [])
        codes = [b.get('versionCode') for b in bundles]
        print('BUNDLES max', max(codes) if codes else None)
        images_state(edit, locales, 'BEFORE')
        # images: icon + feature for en-US/ar; other locales get en feature/icon where accepted
        icon = open('assets/phonewallpaper/icon-512.png', 'rb').read()
        feat = {'en-US': open('assets/phonewallpaper/feature-en.png', 'rb').read(),
                'ar': open('assets/phonewallpaper/feature-ar.png', 'rb').read()}
        print('ICON sha256', hashlib.sha256(icon).hexdigest())
        done = []
        for lang in locales:
            fdata = feat.get(lang, feat['en-US'])
            ok = True
            for typ, data in [('icon', icon), ('featureGraphic', fdata)]:
                r = requests.get(f'{BASE}/edits/{edit}/listings/{lang}/{typ}', headers=H, timeout=120)
                if r.status_code >= 400:
                    ok = False; break
                call('DELETE', f'{BASE}/edits/{edit}/listings/{lang}/{typ}')
                up = requests.post(f'{UP}/edits/{edit}/listings/{lang}/{typ}?uploadType=media',
                                   headers={**H, 'Content-Type': 'image/png'}, data=data, timeout=300)
                print('UPLOAD_IMAGE', lang, typ, up.status_code)
                if up.status_code >= 400:
                    print(up.text[:500]); ok = False; break
            if ok:
                done.append(lang)
        print('IMAGE_LOCALES_UPDATED', len(done), done)
        assert 'en-US' in done and 'ar' in done
        # contact details
        det = {'defaultLanguage': 'en-US', 'contactEmail': 'info@roidnet.com',
               'contactPhone': '+905510185488', 'contactWebsite': 'https://roidnet.com'}
        r = call('PUT', f'{BASE}/edits/{edit}/details', json=det)
        print('PUT_DETAILS', r.status_code); assert r.status_code < 400
        # AAB
        if VCODE not in codes:
            data = open('release-assets/app-release.aab', 'rb').read()
            print('AAB bytes', len(data), 'sha256', hashlib.sha256(data).hexdigest())
            up = requests.post(f'{UP}/edits/{edit}/bundles?uploadType=media',
                               headers={**H, 'Content-Type': 'application/octet-stream'},
                               data=data, timeout=900)
            print('UPLOAD_BUNDLE', up.status_code, up.text[:400])
            assert up.status_code < 400 and up.json()['versionCode'] == VCODE
        else:
            print('BUNDLE already uploaded', VCODE)
        assert len(NOTE_EN) <= 500 and len(NOTE_AR) <= 500
        notes = [{'language': lang, 'text': NOTE_AR if lang.startswith('ar') else NOTE_EN}
                 for lang in locales]
        body = {'track': 'production', 'releases': [{
            'name': VNAME, 'versionCodes': [str(VCODE)], 'status': 'completed',
            'releaseNotes': notes}]}
        r = call('PUT', f'{BASE}/edits/{edit}/tracks/production', json=body)
        print('PUT_TRACK', r.status_code, r.text[:400]); assert r.status_code < 400
        r = call('POST', f'{BASE}/edits/{edit}:validate')
        print('VALIDATE', r.status_code, r.text[:800]); assert r.status_code < 400
        r = call('POST', f'{BASE}/edits/{edit}:commit',
                 params={'changesNotSentForReview': 'false'})
        print('COMMIT_SEND', r.status_code, r.text[:800]); assert r.status_code < 400
        edit = None
    finally:
        if edit:
            call('DELETE', f'{BASE}/edits/{edit}')
    # independent read-back
    edit2 = new_edit()
    try:
        listings = call('GET', f'{BASE}/edits/{edit2}/listings').json().get('listings', [])
        locales2 = [l['language'] for l in listings]
        tracks = call('GET', f'{BASE}/edits/{edit2}/tracks').json().get('tracks', [])
        prod = None
        for t in tracks:
            print('READBACK_TRACK', t.get('track'),
                  [(r.get('status'), r.get('versionCodes'), r.get('name'),
                    len(r.get('releaseNotes') or [])) for r in t.get('releases', [])])
            if t.get('track') == 'production':
                prod = t['releases'][0]
        det = call('GET', f'{BASE}/edits/{edit2}/details').json()
        print('READBACK_DETAILS', json.dumps(det, ensure_ascii=False))
        images_state(edit2, locales2, 'READBACK')
        assert prod and prod.get('status') == 'completed' \
            and prod.get('versionCodes') == [str(VCODE)] and prod.get('name') == VNAME, prod
        assert len(prod.get('releaseNotes') or []) == len(locales2)
        print('PLAY_READBACK_ASSERT production completed', VNAME, VCODE,
              'notes', len(prod['releaseNotes']))
    finally:
        call('DELETE', f'{BASE}/edits/{edit2}')
    print('PLAY DONE')

# ---------- Apple ----------
def asc():
    import jwt
    API = 'https://api.appstoreconnect.apple.com'
    kid = os.environ.get('ASC_KEY_ID', 'XNCL6YSP92')
    iss = os.environ.get('ASC_ISSUER_ID', 'b2ce6a35-e81a-49bf-8d70-71266b8ae739')
    def tok():
        now = int(time.time())
        return jwt.encode({'iss': iss, 'iat': now, 'exp': now + 900,
                           'aud': 'appstoreconnect-v1'},
                          os.environ['ASC_KEY_P8'].strip(), algorithm='ES256',
                          headers={'kid': kid, 'typ': 'JWT'})
    def call(m, path, body=None, **params):
        h = {'Authorization': 'Bearer ' + tok()}
        if body is not None:
            h['Content-Type'] = 'application/json'
        r = requests.request(m, API + path, headers=h, params=params,
                             data=None if body is None else json.dumps(body), timeout=300)
        print(m, path.split('?')[0], r.status_code, flush=True)
        if r.status_code >= 300:
            print(r.text[:1600], flush=True)
            raise SystemExit(f'ASC {m} {path} -> {r.status_code}')
        return r.json() if r.content else {}
    def all_(path, **params):
        out, url, first = [], path, True
        while url:
            b = call('GET', url, **params) if first else \
                requests.get(url, headers={'Authorization': 'Bearer ' + tok()}, timeout=300).json()
            first = False
            out += b.get('data', [])
            url = (b.get('links') or {}).get('next')
        return out
    return call, all_

def apple_common():
    call, all_ = asc()
    app = all_('/v1/apps', **{'filter[bundleId]': PKG, 'limit': 5})[0]['id']
    print('APP', app)
    versions = all_(f'/v1/apps/{app}/appStoreVersions',
                    **{'filter[platform]': 'IOS', 'limit': 50})
    target = [v for v in versions if v['attributes'].get('versionString') == VNAME][0]
    print('TARGET', VNAME, target['attributes'].get('appStoreState'),
          target['attributes'].get('releaseType'), target['id'])
    return call, all_, app, target

def apple_images():
    call, all_, app, target = apple_common()
    vid = target['id']
    locs = all_(f'/v1/appStoreVersions/{vid}/appStoreVersionLocalizations', limit=50)
    files = {('en-US', 'PRODUCT_PAGE_HEADER_ASSET'): 'assets/phonewallpaper/header-en.png',
             ('en-US', 'APP_STORE_SEARCH_RESULTS_ASSET'): 'assets/phonewallpaper/search-en.png',
             ('ar-SA', 'PRODUCT_PAGE_HEADER_ASSET'): 'assets/phonewallpaper/header-ar.png',
             ('ar-SA', 'APP_STORE_SEARCH_RESULTS_ASSET'): 'assets/phonewallpaper/search-ar.png'}
    for loc in locs:
        locale = loc['attributes']['locale']
        for ptype in ['PRODUCT_PAGE_HEADER_ASSET', 'APP_STORE_SEARCH_RESULTS_ASSET']:
            path = files.get((locale, ptype))
            if not path:
                continue
            data = open(path, 'rb').read()
            ref = f'pw1046_{os.path.basename(path)}'
            print('CREATIVE', locale, ptype, path, len(data),
                  hashlib.sha256(data).hexdigest())
            body = {'data': {'type': 'appAssetLibraryImages',
                             'attributes': {'fileName': os.path.basename(path),
                                            'fileSize': len(data), 'referenceName': ref,
                                            'category': 'CREATIVE_ASSETS'},
                             'relationships': {'assetLibrary': {
                                 'data': {'type': 'appAssetLibraries', 'id': app}}}}}
            up = call('POST', '/v1/appAssetLibraryImages', body)['data']
            for op in up['attributes'].get('uploadOperations', []):
                chunk = data[op['offset']:op['offset'] + op['length']]
                hdrs = {x['name']: x['value'] for x in op.get('requestHeaders', [])}
                r = requests.request(op['method'], op['url'], headers=hdrs,
                                     data=chunk, timeout=600)
                print('CREATIVE part', r.status_code); assert r.status_code < 300
            call('PATCH', f"/v1/appAssetLibraryImages/{up['id']}",
                 {'data': {'type': 'appAssetLibraryImages', 'id': up['id'],
                           'attributes': {'uploaded': True}}})
            # wait until usable
            for i in range(30):
                img = call('GET', f"/v1/appAssetLibraryImages/{up['id']}")['data']
                st = img['attributes'].get('state') or (img['attributes'].get('assetDeliveryState') or {}).get('state')
                print('CREATIVE state', locale, ptype, st)
                if st in ('COMPLETE', 'APPROVED', 'PREPARE_FOR_SUBMISSION'):
                    break
                time.sleep(10)
            # delete old placements of this type, then place new
            for pl in all_(f"/v1/appStoreVersionLocalizations/{loc['id']}/placements", limit=50):
                if pl['attributes'].get('placementType') == ptype:
                    call('DELETE', f"/v1/appAssetLibraryPlacements/{pl['id']}")
                    print('PLACEMENT deleted old', locale, ptype, pl['id'])
            body = {'data': {'type': 'appAssetLibraryPlacements',
                             'attributes': {'placementType': ptype},
                             'relationships': {
                                 'image': {'data': {
                                     'type': 'appAssetLibraryImages', 'id': up['id']}},
                                 'appStoreVersionLocalization': {'data': {
                                     'type': 'appStoreVersionLocalizations',
                                     'id': loc['id']}}}}}
            pl = call('POST', '/v1/appAssetLibraryPlacements', body)['data']
            print('PLACEMENT created', locale, ptype, pl['id'],
                  pl['attributes'].get('state'))
    # read-back
    for loc in all_(f'/v1/appStoreVersions/{vid}/appStoreVersionLocalizations', limit=50):
        locale = loc['attributes']['locale']
        pls = all_(f"/v1/appStoreVersionLocalizations/{loc['id']}/placements", limit=50)
        from collections import Counter
        print('READBACK_PLACEMENTS', locale,
              Counter(p['attributes'].get('placementType') for p in pls))
        for s in all_(f"/v1/appStoreVersionLocalizations/{loc['id']}/appScreenshotSets", limit=50):
            shots = all_(f"/v1/appScreenshotSets/{s['id']}/appScreenshots", limit=50)
            print('READBACK_SHOTS', locale,
                  s['attributes'].get('screenshotDisplayType'), len(shots),
                  [(x['attributes'].get('assetDeliveryState') or {}).get('state')
                   for x in shots][:3])
    print('APPLE_IMAGES DONE')

def apple_submit():
    call, all_, app, target = apple_common()
    vid = target['id']
    state = target['attributes'].get('appStoreState')
    bld = call('GET', f'/v1/appStoreVersions/{vid}/build').get('data') or {}
    print('BUILD attached', (bld.get('attributes') or {}).get('version'),
          (bld.get('attributes') or {}).get('processingState'))
    assert str((bld.get('attributes') or {}).get('version')) == str(VCODE)
    assert (bld.get('attributes') or {}).get('processingState') == 'VALID'
    # metadata
    for loc in all_(f'/v1/appStoreVersions/{vid}/appStoreVersionLocalizations', limit=50):
        locale = loc['attributes']['locale']; a = loc['attributes']
        desc = a.get('description') or ''
        patch = {'whatsNew': WHATSNEW_AR if locale.startswith('ar') else WHATSNEW_EN}
        if 'roidnet.com/links/app-terms.html' not in desc:
            patch['description'] = desc.rstrip() + (
                '\n\nTerms of Use (EULA): https://roidnet.com/links/app-terms.html'
                '\nPrivacy Policy: https://roidnet.com/links/app-privacy.html')
        call('PATCH', f"/v1/appStoreVersionLocalizations/{loc['id']}",
             {'data': {'type': 'appStoreVersionLocalizations', 'id': loc['id'],
                       'attributes': patch}})
        print('LOC patched', locale, sorted(patch), 'descLen', len(desc),
              'keywordsLen', len(a.get('keywords') or ''))
    call('PATCH', f'/v1/appStoreVersions/{vid}',
         {'data': {'type': 'appStoreVersions', 'id': vid,
                   'attributes': {'copyright': '2026 RoidNet',
                                  'releaseType': 'AFTER_APPROVAL'}}})
    print('VERSION copyright/AFTER_APPROVAL patched')
    rd = call('GET', f'/v1/appStoreVersions/{vid}/appStoreReviewDetail').get('data')
    if rd:
        attrs = dict(rd['attributes']); attrs['notes'] = REVIEW_NOTES
        attrs['contactPhone'] = '+905510185488'
        attrs['contactEmail'] = 'info@roidnet.com'
        call('PATCH', f"/v1/appStoreReviewDetails/{rd['id']}",
             {'data': {'type': 'appStoreReviewDetails', 'id': rd['id'],
                       'attributes': attrs}})
        print('REVIEW notes patched len', len(REVIEW_NOTES))
    else:
        call('POST', '/v1/appStoreReviewDetails',
             {'data': {'type': 'appStoreReviewDetails',
                       'attributes': {'notes': REVIEW_NOTES,
                                      'contactFirstName': 'RoidNet',
                                      'contactLastName': 'Support',
                                      'contactEmail': 'info@roidnet.com',
                                      'contactPhone': '+905510185488'},
                       'relationships': {'appStoreVersion': {
                           'data': {'type': 'appStoreVersions', 'id': vid}}}}})
        print('REVIEW detail created len', len(REVIEW_NOTES))
    # products + territories
    expected = {'phonewallpaper.mo', 'phonewallpaper.yr',
                'phonewallpaper.mo.discount', 'phonewallpaper.yr.discount'}
    products, groups = {}, []
    for g in all_(f'/v1/apps/{app}/subscriptionGroups', limit=20):
        groups.append(g)
        for s in all_(f"/v1/subscriptionGroups/{g['id']}/subscriptions", limit=50):
            products[s['attributes'].get('productId')] = s
            print('PRODUCT', s['attributes'].get('productId'),
                  s['attributes'].get('state'))
    assert set(products) == expected
    assert all(s['attributes'].get('state') == 'APPROVED' for s in products.values())
    av = call('GET', f'/v1/apps/{app}/appAvailabilityV2').get('data')
    tas = all_(f"/v2/appAvailabilities/{av['id']}/territoryAvailabilities", limit=200)
    avail = sum(1 for x in tas if x['attributes'].get('available'))
    print('TERRITORIES', len(tas), 'available', avail)
    assert avail == 175
    if state in ('WAITING_FOR_REVIEW', 'IN_REVIEW'):
        print('ALREADY', state)
    else:
        for old in all_(f'/v1/apps/{app}/reviewSubmissions',
                        **{'filter[platform]': 'IOS', 'limit': 50}):
            print('OLD_SUBMISSION', old['id'], old['attributes'].get('state'))
            if old['attributes'].get('state') not in ('COMPLETE', 'CANCELING'):
                try:
                    call('PATCH', f"/v1/reviewSubmissions/{old['id']}",
                         {'data': {'type': 'reviewSubmissions', 'id': old['id'],
                                   'attributes': {'canceled': True}}})
                    print('OLD_SUBMISSION canceled', old['id'])
                except SystemExit:
                    print('OLD_SUBMISSION cancel failed', old['id'])
        sub = call('POST', '/v1/reviewSubmissions',
                   {'data': {'type': 'reviewSubmissions',
                             'attributes': {'platform': 'IOS'},
                             'relationships': {'app': {
                                 'data': {'type': 'apps', 'id': app}}}}})['data']
        print('SUBMISSION', sub['id'], sub['attributes'].get('state'))
        def add_item(rel, typ, iid, label):
            try:
                it = call('POST', '/v1/reviewSubmissionItems',
                          {'data': {'type': 'reviewSubmissionItems',
                                    'relationships': {
                                        'reviewSubmission': {'data': {
                                            'type': 'reviewSubmissions',
                                            'id': sub['id']}},
                                        rel: {'data': {'type': typ, 'id': iid}}}}})['data']
                print('ITEM', label, it['id'], it['attributes'].get('state'))
                return True
            except SystemExit:
                print('ITEM add failed (continuing)', label)
                return False
        for g in groups:
            try:
                for gv in all_(f"/v1/subscriptionGroups/{g['id']}/versions", limit=20):
                    add_item('subscriptionGroupVersion', 'subscriptionGroupVersions',
                             gv['id'], 'groupVersion ' + str(gv['attributes'].get('state')))
            except SystemExit:
                print('group versions query failed')
            for s in all_(f"/v1/subscriptionGroups/{g['id']}/subscriptions", limit=50):
                try:
                    for sv in all_(f"/v1/subscriptions/{s['id']}/versions", limit=20):
                        add_item('subscriptionVersion', 'subscriptionVersions', sv['id'],
                                 s['attributes'].get('productId') + ' ' +
                                 str(sv['attributes'].get('state')))
                except SystemExit:
                    print('sub versions query failed', s['attributes'].get('productId'))
        item = call('POST', '/v1/reviewSubmissionItems',
                    {'data': {'type': 'reviewSubmissionItems',
                              'relationships': {
                                  'reviewSubmission': {'data': {
                                      'type': 'reviewSubmissions', 'id': sub['id']}},
                                  'appStoreVersion': {'data': {
                                      'type': 'appStoreVersions', 'id': vid}}}}})['data']
        print('ITEM version', item['id'], item['attributes'].get('state'))
        call('PATCH', f"/v1/reviewSubmissions/{sub['id']}",
             {'data': {'type': 'reviewSubmissions', 'id': sub['id'],
                       'attributes': {'submitted': True}}})
        print('SUBMITTED', sub['id'])
    # independent read-back
    v2 = call('GET', f'/v1/appStoreVersions/{vid}')['data']
    print('READBACK version', v2['attributes'].get('versionString'),
          v2['attributes'].get('appStoreState'), v2['attributes'].get('releaseType'),
          'copyright', v2['attributes'].get('copyright'))
    b2 = call('GET', f'/v1/appStoreVersions/{vid}/build').get('data') or {}
    print('READBACK build', (b2.get('attributes') or {}).get('version'),
          (b2.get('attributes') or {}).get('processingState'))
    rd2 = call('GET', f'/v1/appStoreVersions/{vid}/appStoreReviewDetail').get('data') or {}
    print('READBACK review notes len',
          len((rd2.get('attributes') or {}).get('notes') or ''))
    for s_ in all_(f'/v1/apps/{app}/reviewSubmissions',
                   **{'filter[platform]': 'IOS', 'limit': 10}):
        print('READBACK submission', s_['id'], s_['attributes'].get('state'),
              s_['attributes'].get('submittedDate'))
        if s_['attributes'].get('state') in ('WAITING_FOR_REVIEW', 'IN_REVIEW'):
            items = all_(f"/v1/reviewSubmissions/{s_['id']}/items", limit=50)
            print('READBACK submission items', len(items),
                  [i['attributes'].get('state') for i in items])
    for loc in all_(f'/v1/appStoreVersions/{vid}/appStoreVersionLocalizations', limit=50):
        locale = loc['attributes']['locale']
        for s in all_(f"/v1/appStoreVersionLocalizations/{loc['id']}/appScreenshotSets", limit=50):
            shots = all_(f"/v1/appScreenshotSets/{s['id']}/appScreenshots", limit=50)
            print('READBACK_SHOTS', locale,
                  s['attributes'].get('screenshotDisplayType'), len(shots))
        pls = all_(f"/v1/appStoreVersionLocalizations/{loc['id']}/placements", limit=50)
        from collections import Counter
        print('READBACK_PLACEMENTS', locale,
              Counter(p['attributes'].get('placementType') for p in pls))
    print('APPLE_SUBMIT DONE')

if MODE == 'play':
    play()
elif MODE == 'apple-images':
    apple_images()
elif MODE == 'apple-submit':
    apple_submit()
else:
    raise SystemExit('unknown mode ' + MODE)
