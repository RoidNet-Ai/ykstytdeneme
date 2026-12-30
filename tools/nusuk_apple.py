#!/usr/bin/env python3
"""nusuk.hajj.omra Apple lane: inspect | prepare | submit.

Guarded to the exact bundle + app id below; any mismatch stops the run
before a write. Official App Store Connect API only (CI secrets).
Release is always AFTER_APPROVAL, never MANUAL (Muhammad, 2026-12-21).
No certificates are read, created, or revoked by this tool.

inspect  read-only: version/builds, localizations (version + appInfo),
         screenshots, territories (unavailable codes named), IAP price /
         availability / review screenshot via the v2 endpoints, review
         submissions, and a blocker list for prepare/submit.
prepare  create the target version if absent, copy/fix localizations
         (Terms/Privacy footer, privacy URL, subtitle, whatsNew,
         copyright, support/marketing URLs), carry screenshots over from
         the live version if Apple did not, fill App Review notes +
         contact phone, attach the named build when VALID, set
         AFTER_APPROVAL, restore every unavailable territory to
         available (175/175; a CHN compliance refusal is reported
         verbatim, never silently dropped), and verify/fix the IAP
         (USA price, availability, localizations, review note, review
         screenshot upload from IAP_SCREENSHOT_PATH or _URL input).
         Idempotent; safe to re-run before and after the build upload.
submit   hard gates first (editable version, AFTER_APPROVAL, VALID build
         attached, notes, footer/privacy/subtitle, screenshots complete,
         territories 175/175 unless ALLOW_TERRITORY_GAP=1 is explicit,
         IAP price/availability/review screenshot). Then ONE review
         submission containing the version + the IAP version, submit,
         and read back WAITING_FOR_REVIEW.
"""
import hashlib
import os
import struct
import sys
import time
import json

import jwt
import requests

MODE = os.environ.get('MODE', 'inspect')
BUNDLE = 'com.roidnet.nusuk.hajj.omra'
APP_ID_EXPECTED = '6760889643'
IAP_PRODUCT_ID = 'com.roidnet.nusuk.hajj.omra.remove_ads_lifetime'
IAP_ID_EXPECTED = '6850363337'
IAP_USA_PRICE = '4.99'
VERSION = os.environ.get('VERSION', '2.0.5')
BUILD = os.environ.get('BUILD', '1057')
SHOT_PATH = os.environ.get('IAP_SCREENSHOT_PATH', '').strip()
SHOT_URL = os.environ.get('IAP_SCREENSHOT_URL', '').strip()
ALLOW_TERRITORY_GAP = os.environ.get('ALLOW_TERRITORY_GAP', '') == '1'
API = 'https://api.appstoreconnect.apple.com'
TERMS_URL = 'https://roidnet.com/links/app-terms.html'
PRIVACY_URL = 'https://roidnet.com/links/app-privacy.html'
SUPPORT_URL = 'https://roidnet.com'
CONTACT_PHONE = '+905510185488'
CONTACT_EMAIL = 'info@roidnet.com'
EDITABLE = {'PREPARE_FOR_SUBMISSION', 'DEVELOPER_REJECTED', 'REJECTED',
            'METADATA_REJECTED', 'INVALID_BINARY',
            'WAITING_FOR_EXPORT_COMPLIANCE'}
# iPhone review-screenshot sizes Apple accepts (fleet-proven set).
SHOT_DIMS = {(1179, 2556), (1290, 2796), (1242, 2688), (1284, 2778),
             (750, 1334), (1242, 2208), (1125, 2436), (828, 1792),
             (1170, 2532), (1080, 2340), (1440, 3120), (1320, 2868)}

SUBTITLES = {'ar-SA': 'مناسك وأدعية الحج والعمرة',
             'en-US': 'Hajj and Umrah Guide'}
WHATS_NEW = {
    'ar-SA': ('إصلاح شاشة البداية وتحسين تحميل الإعلانات. '
              'المحتوى كله مفتوح للجميع كما هو.'),
    'en-US': ('Splash screen fix and ad loading improvements. '
              'All content stays open to everyone.'),
}
FOOTERS = {
    'ar-SA': (f'\n\nشروط الاستخدام: {TERMS_URL}'
              f'\nسياسة الخصوصية: {PRIVACY_URL}'),
    'en-US': (f'\n\nTerms of Use (EULA): {TERMS_URL}'
              f'\nPrivacy Policy: {PRIVACY_URL}'),
}
IAP_LOCS = {'ar-SA': ('إزالة الإعلانات مدى الحياة',
                      'تختفي كل الإعلانات للأبد، والمحتوى مفتوح للجميع.'),
            'en-US': ('Remove Ads for Life',
                      'All ads disappear forever. Content stays open.')}
REVIEW_NOTES = """\
Purpose: Nusuk is an Arabic-first guide to Hajj and Umrah: the rites
(manasik) step by step, duas and adhkar for each stage, and practical
guidance for pilgrims. An English localization is included.

Audience: Arabic-speaking Muslims preparing for or performing Hajj or
Umrah, and English-speaking users who prefer English.

Access: No account, login, or demo credentials are needed. Open the app
and all content is available immediately and free for everyone; nothing
is locked behind the purchase. There is no age gate and no user content.

What changed in this version: the launch (splash) screen icon is no
longer clipped on Android 12+, iOS native ads now load through a
registered native ad factory, and an optional rewarded ad entry was
added on the home screen (watch a short ad to open a bonus dua;
nothing is locked behind it). Content and navigation are otherwise
the same as the live version.

In-app purchase: com.roidnet.nusuk.hajj.omra.remove_ads_lifetime
(Remove Ads for Life, USD 4.99, one-time, non-consumable). It removes
all advertising forever and unlocks no content, because all content is
already free. The purchase entry is on the home screen and in Settings;
Restore Purchases is in Settings. RevenueCat validates the purchase
and restore. There are no subscriptions.

External services: RevenueCat (purchase validation) and Google Mobile
Ads (advertising). Ads are non-personalized; the app does not track
users, shows no App Tracking Transparency prompt, and collects no
account data. Standard HTTPS only; no non-exempt encryption.

Regional differences: none. The same content and features are offered
in every territory; the interface language follows the device
(Arabic primary locale ar-SA, plus en-US).

Regulated material: religious reference content only. The app is not
affiliated with, endorsed by, or an official service of any government,
Hajj authority, or religious body, and it does not process bookings,
payments for travel, permits, or personal documents.
"""

blockers = []
pending = []


def blocker(msg):
    blockers.append(msg)
    print('BLOCKER', msg, flush=True)


def note_pending(msg):
    pending.append(msg)
    print('PENDING', msg, flush=True)


def token():
    now = int(time.time())
    key = os.environ['ASC_KEY_P8'].strip()
    if 'BEGIN' not in key and '\\n' in key:
        key = key.replace('\\n', '\n')
    return jwt.encode({'iss': os.environ['ASC_ISSUER_ID'], 'iat': now,
                       'exp': now + 900, 'aud': 'appstoreconnect-v1'},
                      key, algorithm='ES256',
                      headers={'kid': os.environ['ASC_KEY_ID'],
                               'typ': 'JWT'})


def call(method, path, body=None, **params):
    h = {'Authorization': 'Bearer ' + token()}
    if body is not None:
        h['Content-Type'] = 'application/json'
    r = requests.request(method, API + path, headers=h, params=params,
                         json=body, timeout=90)
    try:
        d = r.json() if r.content else {}
    except Exception:
        d = {'raw': r.text[:800]}
    if r.status_code == 429:
        print('RATE_LIMITED 429 hard stop', method, path, flush=True)
        sys.exit(3)
    if r.status_code >= 300:
        print(method, path, '->', r.status_code,
              json.dumps(d, ensure_ascii=False)[:2500], flush=True)
    return r.status_code, d


def getall(path, **params):
    out, url, first = [], path, True
    while url:
        if first:
            st, d = call('GET', url, **params)
            first = False
            if st >= 300:
                return out
        else:
            r = requests.get(url, headers={'Authorization':
                                           'Bearer ' + token()},
                             timeout=90)
            if r.status_code == 429:
                print('RATE_LIMITED 429 hard stop', url, flush=True)
                sys.exit(3)
            d = r.json()
        out += d.get('data', []) if isinstance(d.get('data'), list) else []
        url = (d.get('links') or {}).get('next')
    return out


def err_summary(d):
    errs = (d or {}).get('errors') or []
    return '; '.join(f"{e.get('status')} {e.get('code')} "
                     f"{e.get('title')}: {e.get('detail')}"
                     for e in errs)[:1200] or json.dumps(d)[:600]


# ---------------------------------------------------------------- state

def load_app():
    apps = getall('/v1/apps', **{'filter[bundleId]': BUNDLE, 'limit': 5})
    assert len(apps) == 1, f'bundle lookup count {len(apps)}'
    app = apps[0]
    a = app['attributes']
    print('APP', app['id'], a.get('name'), 'bundle=', a.get('bundleId'),
          'sku=', a.get('sku'), 'primaryLocale=', a.get('primaryLocale'))
    assert a.get('bundleId') == BUNDLE and app['id'] == APP_ID_EXPECTED, \
        'identity guard failed; refusing to touch another app'
    return app['id']


def load_versions(app):
    versions = getall(f'/v1/apps/{app}/appStoreVersions',
                      **{'filter[platform]': 'IOS', 'limit': 20})
    live = target = None
    for v in versions:
        a = v['attributes']
        print('VERSION', a.get('versionString'), a.get('appStoreState'),
              'releaseType=', a.get('releaseType'),
              'copyright=', a.get('copyright'), v['id'])
        if a.get('appStoreState') == 'READY_FOR_SALE':
            key = tuple(int(x) if x.isdigit() else 0
                        for x in (a.get('versionString') or '0').split('.'))
            if live is None or key > live[0]:
                live = (key, v)
        if a.get('versionString') == VERSION:
            target = v
    return versions, (live[1] if live else None), target


def load_builds(app):
    builds = getall(f'/v1/apps/{app}/builds',
                    **{'limit': 25})
    for b in builds:
        a = b['attributes']
        print('BUILD', a.get('version'), a.get('processingState'),
              'expired=', a.get('expired'), 'uploaded=',
              a.get('uploadedDate'), 'enc=',
              a.get('usesNonExemptEncryption'), b['id'])
    return builds


def version_locs(version_id):
    return getall(f'/v1/appStoreVersions/{version_id}'
                  '/appStoreVersionLocalizations', **{'limit': 50})


def shot_summary(loc_id):
    """[(displayType, complete, total, set_id, [shot,...]), ...]"""
    out = []
    for sset in getall(f'/v1/appStoreVersionLocalizations/{loc_id}'
                       '/appScreenshotSets', **{'limit': 50}):
        shots = getall(f"/v1/appScreenshotSets/{sset['id']}"
                       '/appScreenshots', **{'limit': 50})
        complete = sum(
            1 for s in shots
            if ((s['attributes'].get('assetDeliveryState') or {})
                .get('state') == 'COMPLETE'))
        out.append((sset['attributes'].get('screenshotDisplayType'),
                    complete, len(shots), sset['id'], shots))
    return out


def inspect_version(v, label):
    va = v['attributes']
    print(f"--- {label} {va.get('versionString')} "
          f"{va.get('appStoreState')} releaseType={va.get('releaseType')} "
          f"id={v['id']}")
    st, bd = call('GET', f"/v1/appStoreVersions/{v['id']}/build")
    bdata = bd.get('data') or {}
    ba = bdata.get('attributes') or {}
    print(' ATTACHED_BUILD', bdata.get('id'), 'version=',
          ba.get('version'), 'state=', ba.get('processingState'),
          'expired=', ba.get('expired'), 'uploaded=',
          ba.get('uploadedDate'))
    st, rd = call('GET',
                  f"/v1/appStoreVersions/{v['id']}/appStoreReviewDetail")
    rda = (rd.get('data') or {}).get('attributes') or {}
    print(' REVIEW_DETAIL id=', (rd.get('data') or {}).get('id'),
          'notes_len=', len(rda.get('notes') or ''),
          'contact_name_present=',
          bool(rda.get('contactFirstName') and rda.get('contactLastName')),
          'contactEmail=', rda.get('contactEmail'),
          'contactPhone=', rda.get('contactPhone'),
          'demoRequired=', rda.get('demoAccountRequired'))
    locs = version_locs(v['id'])
    for loc in locs:
        la = loc['attributes']
        desc = la.get('description') or ''
        summary = [f'{t}:{c}/{n}' for t, c, n, _, _ in
                   shot_summary(loc['id'])]
        pls = getall(f"/v1/appStoreVersionLocalizations/{loc['id']}"
                     '/placements', **{'limit': 50})
        print(' LOC', la.get('locale'), 'desc_len=', len(desc),
              'terms_footer=', TERMS_URL in desc,
              'privacy_footer=', PRIVACY_URL in desc,
              'keywords_len=', len(la.get('keywords') or ''),
              'supportUrl=', la.get('supportUrl'),
              'marketingUrl=', la.get('marketingUrl'),
              'whatsNew_len=', len(la.get('whatsNew') or ''),
              'promo_len=', len(la.get('promotionalText') or ''),
              'shots=', summary,
              'placements=', sorted({(p.get('attributes') or {})
                                      .get('placementType') for p in pls}),
              'placement_count=', len(pls))
    return {'locs': locs, 'review_detail': rd.get('data'),
            'attached_build': bdata}


def app_infos(app):
    infos = getall(f'/v1/apps/{app}/appInfos', **{'limit': 10})
    out = []
    for ai in infos:
        locs = getall(f"/v1/appInfos/{ai['id']}/appInfoLocalizations",
                      **{'limit': 50})
        print('APPINFO', ai['id'],
              'state=', ai['attributes'].get('appStoreState'),
              'locs=', [(l['attributes'].get('locale'),
                         'subtitle=' + repr(l['attributes'].get('subtitle')),
                         'privacyUrl=' +
                         repr(l['attributes'].get('privacyPolicyUrl')),
                         'name=' + repr(l['attributes'].get('name')))
                        for l in locs])
        out.append((ai, locs))
    return out


def territories(app):
    """(availability_id, {code: row}) with unavailable codes named."""
    st, av = call('GET', f'/v1/apps/{app}/appAvailabilityV2')
    if st >= 300 or not (av.get('data') or {}).get('id'):
        print('TERRITORIES availability GET ->', st)
        return None, {}
    avid = av['data']['id']
    rows = {}
    for t in getall(f'/v2/appAvailabilities/{avid}'
                    '/territoryAvailabilities',
                    **{'limit': 200, 'include': 'territory'}):
        code = (((t.get('relationships') or {}).get('territory') or {})
                .get('data') or {}).get('id')
        rows[code] = {'row_id': t['id'],
                      'available': bool((t.get('attributes') or {})
                                        .get('available')),
                      'contentStatuses': (t.get('attributes') or {})
                      .get('contentStatuses')}
    avail = sum(1 for r in rows.values() if r['available'])
    unavail = sorted(c for c, r in rows.items() if not r['available'])
    print('TERRITORIES total=', len(rows), 'available=', avail,
          'unavailable=', unavail,
          'availableInNew=',
          (av['data'].get('attributes') or {})
          .get('availableInNewTerritories'))
    for c in unavail:
        print(' TERRITORY_UNAVAILABLE', c, rows[c])
    return avid, rows


def iap_state(app):
    """The one guarded IAP with v2 price/availability/screenshot reads."""
    found = None
    for iap in getall(f'/v1/apps/{app}/inAppPurchasesV2', **{'limit': 50}):
        a = iap['attributes']
        print('IAP', a.get('productId'), 'state=', a.get('state'),
              'type=', a.get('inAppPurchaseType'), 'name=', a.get('name'),
              'reviewNote_len=', len(a.get('reviewNote') or ''), iap['id'])
        if a.get('productId') != IAP_PRODUCT_ID:
            continue
        assert iap['id'] == IAP_ID_EXPECTED, 'IAP identity guard failed'
        versions = getall(f"/v2/inAppPurchases/{iap['id']}/versions",
                          **{'limit': 50})
        for iv in versions:
            print(' IAPVERSION', iv['id'], iv['attributes'].get('state'),
                  'version=', iv['attributes'].get('version'))
        locs = getall(f"/v2/inAppPurchases/{iap['id']}"
                      '/inAppPurchaseLocalizations', **{'limit': 50})
        for l in locs:
            print('  IAPLOC', l['attributes'].get('locale'),
                  l['attributes'].get('name'),
                  'state=', l['attributes'].get('state'))
        # Correct v2 endpoints (the v1 shapes 404 on inAppPurchasesV2).
        st, av = call('GET', f"/v2/inAppPurchases/{iap['id']}"
                             '/inAppPurchaseAvailability')
        avail_id = (av.get('data') or {}).get('id')
        avail_terrs = []
        if avail_id:
            avail_terrs = [t['id'] for t in getall(
                f'/v1/inAppPurchaseAvailabilities/{avail_id}'
                '/availableTerritories', **{'limit': 200})]
        print(' IAP_AVAILABILITY', st, 'id=', avail_id,
              'territories=', len(avail_terrs),
              'availableInNew=',
              ((av.get('data') or {}).get('attributes') or {})
              .get('availableInNewTerritories'))
        st, pr = call('GET', f"/v2/inAppPurchases/{iap['id']}"
                             '/iapPriceSchedule',
                      **{'include': 'manualPrices,baseTerritory'})
        sched_id = (pr.get('data') or {}).get('id')
        prices = []
        if sched_id:
            st2, dp = call('GET', f'/v1/inAppPurchasePriceSchedules/'
                                  f'{sched_id}/manualPrices',
                           **{'include':
                              'inAppPurchasePricePoint,territory',
                              'limit': 50})
            points = {i['id']: i['attributes'].get('customerPrice')
                      for i in dp.get('included', [])
                      if i.get('type') == 'inAppPurchasePricePoints'}
            for row in dp.get('data', []):
                rel = row.get('relationships', {})
                terr = ((rel.get('territory', {}).get('data') or {})
                        .get('id'))
                ppid = ((rel.get('inAppPurchasePricePoint', {})
                         .get('data') or {}).get('id'))
                prices.append((terr, points.get(ppid)))
        print(' IAP_PRICE_SCHEDULE', st, 'id=', sched_id,
              'manualPrices=', prices)
        st, shot = call('GET', f"/v2/inAppPurchases/{iap['id']}"
                               '/appStoreReviewScreenshot')
        sd = shot.get('data') or {}
        print(' IAP_REVIEW_SCREENSHOT', st, sd.get('id'),
              (sd.get('attributes') or {}).get('fileName'),
              ((sd.get('attributes') or {}).get('assetDeliveryState')
               or {}).get('state'))
        found = {'iap': iap, 'versions': versions, 'locs': locs,
                 'avail_id': avail_id, 'avail_terrs': avail_terrs,
                 'sched_id': sched_id, 'prices': prices, 'shot': sd}
    if found is None:
        blocker(f'IAP {IAP_PRODUCT_ID} not found')
    return found


def submissions(app):
    subs = getall(f'/v1/apps/{app}/reviewSubmissions',
                  **{'filter[platform]': 'IOS', 'limit': 20})
    for s in subs:
        print('REVIEW_SUBMISSION', s['id'],
              s['attributes'].get('state'),
              'submitted=', s['attributes'].get('submittedDate'))
        st, d = call('GET', f"/v1/reviewSubmissions/{s['id']}/items",
                     **{'limit': 50,
                        'include': 'appStoreVersion,inAppPurchaseVersion,'
                                   'subscriptionVersion,'
                                   'subscriptionGroupVersion'})
        print(' ITEMS', [(i['type'], i['id'])
                         for i in (d.get('included') or [])],
              'count=', len(d.get('data') or []))
    return subs


def usa_price(state):
    return next((p for t, p in (state or {}).get('prices', [])
                 if t == 'USA'), None)


# ---------------------------------------------------------------- prepare

def ensure_version(app, live, target):
    if target:
        return target
    copyright_ = ((live or {}).get('attributes') or {}).get('copyright') \
        or '2026 RoidNet'
    st, d = call('POST', '/v1/appStoreVersions', {'data': {
        'type': 'appStoreVersions',
        'attributes': {'platform': 'IOS', 'versionString': VERSION,
                       'releaseType': 'AFTER_APPROVAL',
                       'copyright': copyright_},
        'relationships': {'app': {'data': {'type': 'apps', 'id': app}}}}})
    print('CREATE_VERSION', VERSION, st)
    if st >= 300:
        blocker(f'create version {VERSION} failed: {err_summary(d)}')
        return None
    return d['data']


def patch_version(target, live):
    a = target['attributes']
    attrs = {}
    if a.get('releaseType') != 'AFTER_APPROVAL':
        attrs['releaseType'] = 'AFTER_APPROVAL'
    if not a.get('copyright'):
        attrs['copyright'] = ((live or {}).get('attributes') or {}) \
            .get('copyright') or '2026 RoidNet'
    if attrs:
        st, d = call('PATCH', f"/v1/appStoreVersions/{target['id']}",
                     {'data': {'type': 'appStoreVersions',
                               'id': target['id'], 'attributes': attrs}})
        print('PATCH_VERSION', attrs, st)
        if st >= 300:
            blocker(f'version patch failed: {err_summary(d)}')


def with_footer(desc, locale):
    desc = (desc or '').rstrip()
    footer = FOOTERS.get(locale, FOOTERS['en-US'])
    if TERMS_URL in desc and PRIVACY_URL in desc:
        return desc
    return desc + footer


def ensure_version_locs(target, live):
    live_locs = {l['attributes'].get('locale'): l
                 for l in version_locs(live['id'])} if live else {}
    target_locs = {l['attributes'].get('locale'): l
                   for l in version_locs(target['id'])}
    for locale in sorted(live_locs or WHATS_NEW):
        src = (live_locs.get(locale) or {}).get('attributes') or {}
        loc = target_locs.get(locale)
        if loc is None:
            st, d = call('POST', '/v1/appStoreVersionLocalizations',
                         {'data': {
                             'type': 'appStoreVersionLocalizations',
                             'attributes': {'locale': locale},
                             'relationships': {'appStoreVersion': {'data': {
                                 'type': 'appStoreVersions',
                                 'id': target['id']}}}}})
            print('CREATE_VERSION_LOC', locale, st)
            if st >= 300:
                blocker(f'create loc {locale} failed: {err_summary(d)}')
                continue
            loc = d['data']
            target_locs[locale] = loc
        cur = loc['attributes']
        want = {
            'description': with_footer(
                cur.get('description') or src.get('description'), locale),
            'keywords': cur.get('keywords') or src.get('keywords'),
            'supportUrl': cur.get('supportUrl') or src.get('supportUrl')
            or SUPPORT_URL,
            'marketingUrl': cur.get('marketingUrl')
            or src.get('marketingUrl') or SUPPORT_URL,
            'promotionalText': cur.get('promotionalText')
            or src.get('promotionalText'),
            'whatsNew': WHATS_NEW.get(locale) or cur.get('whatsNew'),
        }
        attrs = {k: v for k, v in want.items()
                 if v and cur.get(k) != v}
        if attrs:
            st, d = call('PATCH',
                         f"/v1/appStoreVersionLocalizations/{loc['id']}",
                         {'data': {'type': 'appStoreVersionLocalizations',
                                   'id': loc['id'], 'attributes': attrs}})
            print('PATCH_VERSION_LOC', locale, sorted(attrs), st)
            if st >= 300:
                blocker(f'loc patch {locale} failed: {err_summary(d)}')
    return target_locs


def ensure_appinfo_locs(app):
    infos = app_infos(app)
    editable = [(ai, locs) for ai, locs in infos
                if ai['attributes'].get('appStoreState') in EDITABLE]
    if not editable:
        blocker('no editable appInfo; subtitle/privacyUrl cannot be set '
                'until an editable version/appInfo exists')
        return
    ai, locs = editable[0]
    by_locale = {l['attributes'].get('locale'): l for l in locs}
    # Only locales the app already lists in (ar-SA); creating a brand-new
    # store locale needs a name/description/screenshots decision, not a
    # silent side effect of prepare.
    known = {l['attributes'].get('locale')
             for _ai, ls in infos for l in ls}
    names = {l['attributes'].get('locale'): l['attributes'].get('name')
             for _ai, ls in infos for l in ls}
    for locale in sorted(known):
        subtitle = SUBTITLES.get(locale, '')
        loc = by_locale.get(locale)
        if loc is None:
            st, d = call('POST', '/v1/appInfoLocalizations', {'data': {
                'type': 'appInfoLocalizations',
                'attributes': {'locale': locale, 'subtitle': subtitle,
                               'name': names.get(locale),
                               'privacyPolicyUrl': PRIVACY_URL},
                'relationships': {'appInfo': {'data': {
                    'type': 'appInfos', 'id': ai['id']}}}}})
            print('CREATE_APPINFO_LOC', locale, st)
            if st >= 300:
                blocker(f'appInfo loc {locale} create failed: '
                        f'{err_summary(d)}')
            continue
        cur = loc['attributes']
        attrs = {}
        if subtitle and not cur.get('subtitle'):
            attrs['subtitle'] = subtitle
        if cur.get('privacyPolicyUrl') != PRIVACY_URL:
            attrs['privacyPolicyUrl'] = PRIVACY_URL
        if attrs:
            st, d = call('PATCH', f"/v1/appInfoLocalizations/{loc['id']}",
                         {'data': {'type': 'appInfoLocalizations',
                                   'id': loc['id'], 'attributes': attrs}})
            print('PATCH_APPINFO_LOC', locale, attrs, st)
            if st >= 300:
                blocker(f'appInfo loc {locale} patch failed: '
                        f'{err_summary(d)}')


def upload_asset(create_path, typ, rel, raw, filename):
    """Reserve/upload/commit one ASC asset; returns new id or None."""
    st, d = call('POST', create_path, {'data': {
        'type': typ,
        'attributes': {'fileName': filename, 'fileSize': len(raw)},
        'relationships': rel}})
    if st >= 300:
        print('ASSET_RESERVE_FAILED', create_path, err_summary(d))
        return None
    aid = d['data']['id']
    for op in d['data']['attributes'].get('uploadOperations') or []:
        hdrs = {h['name']: h['value']
                for h in op.get('requestHeaders') or []}
        chunk = raw[op['offset']:op['offset'] + op['length']]
        r = requests.request(op['method'], op['url'], headers=hdrs,
                             data=chunk, timeout=300)
        print(' ASSET_UPLOAD_PART', op['offset'], op['length'],
              r.status_code)
        if r.status_code >= 300:
            return None
    st, d = call('PATCH', f'{create_path}/{aid}', {'data': {
        'type': typ, 'id': aid,
        'attributes': {'uploaded': True,
                       'sourceFileChecksum': hashlib.md5(raw).hexdigest()}}})
    print(' ASSET_COMMIT', aid, st)
    return aid if st < 300 else None


def ensure_screenshots(target, live, target_locs):
    """Apple usually carries sets to a new version; copy any missing
    display type from the live version's own complete assets."""
    if not live:
        return
    live_locs = {l['attributes'].get('locale'): l
                 for l in version_locs(live['id'])}
    for locale, loc in target_locs.items():
        src_loc = live_locs.get(locale)
        if not src_loc:
            continue
        have = {t: (c, n) for t, c, n, _, _ in shot_summary(loc['id'])}
        for dtype, complete, total, _sid, shots in \
                shot_summary(src_loc['id']):
            if complete == 0:
                continue
            if have.get(dtype, (0, 0))[1] > 0:
                print('SHOTS_PRESENT', locale, dtype, have[dtype])
                continue
            print('SHOTS_COPY', locale, dtype, complete, 'from live')
            st, d = call('POST', '/v1/appScreenshotSets', {'data': {
                'type': 'appScreenshotSets',
                'attributes': {'screenshotDisplayType': dtype},
                'relationships': {'appStoreVersionLocalization': {'data': {
                    'type': 'appStoreVersionLocalizations',
                    'id': loc['id']}}}}})
            if st >= 300:
                blocker(f'screenshot set {locale}/{dtype} create failed: '
                        f'{err_summary(d)}')
                continue
            set_id = d['data']['id']
            for i, shot in enumerate(shots, 1):
                ia = shot['attributes'].get('imageAsset') or {}
                if ((shot['attributes'].get('assetDeliveryState') or {})
                        .get('state') != 'COMPLETE'):
                    continue
                url = (ia.get('templateUrl') or '') \
                    .replace('{w}', str(ia.get('width'))) \
                    .replace('{h}', str(ia.get('height'))) \
                    .replace('{c}', '').replace('{f}', 'png')
                raw = requests.get(url, timeout=180).content
                nid = upload_asset(
                    '/v1/appScreenshots', 'appScreenshots',
                    {'appScreenshotSet': {'data': {
                        'type': 'appScreenshotSets', 'id': set_id}}},
                    raw, f'{i:02d}.png')
                if not nid:
                    blocker(f'screenshot copy {locale}/{dtype} #{i} '
                            'failed')
            for _ in range(20):
                summary = {t: (c, n) for t, c, n, _, _
                           in shot_summary(loc['id'])}
                if summary.get(dtype, (0, 0))[0] >= complete:
                    break
                time.sleep(15)
            print('SHOTS_AFTER_COPY', locale, dtype,
                  summary.get(dtype))


def ensure_review_detail(target, live):
    st, rd = call('GET',
                  f"/v1/appStoreVersions/{target['id']}"
                  '/appStoreReviewDetail')
    detail = rd.get('data')
    contact = {}
    if live:
        st2, lrd = call('GET', f"/v1/appStoreVersions/{live['id']}"
                               '/appStoreReviewDetail')
        la = (lrd.get('data') or {}).get('attributes') or {}
        contact = {k: la.get(k) for k in
                   ('contactFirstName', 'contactLastName', 'contactEmail')
                   if la.get(k)}
    attrs = {'notes': REVIEW_NOTES, 'contactPhone': CONTACT_PHONE,
             'demoAccountRequired': False,
             'contactEmail': contact.get('contactEmail') or CONTACT_EMAIL}
    if detail:
        cur = detail['attributes']
        send = {k: v for k, v in attrs.items() if cur.get(k) != v}
        if send:
            st, d = call('PATCH',
                         f"/v1/appStoreReviewDetails/{detail['id']}",
                         {'data': {'type': 'appStoreReviewDetails',
                                   'id': detail['id'],
                                   'attributes': send}})
            print('PATCH_REVIEW_DETAIL', sorted(send), st)
            if st >= 300:
                blocker(f'review detail patch failed: {err_summary(d)}')
        else:
            print('REVIEW_DETAIL already complete')
        return
    if not (contact.get('contactFirstName')
            and contact.get('contactLastName')):
        blocker('no review detail and no contact name to copy from the '
                'live version; refusing to invent a contact name')
        return
    attrs.update(contact)
    st, d = call('POST', '/v1/appStoreReviewDetails', {'data': {
        'type': 'appStoreReviewDetails', 'attributes': attrs,
        'relationships': {'appStoreVersion': {'data': {
            'type': 'appStoreVersions', 'id': target['id']}}}}})
    print('CREATE_REVIEW_DETAIL', st)
    if st >= 300:
        blocker(f'review detail create failed: {err_summary(d)}')


def ensure_build(app, target):
    builds = load_builds(app)
    match = next((b for b in builds
                  if str(b['attributes'].get('version')) == str(BUILD)
                  and not b['attributes'].get('expired')), None)
    if not match:
        note_pending(f'build {BUILD} not uploaded yet; attach runs on '
                     'the next prepare after upload')
        return None
    state = match['attributes'].get('processingState')
    if state != 'VALID':
        note_pending(f'build {BUILD} processingState={state}; attach '
                     'when VALID')
        return match
    st, bd = call('GET', f"/v1/appStoreVersions/{target['id']}/build")
    attached = (bd.get('data') or {}).get('id')
    if attached != match['id']:
        st, d = call('PATCH',
                     f"/v1/appStoreVersions/{target['id']}"
                     '/relationships/build',
                     {'data': {'type': 'builds', 'id': match['id']}})
        print('ATTACH_BUILD', BUILD, match['id'], st)
        if st >= 300:
            blocker(f'attach build failed: {err_summary(d)}')
    else:
        print('BUILD already attached', BUILD)
    if match['attributes'].get('usesNonExemptEncryption') is not False:
        st, d = call('PATCH', f"/v1/builds/{match['id']}", {'data': {
            'type': 'builds', 'id': match['id'],
            'attributes': {'usesNonExemptEncryption': False}}})
        print('BUILD_ENCRYPTION_FALSE', st)
        if st >= 300:
            blocker(f'export compliance patch failed: {err_summary(d)}')
    return match


def ensure_territories(app):
    _avid, rows = territories(app)
    if not rows:
        blocker('app availability missing entirely')
        return rows
    for code in sorted(c for c, r in rows.items() if not r['available']):
        st, d = call('PATCH',
                     f"/v1/territoryAvailabilities/{rows[code]['row_id']}",
                     {'data': {'type': 'territoryAvailabilities',
                               'id': rows[code]['row_id'],
                               'attributes': {'available': True}}})
        print('TERRITORY_RESTORE', code, st)
        if st >= 300:
            extra = (' Mainland China compliance forms (SECURITYASF395E '
                     'Security Assessment / AIGENERATEFD1DE AIGC) are '
                     'owner-only in App Store Connect; territory stays '
                     'unavailable until Muhammad completes them or '
                     'explicitly accepts 174/175.'
                     if code == 'CHN' else '')
            blocker(f'territory {code} restore refused: '
                    f'{err_summary(d)}.{extra}')
    _avid, rows = territories(app)
    return rows


def image_dims(raw):
    if raw[:8] == b'\x89PNG\r\n\x1a\n' and len(raw) > 24:
        return struct.unpack('>II', raw[16:24])
    if raw[:2] == b'\xff\xd8':
        i = 2
        while i + 9 < len(raw):
            if raw[i] != 0xFF:
                i += 1
                continue
            marker = raw[i + 1]
            length = struct.unpack('>H', raw[i + 2:i + 4])[0]
            if marker in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack('>HH', raw[i + 5:i + 9])
                return w, h
            i += 2 + length
    return None


def ensure_iap(app, state):
    if not state:
        return state
    iap = state['iap']
    iid = iap['id']
    if not (iap['attributes'].get('reviewNote') or '').strip():
        st, d = call('PATCH', f'/v2/inAppPurchases/{iid}', {'data': {
            'type': 'inAppPurchases', 'id': iid, 'attributes': {
                'reviewNote': 'One-time purchase that removes all ads '
                              'forever. All Hajj and Umrah content is '
                              'fully free; nothing is locked. No account '
                              'needed. Entry on home screen and in '
                              'Settings; RevenueCat validates purchase '
                              'and restore.'}}})
        print('IAP_REVIEW_NOTE_PATCH', st)
        if st >= 300:
            blocker(f'IAP review note patch failed: {err_summary(d)}')
    have = {l['attributes'].get('locale') for l in state['locs']}
    missing = [loc for loc in IAP_LOCS if loc not in have]
    if missing and state['versions']:
        for locale in missing:
            name, desc = IAP_LOCS[locale]
            st, d = call('POST', '/v2/inAppPurchaseLocalizations',
                         {'data': {
                             'type': 'inAppPurchaseLocalizations',
                             'attributes': {'locale': locale, 'name': name,
                                            'description': desc},
                             'relationships': {'version': {'data': {
                                 'type': 'inAppPurchaseVersions',
                                 'id': state['versions'][0]['id']}}}}})
            print('IAP_LOC_CREATE', locale, st)
            if st >= 300:
                blocker(f'IAP loc {locale} failed: {err_summary(d)}')
    all_terrs = [t['id'] for t in getall('/v1/territories',
                                         **{'limit': 200})]
    if not state['avail_id']:
        st, d = call('POST', '/v1/inAppPurchaseAvailabilities', {'data': {
            'type': 'inAppPurchaseAvailabilities',
            'attributes': {'availableInNewTerritories': True},
            'relationships': {
                'inAppPurchase': {'data': {'type': 'inAppPurchases',
                                           'id': iid}},
                'availableTerritories': {'data': [
                    {'type': 'territories', 'id': t}
                    for t in all_terrs]}}}})
        print('IAP_AVAIL_CREATE', st, len(all_terrs))
        if st >= 300:
            blocker(f'IAP availability create failed: {err_summary(d)}')
    else:
        missing_t = [t for t in all_terrs
                     if t not in set(state['avail_terrs'])]
        if missing_t:
            st, d = call('POST', f"/v1/inAppPurchaseAvailabilities/"
                                 f"{state['avail_id']}/relationships/"
                                 'availableTerritories',
                         {'data': [{'type': 'territories', 'id': t}
                                   for t in missing_t]})
            print('IAP_AVAIL_ADD_TERRITORIES', missing_t, st)
            if st >= 300:
                blocker(f'IAP availability add failed: '
                        f'{err_summary(d)}')
    if usa_price(state) != IAP_USA_PRICE:
        pp = None
        for p in getall(f'/v2/inAppPurchases/{iid}/pricePoints',
                        **{'filter[territory]': 'USA', 'limit': 200}):
            if p['attributes'].get('customerPrice') == IAP_USA_PRICE:
                pp = p['id']
                break
        print('IAP_PRICE_POINT_USA', IAP_USA_PRICE, pp)
        if not pp:
            blocker(f'no USA price point at {IAP_USA_PRICE}')
        else:
            st, d = call('POST', '/v1/inAppPurchasePriceSchedules',
                         {'data': {
                             'type': 'inAppPurchasePriceSchedules',
                             'relationships': {
                                 'inAppPurchase': {'data': {
                                     'type': 'inAppPurchases', 'id': iid}},
                                 'baseTerritory': {'data': {
                                     'type': 'territories', 'id': 'USA'}},
                                 'manualPrices': {'data': [{
                                     'type': 'inAppPurchasePrices',
                                     'id': '${price1}'}]}}},
                          'included': [{
                              'type': 'inAppPurchasePrices',
                              'id': '${price1}',
                              'attributes': {'startDate': None},
                              'relationships': {
                                  'inAppPurchasePricePoint': {'data': {
                                      'type': 'inAppPurchasePricePoints',
                                      'id': pp}},
                                  'territory': {'data': {
                                      'type': 'territories',
                                      'id': 'USA'}}}}]})
            print('IAP_PRICE_SCHEDULE_CREATE', st)
            if st >= 300:
                blocker(f'IAP price schedule failed: {err_summary(d)}')
    shot = state['shot'] or {}
    shot_state = ((shot.get('attributes') or {})
                  .get('assetDeliveryState') or {}).get('state')
    if shot_state == 'COMPLETE':
        print('IAP_REVIEW_SCREENSHOT already COMPLETE')
    else:
        if shot.get('id') and shot_state == 'FAILED':
            st, _d = call('DELETE', '/v1/inAppPurchaseAppStoreReview'
                                    f"Screenshots/{shot['id']}")
            print('IAP_SHOT_DELETE_FAILED', st)
        raw = None
        if SHOT_PATH:
            with open(SHOT_PATH, 'rb') as fh:
                raw = fh.read()
            print('IAP_SHOT_SOURCE path', SHOT_PATH, len(raw))
        elif SHOT_URL:
            raw = requests.get(SHOT_URL, timeout=180).content
            print('IAP_SHOT_SOURCE url', SHOT_URL, len(raw))
        if not raw:
            blocker('IAP review screenshot missing and no '
                    'iap_screenshot_path/url input provided; supply a '
                    'real paywall/remove-ads screen capture')
        else:
            dims = image_dims(raw)
            print('IAP_SHOT_DIMS', dims)
            if dims not in SHOT_DIMS:
                blocker(f'IAP review screenshot dims {dims} not an '
                        f'accepted iPhone size {sorted(SHOT_DIMS)}')
            else:
                nid = upload_asset(
                    '/v1/inAppPurchaseAppStoreReviewScreenshots',
                    'inAppPurchaseAppStoreReviewScreenshots',
                    {'inAppPurchaseV2': {'data': {
                        'type': 'inAppPurchases', 'id': iid}}},
                    raw, 'remove_ads_review.png')
                if not nid:
                    blocker('IAP review screenshot upload failed')
                else:
                    for _ in range(20):
                        st, d = call('GET', f'/v2/inAppPurchases/{iid}'
                                            '/appStoreReviewScreenshot')
                        state_now = (((d.get('data') or {})
                                      .get('attributes') or {})
                                     .get('assetDeliveryState') or {}) \
                            .get('state')
                        print('IAP_SHOT_POLL', state_now)
                        if state_now in ('COMPLETE', 'FAILED'):
                            break
                        time.sleep(15)
                    if state_now != 'COMPLETE':
                        blocker(f'IAP review screenshot state '
                                f'{state_now}, not COMPLETE')
    return iap_state(app)


def prepare(app):
    _versions, live, target = load_versions(app)
    if not live:
        blocker('no READY_FOR_SALE live version to copy from')
    target = ensure_version(app, live, target)
    if not target:
        return 1
    if target['attributes'].get('appStoreState') not in EDITABLE:
        blocker(f"target {VERSION} state "
                f"{target['attributes'].get('appStoreState')} is not "
                'editable; prepare writes skipped')
        return 1
    patch_version(target, live)
    target_locs = ensure_version_locs(target, live)
    ensure_appinfo_locs(app)
    ensure_screenshots(target, live, target_locs)
    ensure_review_detail(target, live)
    ensure_build(app, target)
    ensure_territories(app)
    ensure_iap(app, iap_state(app))
    print('--- READBACK')
    _v, _l, target = load_versions(app)
    if target:
        inspect_version(target, 'TARGET')
    app_infos(app)
    territories(app)
    print('PREPARE_DONE blockers=', blockers, 'pending=', pending)
    return 1 if blockers else 0


# ---------------------------------------------------------------- submit

def submit(app):
    _versions, live, target = load_versions(app)
    if not target:
        blocker(f'version {VERSION} absent; run prepare first')
        return 1
    state = target['attributes'].get('appStoreState')
    if state in ('WAITING_FOR_REVIEW', 'IN_REVIEW'):
        print('ALREADY_SUBMITTED', VERSION, state,
              'releaseType=', target['attributes'].get('releaseType'))
        submissions(app)
        return 0
    if state not in EDITABLE:
        blocker(f'target state {state} not editable/submittable')
        return 1
    info = inspect_version(target, 'TARGET')
    if target['attributes'].get('releaseType') != 'AFTER_APPROVAL':
        patch_version(target, live)
    attached = info['attached_build']
    ba = attached.get('attributes') or {}
    if not attached.get('id') or ba.get('processingState') != 'VALID' \
            or str(ba.get('version')) != str(BUILD):
        blocker(f'attached build is {ba.get("version")}/'
                f'{ba.get("processingState")}, need VALID {BUILD}; '
                'run prepare after upload')
    rd = (info['review_detail'] or {}).get('attributes') or {}
    if len(rd.get('notes') or '') < 500:
        blocker('review notes missing/thin; run prepare')
    if rd.get('contactPhone') != CONTACT_PHONE:
        blocker(f"review contact phone {rd.get('contactPhone')} != "
                f'{CONTACT_PHONE}; run prepare')
    for loc in info['locs']:
        la = loc['attributes']
        desc = la.get('description') or ''
        if TERMS_URL not in desc or PRIVACY_URL not in desc:
            blocker(f"{la.get('locale')} description footer missing")
        summary = shot_summary(loc['id'])
        complete = sum(c for _t, c, _n, _s, _sh in summary)
        incomplete = sum(n - c for _t, c, n, _s, _sh in summary)
        print('SUBMIT_SHOTS', la.get('locale'), summary and
              [(t, c, n) for t, c, n, _s, _sh in summary])
        if complete < 10 or incomplete:
            blocker(f"{la.get('locale')} screenshots complete="
                    f'{complete} incomplete={incomplete}')
    infos = app_infos(app)
    editable_infos = [(ai, locs) for ai, locs in infos
                      if ai['attributes'].get('appStoreState')
                      in EDITABLE]
    check_infos = editable_infos or infos
    for _ai, locs in check_infos[:1]:
        for loc in locs:
            la = loc['attributes']
            if not la.get('subtitle') \
                    or la.get('privacyPolicyUrl') != PRIVACY_URL:
                blocker(f"appInfo {la.get('locale')} subtitle/privacy "
                        'incomplete; run prepare')
    _avid, rows = territories(app)
    avail = sum(1 for r in rows.values() if r['available'])
    if avail != len(rows) or len(rows) != 175:
        msg = (f'territories {avail}/{len(rows)} unavailable='
               f"{sorted(c for c, r in rows.items() if not r['available'])}")
        if ALLOW_TERRITORY_GAP:
            print('TERRITORY_GAP_EXPLICITLY_ACCEPTED', msg)
        else:
            blocker(msg + '; run prepare, complete any owner-only '
                          'compliance form, or explicitly accept the '
                          'gap with allow_territory_gap')
    iap = iap_state(app)
    if iap:
        if usa_price(iap) != IAP_USA_PRICE:
            blocker(f"IAP USA price {usa_price(iap)} != {IAP_USA_PRICE}")
        if not iap['avail_id'] or len(iap['avail_terrs']) < 175:
            blocker(f"IAP availability territories "
                    f"{len(iap['avail_terrs'])}/175")
        shot_state = (((iap['shot'] or {}).get('attributes') or {})
                      .get('assetDeliveryState') or {}).get('state')
        if shot_state != 'COMPLETE':
            blocker(f'IAP review screenshot state {shot_state}')
        ivs = [iv for iv in iap['versions']
               if iv['attributes'].get('state')
               not in ('APPROVED', 'REJECTED')]
        if not ivs:
            # IAP already APPROVED (live): submit the app version only.
            print('IAP_ALREADY_APPROVED version-only submission')
    else:
        ivs = []
    if blockers:
        print('SUBMIT_REFUSED blockers=', blockers)
        return 1
    items = [('appStoreVersion', target['id'], VERSION)]
    if ivs:
        items.append(('inAppPurchaseVersion', ivs[0]['id'],
                      IAP_PRODUCT_ID))
    subs = submissions(app)
    drafts = [s for s in subs
              if s['attributes'].get('state') == 'READY_FOR_REVIEW']
    sub_id = None
    for s in drafts:
        st, d = call('GET', f"/v1/reviewSubmissions/{s['id']}/items",
                     **{'limit': 50})
        if len(d.get('data') or []) == 0 and sub_id:
            st, _d = call('DELETE', f"/v1/reviewSubmissions/{s['id']}")
            print('DELETE_EMPTY_DRAFT', s['id'], st)
        elif not sub_id:
            sub_id = s['id']
            print('REUSE_DRAFT', sub_id)
    if not sub_id:
        st, d = call('POST', '/v1/reviewSubmissions', {'data': {
            'type': 'reviewSubmissions',
            'attributes': {'platform': 'IOS'},
            'relationships': {'app': {'data': {'type': 'apps',
                                               'id': app}}}}})
        print('CREATE_SUBMISSION', st)
        if st >= 300:
            blocker(f'create submission failed: {err_summary(d)}')
            return 1
        sub_id = d['data']['id']
    for kind, rid, label in items:
        st, d = call('POST', '/v1/reviewSubmissionItems', {'data': {
            'type': 'reviewSubmissionItems',
            'relationships': {
                'reviewSubmission': {'data': {
                    'type': 'reviewSubmissions', 'id': sub_id}},
                kind: {'data': {'type': kind + 's', 'id': rid}}}}})
        print('ADD_ITEM', kind, label, st,
              err_summary(d) if st >= 300 else '')
        if st >= 300 and 'already' not in err_summary(d).lower():
            blocker(f'add {kind} failed: {err_summary(d)}')
    if blockers:
        print('SUBMIT_REFUSED_AFTER_ITEMS blockers=', blockers,
              'draft kept', sub_id)
        return 1
    st, d = call('PATCH', f'/v1/reviewSubmissions/{sub_id}', {'data': {
        'type': 'reviewSubmissions', 'id': sub_id,
        'attributes': {'submitted': True}}})
    print('SUBMIT_PATCH', st, err_summary(d) if st >= 300 else '')
    if st >= 300:
        blocker(f'submit patch failed: {err_summary(d)}')
        return 1
    for _ in range(12):
        st, d = call('GET', f"/v1/appStoreVersions/{target['id']}")
        va = (d.get('data') or {}).get('attributes') or {}
        print('READBACK_VERSION', va.get('versionString'),
              va.get('appStoreState'),
              'releaseType=', va.get('releaseType'))
        if va.get('appStoreState') == 'WAITING_FOR_REVIEW':
            break
        time.sleep(10)
    st, d = call('GET', f'/v1/reviewSubmissions/{sub_id}')
    print('READBACK_SUBMISSION', sub_id,
          (d.get('data') or {}).get('attributes'))
    submissions(app)
    ok = va.get('appStoreState') == 'WAITING_FOR_REVIEW' \
        and va.get('releaseType') == 'AFTER_APPROVAL'
    print('SUBMIT_DONE', 'WAITING_FOR_REVIEW' if ok else 'UNCONFIRMED',
          'submission=', sub_id)
    return 0 if ok else 1


# ---------------------------------------------------------------- inspect

def inspect(app):
    _versions, live, target = load_versions(app)
    load_builds(app)
    app_infos(app)
    _avid, rows = territories(app)
    if live:
        inspect_version(live, 'LIVE')
    if target:
        inspect_version(target, 'TARGET')
    else:
        note_pending(f'version {VERSION} absent; prepare will create it')
    iap = iap_state(app)
    submissions(app)
    st, d = call('GET', f'/v1/apps/{app}/assetLibrary')
    lid = (d.get('data') or {}).get('id')
    print('ASSET_LIBRARY', st, lid)
    if lid:
        assets = getall(f'/v1/appAssetLibraries/{lid}/images',
                        **{'limit': 200})
        creative = [a for a in assets
                    if (a.get('attributes') or {}).get('category')
                    == 'CREATIVE_ASSETS']
        print(' ASSETS total=', len(assets), 'creative=', len(creative))
    unavail = sorted(c for c, r in rows.items() if not r['available'])
    shot_attrs = ((iap or {}).get('shot') or {}).get('attributes') or {}
    shot_state = (shot_attrs.get('assetDeliveryState') or {}).get('state')
    print('INSPECT_SUMMARY target_present=', target is not None,
          'territories_unavailable=', unavail,
          'iap_usa_price=', usa_price(iap),
          'iap_avail_territories=',
          len(iap['avail_terrs']) if iap else None,
          'iap_shot_state=', shot_state,
          'blockers=', blockers, 'pending=', pending)
    return 0


def main():
    assert MODE in ('inspect', 'prepare', 'submit'), MODE
    print('MODE', MODE, 'version=', VERSION, 'build=', BUILD,
          'bundle=', BUNDLE)
    app = load_app()
    if MODE == 'inspect':
        return inspect(app)
    if MODE == 'prepare':
        return prepare(app)
    return submit(app)


if __name__ == '__main__':
    sys.exit(main())
