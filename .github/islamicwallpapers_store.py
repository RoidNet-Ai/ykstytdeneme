#!/usr/bin/env python3
"""islamicwallpapers listing/product fix (omar2-audit #38). Guarded to one app.
Modes: inspect (read-only) | apply (Play+Apple listing texts, remove-ads product
create if missing) | verify (read-only read-back).
Never touches ads code, never submits/withdraws an Apple version, never creates
a RevenueCat project (app uses direct in_app_purchase, no RC SDK in code).
Play listing edit is committed with changesNotSentForReview=false (explicit send).
"""
import base64, json, os, sys, time, urllib.error, urllib.parse, urllib.request

PKG = "com.roidnet.islamicwallpapers"
MODE = sys.argv[1] if len(sys.argv) > 1 else "inspect"
assert MODE in ("inspect", "apply", "verify", "product"), MODE
ASC = "https://api.appstoreconnect.apple.com"
ASC_KEY_ID = os.environ.get("ASC_KEY_ID", "XNCL6YSP92")
ASC_ISSUER_ID = os.environ.get("ASC_ISSUER_ID", "b2ce6a35-e81a-49bf-8d70-71266b8ae739")

def http(method, url, token=None, body=None, headers=None):
    h = dict(headers or {})
    if token: h["Authorization"] = "Bearer " + token
    data = None
    if body is not None:
        data = json.dumps(body).encode(); h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            b = r.read()
            return r.status, (json.loads(b or b"{}") if b else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        if e.code == 429:
            print("THROTTLE 429", url.split("?")[0]); raise SystemExit(2)
        try: return e.code, json.loads(raw or "{}")
        except Exception: return e.code, {"raw": raw[:800]}

def b64url(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()

def asc_token():
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    now = int(time.time())
    header = b64url(json.dumps({"alg": "ES256", "kid": ASC_KEY_ID, "typ": "JWT"}).encode())
    claim = b64url(json.dumps({"iss": ASC_ISSUER_ID, "iat": now, "exp": now + 1200,
                               "aud": "appstoreconnect-v1"}).encode())
    pem = os.environ["ASC_KEY_P8"].strip()
    if "BEGIN" not in pem:
        pem = "-----BEGIN PRIVATE KEY-----\n" + pem + "\n-----END PRIVATE KEY-----"
    key = serialization.load_pem_private_key(pem.encode(), None)
    der = key.sign(f"{header}.{claim}".encode(), ec.ECDSA(hashes.SHA256()))
    r, s = utils.decode_dss_signature(der)
    sig = r.to_bytes(32, "big") + s.to_bytes(32, "big")
    return f"{header}.{claim}.{b64url(sig)}"

def play_token():
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request as GReq
    raw = os.environ.get("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON") or os.environ.get("FIREBASE_SA_JSON")
    creds = service_account.Credentials.from_service_account_info(
        json.loads(raw), scopes=["https://www.googleapis.com/auth/androidpublisher"])
    creds.refresh(GReq())
    return creds.token

PLAY = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/" + PKG
PLAY2 = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/" + PKG

# ---------------------------------------------------------------- Play read
def play_read(pt):
    st, edit = http("POST", PLAY + "/edits", pt, {})
    print("PLAY_EDIT_INSERT", st); assert st == 200, edit
    eid = edit["id"]
    try:
        st, d = http("GET", f"{PLAY}/edits/{eid}/details", pt)
        print("PLAY_DETAILS", st, json.dumps(d, ensure_ascii=False)[:600])
        st, d = http("GET", f"{PLAY}/edits/{eid}/listings", pt)
        print("PLAY_LISTINGS_STATUS", st)
        for item in d.get("listings") or []:
            print("=== PLAY LISTING", item.get("language"))
            print("TITLE:", item.get("title"))
            print("SHORT:", item.get("shortDescription"))
            print("FULL:\n" + (item.get("fullDescription") or ""))
            print("=== END PLAY LISTING", item.get("language"))
        st, d = http("GET", f"{PLAY}/edits/{eid}/tracks", pt)
        for t in d.get("tracks") or []:
            for rel in t.get("releases") or []:
                print("PLAY_TRACK", t.get("track"), rel.get("name"), rel.get("status"),
                      rel.get("versionCodes"))
    finally:
        st, _ = http("DELETE", f"{PLAY}/edits/{eid}", pt)
        print("PLAY_READ_EDIT_DELETED", st)
    st, d = http("GET", PLAY + "/subscriptions", pt)
    print("PLAY_SUBSCRIPTIONS", st)
    for s in d.get("subscriptions") or []:
        print(" PLAY_SUB", s.get("productId"))
        for bp in s.get("basePlans") or []:
            us = [c for c in bp.get("regionalConfigs") or [] if c.get("regionCode") == "US"]
            print("   basePlan", bp.get("basePlanId"), bp.get("state"),
                  json.dumps(us, ensure_ascii=False)[:300])
    st, d = http("GET", PLAY + "/oneTimeProducts", pt)
    print("PLAY_ONETIME", st, json.dumps(d, ensure_ascii=False)[:2000])

# ---------------------------------------------------------------- Apple read
def apple_read(at):
    st, d = http("GET", ASC + "/v1/apps?filter[bundleId]=" + PKG, at)
    print("ASC_APP", st)
    assert st == 200 and d.get("data"), d
    app = d["data"][0]; app_id = app["id"]
    print("ASC_APP_ID", app_id, app["attributes"].get("name"),
          app["attributes"].get("primaryLocale"))
    st, d = http("GET", f"{ASC}/v1/apps/{app_id}/appStoreVersions?limit=5", at)
    versions = d.get("data") or []
    for v in versions:
        a = v["attributes"]
        print("ASC_VERSION", v["id"], a.get("versionString"), a.get("appStoreState"),
              a.get("releaseType"), a.get("createdDate"))
    for v in versions[:2]:
        st, d = http("GET", f"{ASC}/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=20", at)
        for loc in d.get("data") or []:
            a = loc["attributes"]
            print("=== ASC LOC", v["attributes"].get("versionString"), a.get("locale"), loc["id"])
            print("DESC:\n" + (a.get("description") or ""))
            print("PROMO:", a.get("promotionalText"))
            print("KEYWORDS:", a.get("keywords"))
            print("SUPPORT:", a.get("supportUrl"), "MARKETING:", a.get("marketingUrl"))
            print("=== END ASC LOC", a.get("locale"))
    st, d = http("GET", f"{ASC}/v1/apps/{app_id}/inAppPurchasesV2?limit=200", at)
    print("ASC_IAP_LIST", st)
    for i in d.get("data") or []:
        a = i["attributes"]
        print(" ASC_IAP", i["id"], a.get("productId"), a.get("name"), a.get("state"),
              a.get("inAppPurchaseType"))
    st, d = http("GET", f"{ASC}/v1/apps/{app_id}/subscriptionGroups?limit=20", at)
    for g in d.get("data") or []:
        st2, d2 = http("GET", f"{ASC}/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50", at)
        for s in d2.get("data") or []:
            a = s["attributes"]
            print(" ASC_SUB", s["id"], a.get("productId"), a.get("name"), a.get("state"),
                  a.get("subscriptionPeriod"))
            st3, d3 = http("GET", f"{ASC}/v1/subscriptions/{s['id']}/prices?filter[territory]=USA&include=subscriptionPricePoint&limit=5", at)
            pts = {x["id"]: x["attributes"].get("customerPrice") for x in d3.get("included") or []}
            print("   USA prices", st3, [pts.get((p.get("relationships") or {}).get("subscriptionPricePoint", {}).get("data", {}).get("id")) for p in d3.get("data") or []])
    return app_id, versions

# ---------------------------------------------------------------- RC read
def rc_read():
    key = os.environ.get("REVENUECAT_DEV_KEY", "").strip()
    if not key:
        print("RC no key in env"); return
    st, d = http("GET", "https://api.revenuecat.com/v2/projects?limit=100", key)
    print("RC_PROJECTS", st, "count", len(d.get("items") or []))
    for p in d.get("items") or []:
        name = (p.get("name") or "")
        if "islamic" in name.lower() or "wallpaper" in name.lower():
            print(" RC_MATCH", p.get("id"), name)
            st2, d2 = http("GET", f"https://api.revenuecat.com/v2/projects/{p['id']}/apps?limit=20", key)
            for a in d2.get("items") or []:
                print("  RC_APP", a.get("id"), a.get("name"), a.get("type"),
                      (a.get("app_store") or {}).get("bundle_id"),
                      (a.get("play_store") or {}).get("package_name"))
            st3, d3 = http("GET", f"https://api.revenuecat.com/v2/projects/{p['id']}/products?limit=100", key)
            for pr in d3.get("items") or []:
                print("  RC_PRODUCT", pr.get("id"), pr.get("store_identifier"), pr.get("type"))

if MODE in ("inspect", "verify"):
    pt = play_token(); play_read(pt)
    at = asc_token(); apple_read(at)
    rc_read()
    print("DONE", MODE)

# ---------------------------------------------------------------- apply
REMOVE_ADS_ID = "com.roidnet.islamicwallpapers.remove_ads"
PLAY_LISTINGS = {
  "ar": {
    "language": "ar",
    "title": "خلفيات إسلامية فخمة | بدون نت",
    "shortDescription": "خلفيات إسلامية بجودة 4K تعمل بدون نت، مع صور رمضان والعيد والجمعة",
    "fullDescription": """خلفيات إسلامية جميلة لهاتفك، تعمل بدون اتصال بالإنترنت.

في التطبيق أكثر من 1000 خلفية بجودة عالية 4K، اختر منها ما يعجبك واجعلها خلفية لشاشة القفل أو الشاشة الرئيسية بضغطة واحدة.

ماذا ستجد في التطبيق؟
✅ خلفيات رمضان والعيد ويوم الجمعة
✅ صور مكة المكرمة والمدينة المنورة والمساجد
✅ آيات قرآنية وأدعية يومية
✅ خط عربي جميل وتصاميم هادئة بسيطة
✅ قسم المفضلة لحفظ الخلفيات التي تحبها
✅ حفظ الصورة في هاتفك أو مشاركتها مع من تحب

يعمل التطبيق بدون نت، فالخلفيات معك في أي وقت وأي مكان، ولا تحتاج إلى اتصال لتصفحها أو تعيينها.

الاشتراك في بريميوم يزيل الإعلانات ويفتح كل الخلفيات المدفوعة بدون حدود.

للدعم والتواصل: info@roidnet.com

شروط الاستخدام: https://roidnet.com/links/app-terms.html
سياسة الخصوصية: https://roidnet.com/links/app-privacy.html""",
  },
  "en-US": {
    "language": "en-US",
    "title": "Islamic Wallpapers Offline 4K",
    "shortDescription": "Islamic wallpapers in 4K that work offline. Ramadan, Eid and Jumuah images",
    "fullDescription": """Beautiful Islamic wallpapers for your phone, working fully offline.

The app has more than 1000 high-quality 4K wallpapers. Pick the one you like and set it as your lock screen or home screen wallpaper with one tap.

Inside the app:
✅ Ramadan, Eid and Jumuah wallpapers
✅ Makkah, Madinah and mosque photos
✅ Quran verses and daily dua
✅ Elegant Arabic calligraphy and calm, simple designs
✅ Favorites to keep the wallpapers you love
✅ Save any image to your phone or share it with family and friends

Everything works without internet, so your wallpapers are with you anytime and anywhere. No connection is needed to browse or set a wallpaper.

Premium removes all ads and unlocks the full premium collection without limits.

Support: info@roidnet.com

Terms of Use (EULA): https://roidnet.com/links/app-terms.html
Privacy Policy: https://roidnet.com/links/app-privacy.html""",
  },
}

def play_apply_listings(pt):
    for lang, item in PLAY_LISTINGS.items():
        assert len(item["title"]) <= 30, (lang, len(item["title"]))
        assert len(item["shortDescription"]) <= 80, (lang, len(item["shortDescription"]))
        assert len(item["fullDescription"]) <= 4000
        assert "2026" not in item["fullDescription"]
    st, edit = http("POST", PLAY + "/edits", pt, {})
    print("PLAY_APPLY_EDIT", st); assert st == 200, edit
    eid = edit["id"]
    for lang, item in PLAY_LISTINGS.items():
        st, d = http("PUT", f"{PLAY}/edits/{eid}/listings/{lang}", pt, item)
        print("PLAY_LISTING_PUT", lang, st, d.get("title") if st == 200 else json.dumps(d)[:500])
        assert st == 200, d
    st, d = http("POST", f"{PLAY}/edits/{eid}:validate", pt, {})
    print("PLAY_VALIDATE", st, "" if st == 200 else json.dumps(d)[:500]); assert st == 200, d
    st, d = http("POST", f"{PLAY}/edits/{eid}:commit?changesNotSentForReview=false", pt, {})
    print("PLAY_COMMIT_SEND_FOR_REVIEW", st, d.get("id") if st == 200 else json.dumps(d)[:800])
    assert st == 200, d

def play_create_remove_ads(pt):
    st, d = http("GET", f"{PLAY}/oneTimeProducts/{REMOVE_ADS_ID}", pt)
    print("PLAY_REMOVE_ADS_EXISTING", st)
    if st == 200:
        print("PLAY_REMOVE_ADS_ALREADY_EXISTS", json.dumps(d, ensure_ascii=False)[:800]); return
    st, conv = http("POST", PLAY + "/pricing:convertRegionPrices", pt,
                    {"price": {"currencyCode": "USD", "units": "1", "nanos": 990000000}})
    print("PLAY_CONVERT_PRICES", st, "regions", len(conv.get("convertedRegionPrices") or {}))
    assert st == 200, conv
    configs = []
    for region, info in (conv.get("convertedRegionPrices") or {}).items():
        price = info.get("price") or info
        configs.append({"regionCode": region, "price": price, "availability": "AVAILABLE"})
    if not any(c["regionCode"] == "US" for c in configs):
        configs.append({"regionCode": "US",
                        "price": {"currencyCode": "USD", "units": "1", "nanos": 990000000},
                        "availability": "AVAILABLE"})
    other = conv.get("convertedOtherRegionsPrice") or {}
    body = {"packageName": PKG, "productId": REMOVE_ADS_ID,
            "listings": [
                {"languageCode": "en-US", "title": "Remove Ads",
                 "description": "Remove all ads from Islamic Wallpapers forever with one payment."},
                {"languageCode": "ar", "title": "إزالة الإعلانات",
                 "description": "أزل كل الإعلانات من تطبيق خلفيات إسلامية للأبد بدفعة واحدة."}],
            "purchaseOptions": [{
                "purchaseOptionId": "buy",
                "buyOption": {"legacyCompatible": True},
                "regionalPricingAndAvailabilityConfigs": configs,
                "newRegionsConfig": {
                    "usdPrice": other.get("usdPrice", {"currencyCode": "USD", "units": "1", "nanos": 990000000}),
                    "eurPrice": other.get("eurPrice", {"currencyCode": "EUR", "units": "1", "nanos": 830000000}),
                    "availability": "AVAILABLE"}}]}
    st, d = http("POST", PLAY + "/oneTimeProducts:batchUpdate", pt,
                 {"requests": [{"oneTimeProduct": body,
                                "updateMask": "listings,purchaseOptions",
                                "regionsVersion": {"version": "2026/01"},
                                "allowMissing": True,
                                "latencyTolerance": "PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT"}]})
    print("PLAY_REMOVE_ADS_CREATE", st, json.dumps(d, ensure_ascii=False)[:1000])
    assert st == 200, d
    st, d = http("POST", f"{PLAY}/oneTimeProducts/{REMOVE_ADS_ID}/purchaseOptions:batchUpdateStates", pt,
                 {"requests": [{"activatePurchaseOptionRequest": {
                     "packageName": PKG, "productId": REMOVE_ADS_ID,
                     "purchaseOptionId": "buy"}}]})
    print("PLAY_REMOVE_ADS_ACTIVATE", st, json.dumps(d)[:500])

def apple_create_remove_ads(at, app_id):
    st, d = http("GET", f"{ASC}/v1/apps/{app_id}/inAppPurchasesV2?limit=200", at)
    for i in d.get("data") or []:
        if i["attributes"].get("productId") == REMOVE_ADS_ID:
            print("ASC_REMOVE_ADS_ALREADY_EXISTS", i["id"], i["attributes"].get("state")); return i["id"]
    body = {"data": {"type": "inAppPurchases", "attributes": {
        "name": "Remove Ads", "productId": REMOVE_ADS_ID,
        "inAppPurchaseType": "NON_CONSUMABLE", "familySharable": False,
        "reviewNote": "One-time purchase that removes all ads in the app forever. "
                      "It appears on the premium screen. No account is needed."},
        "relationships": {"app": {"data": {"type": "apps", "id": app_id}}}}}
    st, d = http("POST", ASC + "/v2/inAppPurchases", at, body)
    print("ASC_REMOVE_ADS_CREATE", st, json.dumps(d)[:800]); assert st in (200, 201), d
    iap_id = d["data"]["id"]
    for locale, name, desc in [("en-US", "Remove Ads", "Remove all ads forever, one payment."),
                               ("ar-SA", "إزالة الإعلانات", "أزل كل الإعلانات للأبد بدفعة واحدة.")]:
        st, d = http("POST", ASC + "/v1/inAppPurchaseLocalizations", at,
                     {"data": {"type": "inAppPurchaseLocalizations",
                               "attributes": {"locale": locale, "name": name, "description": desc},
                               "relationships": {"inAppPurchaseV2": {"data": {"type": "inAppPurchases", "id": iap_id}}}}})
        print("ASC_IAP_LOC", locale, st, "" if st in (200, 201) else json.dumps(d)[:500])
    # USA price point 1.99
    st, d = http("GET", f"{ASC}/v2/inAppPurchases/{iap_id}/pricePoints?filter[territory]=USA&limit=200", at)
    print("ASC_PRICE_POINTS", st, len(d.get("data") or []))
    pp = None
    for p in d.get("data") or []:
        if str(p["attributes"].get("customerPrice")) in ("1.99",):
            pp = p["id"]; break
    print("ASC_PRICE_POINT_1.99", pp)
    if pp:
        body = {"data": {"type": "inAppPurchasePriceSchedules",
                         "relationships": {
                             "inAppPurchase": {"data": {"type": "inAppPurchases", "id": iap_id}},
                             "baseTerritory": {"data": {"type": "territories", "id": "USA"}},
                             "manualPrices": {"data": [{"type": "inAppPurchasePrices", "id": "${price1}"}]}},
                         },
                "included": [{"type": "inAppPurchasePrices", "id": "${price1}",
                              "attributes": {"startDate": None},
                              "relationships": {
                                  "inAppPurchasePricePoint": {"data": {"type": "inAppPurchasePricePoints", "id": pp}},
                                  "territory": {"data": {"type": "territories", "id": "USA"}}}}]}
        st, d = http("POST", ASC + "/v1/inAppPurchasePriceSchedules", at, body)
        print("ASC_IAP_PRICE_SCHEDULE", st, "" if st in (200, 201) else json.dumps(d)[:800])
    # availability: all territories
    st, d = http("GET", ASC + "/v1/territories?limit=200", at)
    terr = [{"type": "territories", "id": t["id"]} for t in d.get("data") or []]
    print("ASC_TERRITORIES", st, len(terr))
    body = {"data": {"type": "inAppPurchaseAvailabilities",
                     "attributes": {"availableInNewTerritories": True},
                     "relationships": {
                         "inAppPurchase": {"data": {"type": "inAppPurchases", "id": iap_id}},
                         "availableTerritories": {"data": terr}}}}
    st, d = http("POST", ASC + "/v1/inAppPurchaseAvailabilities", at, body)
    print("ASC_IAP_AVAILABILITY", st, "" if st in (200, 201) else json.dumps(d)[:800])
    return iap_id

if MODE == "product":
    pt = play_token(); play_create_remove_ads(pt); print("DONE product")

if MODE == "apply":
    pt = play_token()
    play_apply_listings(pt)
    errors = []
    try: play_create_remove_ads(pt)
    except Exception as e: errors.append(f"play_product: {e}"); print("ERROR play_product", e)
    at = asc_token()
    st, d = http("GET", ASC + "/v1/apps?filter[bundleId]=" + PKG, at)
    app_id = d["data"][0]["id"]
    try: apple_create_remove_ads(at, app_id)
    except Exception as e: errors.append(f"apple_product: {e}"); print("ERROR apple_product", e)
    print("APPLY_ERRORS", errors)
    print("DONE apply")
    if errors: raise SystemExit(1)
