#!/usr/bin/env python3
"""Wallpaper fleet Apple submissions (Muhammad ordered upload/send, 2026-12-31).

Modes: inspect | submit <slug> | verify
- inspect/verify: read-only ASC state for all six apps incl. rose.flower.
- submit: one app only. Fix releaseType to AFTER_APPROVAL (never MANUAL),
  ensure review notes present, cancel old draft review submissions,
  submit the appStoreVersion ONLY (subscriptions already approved are
  excluded), then independent read-back. Never touches WAITING/IN_REVIEW.
Signing: no build/signing here; builds already uploaded with pinned cert.
"""
import os, sys, json, time
import jwt, requests

API = 'https://api.appstoreconnect.apple.com'
KID = os.environ.get('ASC_KEY_ID', 'XNCL6YSP92')
ISS = os.environ.get('ASC_ISSUER_ID', 'b2ce6a35-e81a-49bf-8d70-71266b8ae739')

APPS = {
    'offline': dict(bundle='com.roidnet.wallpapers.backgrounds.offline',
                    version='1.0.5', build='10', name='Offline Wallpapers'),
    'luxury': dict(bundle='com.roidnet.luxury.hearts.wallpapers',
                   version='1.0.10', build=None, name='Luxury Hearts Wallpapers'),
    'pink': dict(bundle='com.roidnet.pinkwallpaper',
                 version='1.0.6', build='14', name='Pink Wallpapers'),
    'letters': dict(bundle='com.roidnet.wallpapers.letters.backgrounds',
                    version='1.0.5', build='7', name='Letters Wallpapers'),
    'phone': dict(bundle='com.roidnet.phonewallpaper',
                  version='2.0.18', build='1047', name='Luxury Phone Wallpapers 4K'),
    'rose': dict(bundle='com.roidnet.rose.flower.wallpapers',
                 version=None, build=None, name='Rose Flower Wallpapers'),
}

def tok():
    now = int(time.time())
    return jwt.encode({'iss': ISS, 'iat': now, 'exp': now + 900,
                       'aud': 'appstoreconnect-v1'},
                      os.environ['ASC_KEY_P8'].strip(), algorithm='ES256',
                      headers={'kid': KID, 'typ': 'JWT'})

def call(m, path, body=None, soft=False, **params):
    h = {'Authorization': 'Bearer ' + tok()}
    if body is not None:
        h['Content-Type'] = 'application/json'
    r = requests.request(m, API + path, headers=h, params=params,
                         data=None if body is None else json.dumps(body),
                         timeout=300)
    print(m, path.split('?')[0], r.status_code, flush=True)
    if r.status_code >= 300:
        print(r.text[:2500], flush=True)
        if soft:
            return r.status_code, {}
        raise SystemExit(f'ASC {m} {path} -> {r.status_code}')
    return (r.status_code, r.json() if r.content else {}) if soft else \
        (r.json() if r.content else {})

def all_(path, **params):
    out, url, first = [], path, True
    while url:
        if first:
            b = call('GET', url, **params)
        else:
            r = requests.get(url, headers={'Authorization': 'Bearer ' + tok()},
                             timeout=300)
            print('GET next', r.status_code, flush=True)
            b = r.json()
        first = False
        out += b.get('data', [])
        url = (b.get('links') or {}).get('next')
    return out

def find_app(cfg):
    apps = all_('/v1/apps', **{'filter[bundleId]': cfg['bundle'], 'limit': 5})
    print('APPS_FOUND', len(apps),
          [(a['id'], a['attributes'].get('name'),
            a['attributes'].get('bundleId')) for a in apps])
    return apps[0] if apps else None

def versions_of(app_id):
    return all_(f'/v1/apps/{app_id}/appStoreVersions',
                **{'filter[platform]': 'IOS', 'limit': 50})

def inspect(slug):
    cfg = APPS[slug]
    print(f'\n=== {slug} {cfg["bundle"]} target={cfg["version"]} build={cfg["build"]} ===')
    app = find_app(cfg)
    if not app:
        print('RESULT', slug, 'NO_ASC_APP_RECORD')
        return None
    app_id = app['id']
    vers = versions_of(app_id)
    for v in vers:
        a = v['attributes']
        print('VERSION', a.get('versionString'), a.get('appStoreState'),
              'releaseType=', a.get('releaseType'),
              'copyright=', a.get('copyright'), 'id=', v['id'],
              'created=', a.get('createdDate'))
    target = None
    if cfg['version']:
        m = [v for v in vers if v['attributes'].get('versionString') == cfg['version']]
        target = m[0] if m else None
        print('TARGET_FOUND', bool(target))
    # recent builds
    try:
        builds = all_('/v1/builds', **{'filter[app]': app_id, 'limit': 20,
                                       'sort': '-uploadedDate'})
        for b in builds[:10]:
            ba = b['attributes']
            print('BUILD', ba.get('version'), ba.get('processingState'),
                  'expired=', ba.get('expired'), 'uploaded=', ba.get('uploadedDate'))
    except SystemExit:
        print('BUILDS query failed')
    if target:
        vid = target['id']
        bld = call('GET', f'/v1/appStoreVersions/{vid}/build').get('data')
        print('ATTACHED_BUILD',
              (bld or {}).get('attributes', {}).get('version') if bld else None,
              (bld or {}).get('attributes', {}).get('processingState') if bld else None)
        rd = call('GET', f'/v1/appStoreVersions/{vid}/appStoreReviewDetail').get('data')
        ra = (rd or {}).get('attributes') or {}
        print('REVIEW_DETAIL present=', bool(rd), 'notesLen=', len(ra.get('notes') or ''),
              'contactEmail=', ra.get('contactEmail'),
              'contactPhone=', ra.get('contactPhone'),
              'demoRequired=', ra.get('demoAccountRequired'))
        for loc in all_(f'/v1/appStoreVersions/{vid}/appStoreVersionLocalizations', limit=50):
            la = loc['attributes']
            print('LOC', la.get('locale'), 'whatsNewLen=', len(la.get('whatsNew') or ''),
                  'descLen=', len(la.get('description') or ''),
                  'termsInDesc=', 'app-terms' in (la.get('description') or ''))
    # products
    try:
        for g in all_(f'/v1/apps/{app_id}/subscriptionGroups', limit=20):
            for s in all_(f"/v1/subscriptionGroups/{g['id']}/subscriptions", limit=50):
                print('SUB', s['attributes'].get('productId'),
                      s['attributes'].get('state'))
    except SystemExit:
        print('SUBS query failed')
    try:
        for i in all_(f'/v1/apps/{app_id}/inAppPurchasesV2', limit=50):
            print('IAP', i['attributes'].get('productId'), i['attributes'].get('state'))
    except SystemExit:
        print('IAPS query failed')
    # submissions
    for s in all_(f'/v1/apps/{app_id}/reviewSubmissions',
                  **{'filter[platform]': 'IOS', 'limit': 20}):
        print('SUBMISSION', s['id'], s['attributes'].get('state'),
              'submittedDate=', s['attributes'].get('submittedDate'))
        if s['attributes'].get('state') not in ('COMPLETE',):
            try:
                items = all_(f"/v1/reviewSubmissions/{s['id']}/items", limit=50)
                print('  ITEMS', len(items),
                      [(i['attributes'].get('state'),
                        list((i.get('relationships') or {}).keys())) for i in items])
                inc = call('GET', f"/v1/reviewSubmissions/{s['id']}/items",
                           limit=50, include='appStoreVersion,subscriptionVersion,subscriptionGroupVersion,inAppPurchaseVersion')
                print('  ITEMS_INCLUDED',
                      [(x['type'], x['id'],
                        (x.get('attributes') or {}).get('versionString') or
                        (x.get('attributes') or {}).get('productId'))
                       for x in inc.get('included', [])])
            except SystemExit:
                print('  ITEMS query failed')
    # territories
    try:
        av = call('GET', f'/v1/apps/{app_id}/appAvailabilityV2').get('data')
        if av:
            tas = all_(f"/v2/appAvailabilities/{av['id']}/territoryAvailabilities",
                       limit=200)
            print('TERRITORIES', len(tas), 'available=',
                  sum(1 for x in tas if x['attributes'].get('available')))
    except SystemExit:
        print('TERRITORIES query failed')
    if target:
        a = target['attributes']
        print('RESULT', slug, a.get('versionString'), a.get('appStoreState'),
              a.get('releaseType'))
    return app_id

NOTES = """{name} is a wallpaper app. Users browse wallpaper categories, preview a wallpaper full screen, then save it to Photos or set it as wallpaper. No account or login is needed; there is no demo account.

Free use: browsing, previewing and saving the free wallpapers works without payment, supported by ads (banner, interstitial, app-open, native and rewarded). A rewarded ad can unlock a locked wallpaper for a single save.

Paid content: the optional Premium subscription / lifetime purchase (shown on the in-app paywall with its price) removes all ads and unlocks all Premium wallpapers. To reach it, tap any Premium/locked wallpaper or the Premium entry in the app; the paywall shows the products and prices, and Restore Purchases is on the paywall and in Settings.

External services: Apple In-App Purchase and RevenueCat for subscriptions, Google AdMob for non-personalized ads. No user account, no user-generated content, no tracking (no ATT prompt). The app works the same in all regions; interface is available in English and Arabic.

This update fixes ad loading behaviour (ads load only when they can be shown, no repeated preload loops) and keeps the same content and prices."""

WHATSNEW_EN = 'Bug fixes and performance improvements. Ads now load more smoothly.'
WHATSNEW_AR = 'إصلاحات وتحسينات في الأداء. أصبح تحميل الإعلانات أكثر سلاسة.'

def submit(slug):
    cfg = APPS[slug]
    assert cfg['version'], 'no target version for ' + slug
    print(f'\n=== SUBMIT {slug} {cfg["bundle"]} {cfg["version"]} build={cfg["build"]} ===')
    app = find_app(cfg)
    if not app:
        raise SystemExit(f'BLOCKER {slug}: no ASC app record for {cfg["bundle"]}')
    app_id = app['id']
    vers = versions_of(app_id)
    for v in vers:
        a = v['attributes']
        print('VERSION', a.get('versionString'), a.get('appStoreState'),
              a.get('releaseType'))
    m = [v for v in vers if v['attributes'].get('versionString') == cfg['version']]
    if not m:
        raise SystemExit(f'BLOCKER {slug}: version {cfg["version"]} not found in ASC')
    target = m[0]; vid = target['id']
    state = target['attributes'].get('appStoreState')
    if state in ('WAITING_FOR_REVIEW', 'IN_REVIEW'):
        print('ALREADY_IN_REVIEW', slug, state,
              'releaseType=', target['attributes'].get('releaseType'),
              '- not disturbing')
        inspect(slug)
        return
    if state not in ('PREPARE_FOR_SUBMISSION', 'READY_FOR_REVIEW',
                     'DEVELOPER_REJECTED', 'REJECTED', 'METADATA_REJECTED'):
        raise SystemExit(f'BLOCKER {slug}: unexpected state {state}')
    # do not disturb a waiting submission for another version
    subs = all_(f'/v1/apps/{app_id}/reviewSubmissions',
                **{'filter[platform]': 'IOS', 'limit': 50})
    for s in subs:
        print('EXISTING_SUBMISSION', s['id'], s['attributes'].get('state'))
        if s['attributes'].get('state') in ('WAITING_FOR_REVIEW', 'IN_REVIEW'):
            raise SystemExit(f'BLOCKER {slug}: another submission is '
                             f"{s['attributes'].get('state')} - not disturbing")
    # build attached / attach expected
    bld = call('GET', f'/v1/appStoreVersions/{vid}/build').get('data')
    attached = (bld or {}).get('attributes', {}).get('version') if bld else None
    print('ATTACHED_BUILD', attached,
          (bld or {}).get('attributes', {}).get('processingState') if bld else None)
    if cfg['build'] and str(attached) != str(cfg['build']):
        builds = all_('/v1/builds', **{'filter[app]': app_id, 'limit': 50,
                                       'sort': '-uploadedDate'})
        cand = [b for b in builds
                if str(b['attributes'].get('version')) == str(cfg['build'])
                and b['attributes'].get('processingState') == 'VALID'
                and not b['attributes'].get('expired')]
        print('EXPECTED_BUILD_CANDIDATES', len(cand))
        if not cand:
            raise SystemExit(f'BLOCKER {slug}: expected build {cfg["build"]} '
                             f'not VALID/available, attached={attached}')
        if attached is not None:
            raise SystemExit(f'BLOCKER {slug}: different build {attached} attached, '
                             f'expected {cfg["build"]} - not swapping silently')
        call('PATCH', f'/v1/appStoreVersions/{vid}/relationships/build',
             {'data': {'type': 'builds', 'id': cand[0]['id']}})
        print('BUILD attached', cfg['build'])
    elif not attached:
        raise SystemExit(f'BLOCKER {slug}: no build attached')
    # whatsNew if empty
    for loc in all_(f'/v1/appStoreVersions/{vid}/appStoreVersionLocalizations', limit=50):
        la = loc['attributes']
        if not (la.get('whatsNew') or '').strip():
            txt = WHATSNEW_AR if (la.get('locale') or '').startswith('ar') else WHATSNEW_EN
            call('PATCH', f"/v1/appStoreVersionLocalizations/{loc['id']}",
                 {'data': {'type': 'appStoreVersionLocalizations', 'id': loc['id'],
                           'attributes': {'whatsNew': txt}}})
            print('WHATSNEW filled', la.get('locale'))
    # release type AFTER_APPROVAL, never MANUAL (+ copyright if empty)
    attrs = {'releaseType': 'AFTER_APPROVAL'}
    if not (target['attributes'].get('copyright') or '').strip():
        attrs['copyright'] = '2026 RoidNet'
    call('PATCH', f'/v1/appStoreVersions/{vid}',
         {'data': {'type': 'appStoreVersions', 'id': vid, 'attributes': attrs}})
    vchk = call('GET', f'/v1/appStoreVersions/{vid}')['data']
    print('RELEASE_TYPE readback', vchk['attributes'].get('releaseType'),
          'state', vchk['attributes'].get('appStoreState'))
    assert vchk['attributes'].get('releaseType') == 'AFTER_APPROVAL'
    # review notes present
    rd = call('GET', f'/v1/appStoreVersions/{vid}/appStoreReviewDetail').get('data')
    notes = NOTES.format(name=cfg['name'])
    if rd:
        ra = dict(rd['attributes'])
        changed = []
        if len(ra.get('notes') or '') < 200:
            ra['notes'] = notes; changed.append('notes')
        if ra.get('contactPhone') != '+905510185488':
            ra['contactPhone'] = '+905510185488'; changed.append('contactPhone')
        if ra.get('contactEmail') != 'info@roidnet.com':
            ra['contactEmail'] = 'info@roidnet.com'; changed.append('contactEmail')
        if changed:
            call('PATCH', f"/v1/appStoreReviewDetails/{rd['id']}",
                 {'data': {'type': 'appStoreReviewDetails', 'id': rd['id'],
                           'attributes': ra}})
            print('REVIEW_DETAIL patched', changed)
        else:
            print('REVIEW_DETAIL already ok, notesLen=', len(ra.get('notes') or ''))
    else:
        call('POST', '/v1/appStoreReviewDetails',
             {'data': {'type': 'appStoreReviewDetails',
                       'attributes': {'notes': notes,
                                      'contactFirstName': 'RoidNet',
                                      'contactLastName': 'Support',
                                      'contactEmail': 'info@roidnet.com',
                                      'contactPhone': '+905510185488',
                                      'demoAccountRequired': False},
                       'relationships': {'appStoreVersion': {
                           'data': {'type': 'appStoreVersions', 'id': vid}}}}})
        print('REVIEW_DETAIL created')
    rd2 = call('GET', f'/v1/appStoreVersions/{vid}/appStoreReviewDetail').get('data') or {}
    print('REVIEW_NOTES readback len',
          len((rd2.get('attributes') or {}).get('notes') or ''))
    assert len((rd2.get('attributes') or {}).get('notes') or '') >= 200
    # products state (excluded from submission; approved already)
    try:
        for g in all_(f'/v1/apps/{app_id}/subscriptionGroups', limit=20):
            for s in all_(f"/v1/subscriptionGroups/{g['id']}/subscriptions", limit=50):
                print('SUB excluded', s['attributes'].get('productId'),
                      s['attributes'].get('state'))
    except SystemExit:
        print('SUBS query failed (non-fatal)')
    # old draft submissions: READY_FOR_REVIEW drafts are not cancellable
    # (409 ENTITY_STATE_INVALID). Reuse the draft already holding the
    # version item; DELETE empty drafts where Apple allows.
    reuse = None
    for s in subs:
        st = s['attributes'].get('state')
        if st in ('COMPLETE', 'CANCELING', 'WAITING_FOR_REVIEW', 'IN_REVIEW'):
            continue
        inc = call('GET', f"/v1/reviewSubmissions/{s['id']}/items", limit=50,
                   include='appStoreVersion,subscriptionVersion,subscriptionGroupVersion,inAppPurchaseVersion')
        items = inc.get('data', [])
        included = [(x['type'], x['id'],
                     (x.get('attributes') or {}).get('versionString'))
                    for x in inc.get('included', [])]
        print('DRAFT', s['id'], st, 'items=', len(items), 'included=', included)
        has_version = any(t == 'appStoreVersions' and vs == cfg['version']
                          for t, _i, vs in included)
        if has_version and reuse is None:
            # remove any non-version items so submission is version-only
            ver_item_ids = set()
            for it in items:
                rel = (it.get('relationships') or {}).get('appStoreVersion') or {}
                if (rel.get('data') or {}).get('id'):
                    ver_item_ids.add(it['id'])
            for it in items:
                if ver_item_ids and it['id'] not in ver_item_ids:
                    code, _ = call('DELETE', f"/v1/reviewSubmissionItems/{it['id']}",
                                   soft=True)
                    print('DRAFT extra item delete', it['id'], '->', code)
            reuse = s
            print('DRAFT reuse for submit', s['id'])
        elif len(items) == 0:
            code, _ = call('DELETE', f"/v1/reviewSubmissions/{s['id']}", soft=True)
            print('EMPTY_DRAFT delete', s['id'], '->', code)
        else:
            print('DRAFT left untouched (items not target version)', s['id'])
    if reuse is not None:
        sub = reuse
    else:
        sub = call('POST', '/v1/reviewSubmissions',
                   {'data': {'type': 'reviewSubmissions',
                             'attributes': {'platform': 'IOS'},
                             'relationships': {'app': {
                                 'data': {'type': 'apps', 'id': app_id}}}}})['data']
        print('SUBMISSION created', sub['id'], sub['attributes'].get('state'))
        code, item = call('POST', '/v1/reviewSubmissionItems',
                          {'data': {'type': 'reviewSubmissionItems',
                                    'relationships': {
                                        'reviewSubmission': {'data': {
                                            'type': 'reviewSubmissions',
                                            'id': sub['id']}},
                                        'appStoreVersion': {'data': {
                                            'type': 'appStoreVersions',
                                            'id': vid}}}}}, soft=True)
        if code >= 300:
            raise SystemExit(f'BLOCKER {slug}: version item add -> {code}')
        print('ITEM version only', item['data']['id'],
              item['data']['attributes'].get('state'))
    code, _ = call('PATCH', f"/v1/reviewSubmissions/{sub['id']}",
                   {'data': {'type': 'reviewSubmissions', 'id': sub['id'],
                             'attributes': {'submitted': True}}}, soft=True)
    if code >= 300:
        raise SystemExit(f'BLOCKER {slug}: submit PATCH -> {code} (see ASC error above)')
    print('SUBMITTED', slug, sub['id'])
    # independent read-back
    time.sleep(5)
    inspect(slug)
    v2 = call('GET', f'/v1/appStoreVersions/{vid}')['data']
    print('FINAL', slug, v2['attributes'].get('versionString'),
          v2['attributes'].get('appStoreState'),
          v2['attributes'].get('releaseType'))
    if v2['attributes'].get('appStoreState') not in ('WAITING_FOR_REVIEW', 'IN_REVIEW'):
        raise SystemExit(f'BLOCKER {slug}: read-back state '
                         f"{v2['attributes'].get('appStoreState')} != WAITING_FOR_REVIEW")

if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'inspect'
    if mode in ('inspect', 'verify'):
        for slug in APPS:
            inspect(slug)
        print('\nINSPECT DONE')
    elif mode == 'submit':
        submit(sys.argv[2])
        print('\nSUBMIT DONE', sys.argv[2])
    else:
        raise SystemExit('unknown mode ' + mode)
