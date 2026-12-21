#!/usr/bin/env python3
# mileagetracker store/AdMob/RevenueCat audit + prepare (no review submission).
# MODE=audit read-only; MODE=apply prepares listings/products/DataSafety/review notes.
import os, sys, json, time, traceback, hashlib, urllib.request, urllib.error, urllib.parse, collections
MODE = os.environ.get("MODE", "audit")
APPLY = MODE == "apply"
PKG = "com.roidnet.mileagetracker"
def log(*a): print(*a, flush=True)
def http(method, url, headers=None, data=None, raw=False):
    body = None
    h = dict(headers or {})
    if data is not None:
        if raw: body = data if isinstance(data, bytes) else data.encode()
        else:
            body = json.dumps(data).encode(); h.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=body, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            txt = r.read().decode("utf-8", "replace")
            return r.status, (json.loads(txt) if txt.strip() else {})
    except urllib.error.HTTPError as e:
        txt = e.read().decode("utf-8", "replace")
        try: return e.code, json.loads(txt)
        except Exception: return e.code, {"raw": txt[:600]}

# ---------- AdMob ----------
def admob():
    data = urllib.parse.urlencode({
        "client_id": os.environ["ADMOB_CLIENT_ID"], "client_secret": os.environ["ADMOB_CLIENT_SECRET"],
        "refresh_token": os.environ["ADMOB_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()
    tok = json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", data=data))["access_token"]
    H = {"Authorization": "Bearer " + tok}
    def get(path): return http("GET", "https://admob.googleapis.com" + path, H)
    s, accs = get("/v1/accounts"); acc = accs["account"][0]["name"]
    def listall(kind, key):
        out, page = [], ""
        while True:
            q = "?pageSize=1000" + (("&pageToken=" + urllib.parse.quote(page)) if page else "")
            s, d = get(f"/v1/{acc}/{kind}{q}")
            if s != 200: log("ADMOB_LIST_FAIL", kind, s, json.dumps(d)[:300]); return out
            out += d.get(key, []); page = d.get("nextPageToken", "")
            if not page: return out
    apps = listall("apps", "apps"); units = listall("adUnits", "adUnits")
    byapp = collections.defaultdict(list)
    for u in units: byapp[u.get("appId")].append(u)
    log("ADMOB_TOTAL apps", len(apps), "units", len(units))
    mine = []
    for a in apps:
        man = a.get("manualAppInfo") or {}; lnk = a.get("linkedAppInfo") or {}
        name = (a.get("displayName") or man.get("displayName") or lnk.get("displayName") or "")
        if "mileagetracker" in name.lower() or "mileage tracker" in name.lower() or lnk.get("appStoreId") == PKG:
            mine.append(a)
            own = sorted(byapp.get(a["appId"], []), key=lambda u: u.get("adFormat") or "")
            log("ADMOB_APP platform", a.get("platform"), "name", repr(name), "appId", a.get("appId"),
                "approval", a.get("appApprovalState"), "linked", lnk.get("appStoreId"), "units", len(own),
                "formats", [u.get("adFormat") for u in own])
            for u in own:
                log("ADMOB_UNIT platform", a.get("platform"), "format", u.get("adFormat"),
                    "adUnitId", u.get("adUnitId"), "name", repr(u.get("displayName")))
    log("ADMOB_MINE count", len(mine), "units", sum(len(byapp.get(a["appId"], [])) for a in mine))

# ---------- Play ----------
def play_token():
    from google.oauth2 import service_account
    import google.auth.transport.requests as gr
    info = json.loads(os.environ["PLAY_SA_JSON"])
    creds = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/androidpublisher"])
    creds.refresh(gr.Request())
    return creds.token
def play():
    tok = play_token(); H = {"Authorization": "Bearer " + tok}
    base = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
    s, d = http("POST", base + "/edits", H, {})
    log("PLAY_EDIT_INSERT", s, json.dumps(d)[:300] if s != 200 else d.get("id"))
    if s != 200: return
    eid = d["id"]
    for label, path in [("details", f"/edits/{eid}/details"), ("listings", f"/edits/{eid}/listings"),
                        ("tracks", f"/edits/{eid}/tracks"), ("bundles", f"/edits/{eid}/bundles"),
                        ("apks", f"/edits/{eid}/apks")]:
        s, d = http("GET", base + path, H)
        log("PLAY", label, s, json.dumps(d)[:1500])
    # monetization products
    for label, path in [("subscriptions", "/subscriptions?pageSize=100"),
                        ("onetimeproducts", "/oneTimeProducts?pageSize=100")]:
        s, d = http("GET", "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/"
                    + PKG + path, H)
        log("PLAY", label, s, json.dumps(d)[:2500])
    http("DELETE", base + f"/edits/{eid}", H)

# ---------- ASC ----------
def asc_token():
    import jwt
    now = int(time.time())
    return jwt.encode({"iss": "b2ce6a35-e81a-49bf-8d70-71266b8ae739", "iat": now, "exp": now + 1200,
                       "aud": "appstoreconnect-v1"},
                      os.environ["ASC_KEY_P8"], algorithm="ES256",
                      headers={"kid": "XNCL6YSP92", "typ": "JWT"})
def asc():
    H = {"Authorization": "Bearer " + asc_token()}
    B = "https://api.appstoreconnect.apple.com"
    s, d = http("GET", B + f"/v1/apps?filter[bundleId]={PKG}&limit=10", H)
    log("ASC_APPS", s, json.dumps(d)[:1200])
    if s != 200 or not d.get("data"): return
    app = d["data"][0]; aid = app["id"]
    log("ASC_APP id", aid, "name", app["attributes"].get("name"), "bundle", app["attributes"].get("bundleId"),
        "sku", app["attributes"].get("sku"), "locale", app["attributes"].get("primaryLocale"))
    for label, path in [
        ("versions", f"/v1/apps/{aid}/appStoreVersions?limit=10"),
        ("infos", f"/v1/apps/{aid}/appInfos?limit=10"),
        ("iap", f"/v1/apps/{aid}/inAppPurchasesV2?limit=50"),
        ("subgroups", f"/v1/apps/{aid}/subscriptionGroups?limit=10"),
        ("availability", f"/v1/apps/{aid}/appAvailabilityV2"),
        ("ageRating", f"/v1/apps/{aid}/ageRatingDeclaration"),
    ]:
        s, d = http("GET", B + path, H)
        log("ASC", label, s, json.dumps(d)[:2000])

# ---------- RevenueCat ----------
def revenuecat():
    key = os.environ.get("REVENUECAT_DEV_KEY", "")
    H = {"Authorization": "Bearer " + key, "Content-Type": "application/json"}
    B = "https://api.revenuecat.com/v2"
    s, d = http("GET", B + "/projects?limit=100", H)
    log("RC_PROJECTS", s, "count", len(d.get("items", [])) if s == 200 else json.dumps(d)[:400])
    if s != 200: return
    for p in d.get("items", []):
        if "mileage" in (p.get("name") or "").lower():
            log("RC_PROJECT", p.get("id"), repr(p.get("name")))
            for label, path in [("apps", f"/projects/{p['id']}/apps?limit=50"),
                                ("products", f"/projects/{p['id']}/products?limit=100"),
                                ("entitlements", f"/projects/{p['id']}/entitlements?limit=50"),
                                ("offerings", f"/projects/{p['id']}/offerings?limit=50")]:
                s2, d2 = http("GET", B + path, H)
                log("RC", label, s2, json.dumps(d2)[:2500])

for name, fn in (("ADMOB", admob), ("PLAY", play), ("ASC", asc), ("RC", revenuecat)):
    log(f"===== {name} =====")
    try: fn()
    except Exception:
        log(name + "_EXCEPTION"); traceback.print_exc()
log("MILEAGE_PREPARE_DONE", MODE)

# ---------- APPLY: prepare everything, never submit ----------
PRICES = {"pro_lifetime": 29.99, "pro_lifetime_offer": 19.99}
FOOTER = ("\n\nFor support and inquiries: info@roidnet.com"
          "\nTerms of Use (EULA): https://roidnet.com/links/app-terms.html"
          "\nPrivacy Policy: https://roidnet.com/links/app-privacy.html")

def parse_listings():
    import re, pathlib
    txt = pathlib.Path(os.environ.get("APP_SRC", "app-src"),
                         "store/listing.md").read_text()
    secs = re.split(r"\n## ", txt)
    out = {}
    mapping = [("English", "en-US", "en-US"), ("العربية", "ar", "ar-SA"),
               ("Türkçe", "tr-TR", "tr"), ("Deutsch", "de-DE", "de-DE")]
    for head, play_loc, asc_loc in mapping:
        sec = next((s for s in secs if s.startswith(head)), None)
        if not sec:
            log("LISTING_MISSING", head); continue
        quoted = re.findall(r"`([^`]+)`", sec)
        title, short = quoted[0], quoted[1]
        # full description: after the bold full-description line
        m = re.search(r"\*\*[^*]+\*\*\n\n(.+?)(?:\n---|\Z)", sec, re.S)
        # the first bold block after short is full heading; take last match
        blocks = re.findall(r"\*\*[^*]+\*\*(?: \(\d+\))? ?(?:`[^`]+`)?\n\n(.+?)(?=\n---|\Z)", sec, re.S)
        full = blocks[-1].strip() if blocks else ""
        out[play_loc] = {"asc": asc_loc, "title": title, "short": short,
                         "full": full + FOOTER}
        log("LISTING_PARSED", play_loc, title, len(short), len(full))
    return out

def money(v, cur="USD"):
    units = int(v); nanos = int(round((v - units) * 1e9))
    return {"currencyCode": cur, "units": str(units), "nanos": nanos}

def play_apply(listings):
    tok = play_token(); H = {"Authorization": "Bearer " + tok}
    base = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
    s, d = http("POST", base + "/edits", H, {})
    log("PLAY_EDIT", s)
    if s != 200: return
    eid = d["id"]
    s, d = http("PUT", base + f"/edits/{eid}/details", H, {
        "defaultLanguage": "en-US", "contactEmail": "info@roidnet.com",
        "contactWebsite": "https://roidnet.com",
        "contactPhone": "+905510185488"})
    log("PLAY_DETAILS_PUT", s, json.dumps(d)[:300])
    for loc, v in listings.items():
        s, d = http("PUT", base + f"/edits/{eid}/listings/{loc}", H, {
            "language": loc, "title": v["title"],
            "shortDescription": v["short"][:80],
            "fullDescription": v["full"][:4000]})
        log("PLAY_LISTING_PUT", loc, s, json.dumps(d)[:200] if s >= 400 else "")
        # icon + feature graphic per locale
        for kind, fname in [("icon", "store/art/icon_512.png"),
                            ("featureGraphic", "store/art/feature_graphic_1024x500.png")]:
            import pathlib
            p = pathlib.Path(os.environ.get("APP_SRC", "app-src"), fname)
            if not p.exists():
                log("PLAY_IMAGE_MISSING", fname); continue
            s, d = http("POST",
                        "https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/"
                        f"{PKG}/edits/{eid}/listings/{loc}/{kind}?uploadType=media",
                        {**H, "Content-Type": "image/png"}, p.read_bytes(), raw=True)
            log("PLAY_IMAGE", loc, kind, s, json.dumps(d)[:200] if s >= 400 else "")
    s, d = http("POST", base + f"/edits/{eid}:commit?changesNotSentForReview=true", H, {})
    log("PLAY_COMMIT_NOT_SENT", s, json.dumps(d)[:400])
    # one-time products
    def convert(usd):
        s, d = http("POST", base + "/pricing:convertRegionPrices", H,
                    {"price": money(usd)})
        if s >= 400: return {}, {}
        return d.get("convertedRegionPrices", {}), d.get("convertedOtherRegionsPrice", {})
    names = {"pro_lifetime": ("Pro Lifetime", "Remove all ads and use more than one vehicle, forever."),
             "pro_lifetime_offer": ("Pro Lifetime Offer", "The same lifetime unlock at a lower price.")}
    for suf, price in PRICES.items():
        pid = f"{PKG}.{suf}"
        conv, other = convert(price)
        regional = [{"regionCode": rc,
                     "price": (p.get("price") if isinstance(p, dict) and "price" in p else p),
                     "availability": "AVAILABLE"} for rc, p in conv.items()]
        if not any(x["regionCode"] == "US" for x in regional):
            regional.append({"regionCode": "US", "price": money(price),
                             "availability": "AVAILABLE"})
        body = {"packageName": PKG, "productId": pid,
                "listings": [{"languageCode": "en-US", "title": names[suf][0],
                              "description": names[suf][1]}],
                "purchaseOptions": [{
                    "purchaseOptionId": "buy",
                    "buyOption": {"legacyCompatible": True},
                    "regionalPricingAndAvailabilityConfigs": regional,
                    "newRegionsConfig": {
                        "usdPrice": (other or {}).get("usdPrice", money(price)),
                        "eurPrice": (other or {}).get("eurPrice", money(round(price * 0.92, 2), "EUR")),
                        "availability": "AVAILABLE"}}]}
        s, d = http("POST", base + "/oneTimeProducts:batchUpdate", H,
                    {"requests": [{"oneTimeProduct": body,
                                   "updateMask": "listings,purchaseOptions",
                                   "regionsVersion": {"version": "2026/01"},
                                   "allowMissing": True,
                                   "latencyTolerance": "PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT"}]})
        log("PLAY_OTP_CREATE", pid, s, json.dumps(d)[:400] if s >= 400 else "")
        if s < 400:
            s, d = http("POST", base + f"/oneTimeProducts/{pid}/purchaseOptions:batchUpdateStates", H,
                        {"requests": [{"activatePurchaseOptionRequest": {
                            "packageName": PKG, "productId": pid,
                            "purchaseOptionId": "buy"}}]})
            log("PLAY_OTP_ACTIVATE", pid, s)
    s, d = http("GET", base + "/oneTimeProducts?pageSize=100", H)
    log("PLAY_OTP_READBACK", s, json.dumps(d)[:2000])
    # Data Safety from dashboard CSV (automation source)
    try:
        import csv, io
        url = "https://raw.githubusercontent.com/RoidNet-Ai/roidnet-dashboard/main/apps/data-safety/mileagetracker.csv"
        raw = urllib.request.urlopen(url, timeout=60).read().decode()
        rows = list(csv.DictReader(io.StringIO(raw)))
        # selected types from usage rows instead
        types = sorted({r["Question ID (machine readable)"].split(":")[1]
                        for r in rows
                        if r["Question ID (machine readable)"].startswith("PSL_DATA_USAGE_RESPONSES:")
                        and r["Response value"].strip().lower() == "true"})
        blank = [r["Question ID (machine readable)"] for r in rows
                 if "PSL_DATA_USAGE_EPHEMERAL" in r["Question ID (machine readable)"]
                 and any(t in r["Question ID (machine readable)"] for t in types)
                 and not r["Response value"].strip()]
        log("DATASAFETY_CSV types", types, "blank_ephemeral", len(blank))
        s, d = http("POST", base + "/dataSafety", H, {"safetyLabels": raw})
        log("DATASAFETY_POST", s, json.dumps(d)[:400])
    except Exception:
        log("DATASAFETY_EXCEPTION"); traceback.print_exc()

REVIEW_NOTES = """Mileage Tracker: Trip Log is a mileage and trip logbook for drivers who claim business mileage. It records trips, prices each trip with the official per-country mileage rate traced to its tax authority, and exports CSV and PDF reports.

Access: no account, no login, no demo credentials. Everything works offline and all data stays on the device. The free tier is unlimited manual trip logging, every country rate, and CSV/PDF reports.

Paid content: one non-consumable lifetime unlock (pro_lifetime, and pro_lifetime_offer at a lower price shown once when the first paywall is closed) removes all ads and allows more than one vehicle. RevenueCat validates purchases and restore.

Ads: Google AdMob banner, interstitial (after a trip is saved), app-open (warm resume only), native in the trips list labelled Ad, and a rewarded entry in Settings that earns 24 hours without ads. Ads are non-personalized only; the app never requests App Tracking Transparency and does not track users.

External services: RevenueCat (purchase validation) and Google Mobile Ads / UMP consent. No other backend, no analytics account, no user data leaves the device except ad and purchase SDK data declared in App Privacy.

Location: automatic drive detection is off by default and only runs if the user turns it on in Settings; detection happens on the device. Manual logging needs no location permission.

The app does not file tax returns and does not give tax advice; rates are shown with their official source."""

def asc_apply(listings):
    H = {"Authorization": "Bearer " + asc_token()}
    B = "https://api.appstoreconnect.apple.com"
    def call(m, path, body=None):
        s, d = http(m, B + path, H, body)
        log("ASC", m, path.split("?")[0], s,
            json.dumps(d)[:350] if s >= 400 else "")
        return s, d
    def all_(path):
        out, url = [], path
        while url:
            s, d = http("GET", B + url if url.startswith("/") else url, H)
            if s != 200: return out
            out += d.get("data", [])
            url = (d.get("links") or {}).get("next")
        return out
    apps = all_(f"/v1/apps?filter[bundleId]={PKG}&limit=10")
    if not apps: log("ASC_NO_APP"); return
    aid = apps[0]["id"]
    call("PATCH", f"/v1/apps/{aid}", {"data": {"type": "apps", "id": aid,
         "attributes": {"contentRightsDeclaration": "DOES_NOT_USE_THIRD_PARTY_CONTENT"}}})
    versions = all_(f"/v1/apps/{aid}/appStoreVersions?limit=10")
    ver = versions[0]; vid = ver["id"]
    call("PATCH", f"/v1/appStoreVersions/{vid}", {"data": {
        "type": "appStoreVersions", "id": vid,
        "attributes": {"copyright": "2026 RoidNet", "releaseType": "MANUAL",
                       "usesIdfa": True}}})
    # version localizations
    subtitles = {"en-US": "Trip log & mileage rates", "ar-SA": "سجل رحلات وأسعار مسافات",
                 "tr": "Yol defteri ve oranlar", "de-DE": "Fahrtenbuch und Sätze"}
    keywords = {"en-US": "mileage,trip log,logbook,odometer,business miles,tax,irs rate,vehicle,report,csv,pdf,drive",
                "ar-SA": "مسافات,سجل رحلات,عداد,كيلومترات,ضرائب,مركبة,تقرير,قيادة,عمل",
                "tr": "kilometre,yol defteri,sayaç,vergi,araç,rapor,sürüş,iş",
                "de-DE": "kilometerbuch,fahrtenbuch,tacho,steuer,fahrzeug,bericht,fahrt,geschäft"}
    existing = {l["attributes"]["locale"]: l for l in
                all_(f"/v1/appStoreVersions/{vid}/appStoreVersionLocalizations?limit=50")}
    for play_loc, v in listings.items():
        loc = v["asc"]
        attrs = {"description": v["full"][:4000],
                 "keywords": keywords.get(loc, keywords["en-US"])[:100],
                 "promotionalText": v["short"][:170],
                 "supportUrl": "https://roidnet.com",
                 "marketingUrl": "https://roidnet.com"}
        if loc in existing:
            lid = existing[loc]["id"]
            call("PATCH", f"/v1/appStoreVersionLocalizations/{lid}",
                 {"data": {"type": "appStoreVersionLocalizations", "id": lid,
                           "attributes": attrs}})
        else:
            call("POST", "/v1/appStoreVersionLocalizations", {"data": {
                "type": "appStoreVersionLocalizations",
                "attributes": {"locale": loc, **attrs},
                "relationships": {"appStoreVersion": {"data": {
                    "type": "appStoreVersions", "id": vid}}}}})
    # app info localizations + category + age rating
    infos = all_(f"/v1/apps/{aid}/appInfos?limit=10")
    if infos:
        iid = infos[0]["id"]
        call("PATCH", f"/v1/appInfos/{iid}", {"data": {"type": "appInfos", "id": iid,
             "relationships": {
                 "primaryCategory": {"data": {"type": "appCategories", "id": "BUSINESS"}},
                 "secondaryCategory": {"data": {"type": "appCategories", "id": "FINANCE"}}}}})
        ex = {l["attributes"]["locale"]: l for l in
              all_(f"/v1/appInfos/{iid}/appInfoLocalizations?limit=50")}
        for play_loc, v in listings.items():
            loc = v["asc"]
            attrs = {"subtitle": subtitles.get(loc, "")[:30],
                     "privacyPolicyUrl": "https://roidnet.com/links/app-privacy.html"}
            if loc != "en-US":
                attrs["name"] = v["title"][:30]
            if loc in ex:
                lid = ex[loc]["id"]
                call("PATCH", f"/v1/appInfoLocalizations/{lid}",
                     {"data": {"type": "appInfoLocalizations", "id": lid,
                               "attributes": attrs}})
            else:
                call("POST", "/v1/appInfoLocalizations", {"data": {
                    "type": "appInfoLocalizations",
                    "attributes": {"locale": loc, **attrs},
                    "relationships": {"appInfo": {"data": {
                        "type": "appInfos", "id": iid}}}}})
        # age rating declaration
        s, d = call("GET", f"/v1/appInfos/{iid}/ageRatingDeclaration")
        decl = (d.get("data") or {})
        if decl.get("id"):
            attrs = {k: "NONE" for k in (
                "alcoholTobaccoOrDrugUseOrReferences", "contests",
                "gamblingSimulated", "horrorOrFearThemes",
                "matureOrSuggestiveThemes", "medicalOrTreatmentInformation",
                "profanityOrCrudeHumor", "sexualContentGraphicAndNudity",
                "sexualContentOrNudity", "violenceCartoonOrFantasy",
                "violenceRealistic", "violenceRealisticProlongedGraphicOrSadistic")}
            for k, val in (decl.get("attributes") or {}).items():
                if (k not in attrs and val is not None
                        and k not in ("ageRatingOverride",
                                      "ageRatingOverrideV2")):
                    attrs[k] = val
            attrs.update({"gunsOrOtherWeapons": "NONE", "socialMedia": False, "gambling": False, "lootBox": False,
                          "unrestrictedWebAccess": False,
                          "advertising": True, "ageAssurance": False,
                          "healthOrWellnessTopics": False,
                          "messagingAndChat": False,
                          "parentalControls": False,
                          "userGeneratedContent": False,
                          "developerAgeRatingInfoUrl": None,
                          "kidsAgeBand": None})
            call("PATCH", f"/v1/ageRatingDeclarations/{decl['id']}",
                 {"data": {"type": "ageRatingDeclarations", "id": decl["id"],
                           "attributes": attrs}})
    # review detail
    s, d = call("GET", f"/v1/appStoreVersions/{vid}/appStoreReviewDetail")
    rd = (d.get("data") or {})
    contact = {"contactFirstName": "Muhammad", "contactLastName": "RoidNet",
               "contactEmail": "info@roidnet.com",
               "contactPhone": "+905510185488", "demoAccountRequired": False,
               "notes": REVIEW_NOTES}
    if rd.get("id"):
        call("PATCH", f"/v1/appStoreReviewDetails/{rd['id']}",
             {"data": {"type": "appStoreReviewDetails", "id": rd["id"],
                       "attributes": contact}})
    else:
        call("POST", "/v1/appStoreReviewDetails", {"data": {
            "type": "appStoreReviewDetails", "attributes": contact,
            "relationships": {"appStoreVersion": {"data": {
                "type": "appStoreVersions", "id": vid}}}}})
    # availability all territories
    terr = [t["id"] for t in all_("/v1/territories?limit=200")]
    log("ASC_TERRITORIES", len(terr))
    s, d = call("GET", f"/v2/appAvailabilities/{aid}")
    if s != 200:
        call("POST", "/v2/appAvailabilities", {"data": {
            "type": "appAvailabilities",
            "attributes": {"availableInNewTerritories": True},
            "relationships": {
                "app": {"data": {"type": "apps", "id": aid}},
                "territoryAvailabilities": {"data": [
                    {"type": "territoryAvailabilities", "id": "${t%d}" % i}
                    for i in range(len(terr))]}}},
            "included": [{"type": "territoryAvailabilities", "id": "${t%d}" % i,
                          "attributes": {"available": True},
                          "relationships": {"territory": {"data": {
                              "type": "territories", "id": t}}}}
                         for i, t in enumerate(terr)]})
    # IAPs
    existing_iaps = {x["attributes"].get("productId"): x for x in
                     all_(f"/v1/apps/{aid}/inAppPurchasesV2?limit=50")}
    names = {"pro_lifetime": ("Pro Lifetime", "Remove all ads and use more than one vehicle, forever."),
             "pro_lifetime_offer": ("Pro Lifetime Offer", "The same lifetime unlock at a lower price.")}
    for suf, price in PRICES.items():
        pid = f"{PKG}.{suf}"
        if pid in existing_iaps:
            iid = existing_iaps[pid]["id"]; log("ASC_IAP_EXISTS", pid, iid)
        else:
            s, d = call("POST", "/v2/inAppPurchases", {"data": {
                "type": "inAppPurchases",
                "attributes": {"name": names[suf][0], "productId": pid,
                               "inAppPurchaseType": "NON_CONSUMABLE",
                               "reviewNote": REVIEW_NOTES},
                "relationships": {"app": {"data": {"type": "apps", "id": aid}}}}})
            if s >= 400: continue
            iid = d["data"]["id"]
        # localization via version
        vers = []
        for _ in range(6):
            for vp in (f"/v2/inAppPurchases/{iid}/versions?limit=10",
                       f"/v1/inAppPurchases/{iid}/versions?limit=10",
                       f"/v2/inAppPurchases/{iid}/inAppPurchaseVersions?limit=10"):
                vers = all_(vp)
                log("ASC_IAP_VERSIONS_TRY", pid, vp, len(vers))
                if vers: break
            if vers: break
            time.sleep(10)
        locs = {l["attributes"].get("locale") for l in
                all_(f"/v2/inAppPurchases/{iid}/inAppPurchaseLocalizations?limit=50")}
        if not vers and "en-US" not in locs:
            s2, d2 = call("POST", "/v1/inAppPurchaseVersions", {"data": {
                "type": "inAppPurchaseVersions",
                "relationships": {"inAppPurchase": {"data": {
                    "type": "inAppPurchases", "id": iid}}}}})
            if s2 < 400 and d2.get("data"):
                vers = [d2["data"]]
        if vers and "en-US" not in locs:
            call("POST", "/v2/inAppPurchaseLocalizations", {"data": {
                "type": "inAppPurchaseLocalizations",
                "attributes": {"locale": "en-US", "name": names[suf][0],
                               "description": names[suf][1]},
                "relationships": {"version": {"data": {
                    "type": "inAppPurchaseVersions", "id": vers[0]["id"]}}}}})
        s, d = call("GET", f"/v2/inAppPurchases/{iid}/inAppPurchaseAvailability")
        if not (d.get("data")):
            call("POST", "/v1/inAppPurchaseAvailabilities", {"data": {
                "type": "inAppPurchaseAvailabilities",
                "attributes": {"availableInNewTerritories": True},
                "relationships": {
                    "inAppPurchase": {"data": {"type": "inAppPurchases", "id": iid}},
                    "availableTerritories": {"data": [
                        {"type": "territories", "id": t} for t in terr]}}}})
        # price schedule USA base
        pp = None
        for p in all_(f"/v2/inAppPurchases/{iid}/pricePoints?filter[territory]=USA&limit=200"):
            if p["attributes"].get("customerPrice") == f"{price:.2f}":
                pp = p["id"]; break
        log("ASC_IAP_PRICE_POINT", pid, price, pp)
        if pp:
            call("POST", "/v1/inAppPurchasePriceSchedules", {"data": {
                "type": "inAppPurchasePriceSchedules",
                "relationships": {
                    "inAppPurchase": {"data": {"type": "inAppPurchases", "id": iid}},
                    "baseTerritory": {"data": {"type": "territories", "id": "USA"}},
                    "manualPrices": {"data": [{"type": "inAppPurchasePrices",
                                               "id": "${price1}"}]}}},
                "included": [{"type": "inAppPurchasePrices", "id": "${price1}",
                              "attributes": {"startDate": None},
                              "relationships": {
                                  "inAppPurchasePricePoint": {"data": {
                                      "type": "inAppPurchasePricePoints", "id": pp}},
                                  "territory": {"data": {
                                      "type": "territories", "id": "USA"}}}}]})
    # IAP review screenshots (paywall shot from repo)
    import pathlib as _pl
    raw_path = _pl.Path(os.environ.get("APP_SRC", "app-src"),
                        "test/shots/paywall_en.png")
    if raw_path.exists():
        raw = raw_path.read_bytes()
        for x in all_(f"/v1/apps/{aid}/inAppPurchasesV2?limit=50"):
            iid2 = x["id"]
            s, d = call("GET", f"/v2/inAppPurchases/{iid2}/appStoreReviewScreenshot")
            if d.get("data"):
                log("ASC_IAP_SHOT_EXISTS", x["attributes"].get("productId"))
                continue
            s, d = call("POST", "/v1/inAppPurchaseAppStoreReviewScreenshots",
                        {"data": {"type": "inAppPurchaseAppStoreReviewScreenshots",
                                  "attributes": {"fileName": "paywall.png",
                                                 "fileSize": len(raw)},
                                  "relationships": {"inAppPurchaseV2": {"data": {
                                      "type": "inAppPurchases", "id": iid2}}}}})
            if s >= 400:
                continue
            shot_id = d["data"]["id"]
            for op in d["data"]["attributes"].get("uploadOperations") or []:
                headers = {h["name"]: h["value"]
                           for h in op.get("requestHeaders", [])}
                chunk = raw[op["offset"]:op["offset"] + op["length"]]
                req = urllib.request.Request(op["url"], data=chunk,
                                             method=op["method"],
                                             headers=headers)
                with urllib.request.urlopen(req, timeout=300) as resp:
                    log("ASC_IAP_SHOT_PART", resp.status, len(chunk))
            call("PATCH", f"/v1/inAppPurchaseAppStoreReviewScreenshots/{shot_id}",
                 {"data": {"type": "inAppPurchaseAppStoreReviewScreenshots",
                           "id": shot_id,
                           "attributes": {"uploaded": True,
                                          "sourceFileChecksum":
                                          hashlib.md5(raw).hexdigest()}}})
    # readback
    for x in all_(f"/v1/apps/{aid}/inAppPurchasesV2?limit=50"):
        log("ASC_IAP_READBACK", x["attributes"].get("productId"),
            x["attributes"].get("state"))
    v = all_(f"/v1/apps/{aid}/appStoreVersions?limit=5")
    if v: log("ASC_VERSION_READBACK", v[0]["attributes"])

def rc_apply_all():
    key = os.environ.get("REVENUECAT_DEV_KEY", "")
    H = {"Authorization": "Bearer " + key, "Content-Type": "application/json"}
    B = "https://api.revenuecat.com/v2"
    def call(m, path, body=None):
        s, d = http(m, B + path, H, body)
        log("RC", m, path.split("?")[0], s, json.dumps(d)[:350] if s >= 400 else "")
        return s, d
    def items(path):
        s, d = call("GET", path)
        return d.get("items", []) if s == 200 else []
    proj = None
    for p in items("/projects?limit=100"):
        if "mileage" in (p.get("name") or "").lower():
            proj = p; break
    if not proj:
        s, d = call("POST", "/projects", {"name": "mileagetracker"})
        if s >= 400: return
        proj = d
    pid = proj["id"]; log("RC_PROJECT", pid, proj.get("name"))
    apps = items(f"/projects/{pid}/apps?limit=50")
    by_type = {a.get("type"): a for a in apps}
    if "play_store" not in by_type:
        s, d = call("POST", f"/projects/{pid}/apps", {
            "name": "mileagetracker Android", "type": "play_store",
            "play_store": {"package_name": PKG}})
        if s < 400: by_type["play_store"] = d
    if "app_store" not in by_type:
        s, d = call("POST", f"/projects/{pid}/apps", {
            "name": "mileagetracker iOS", "type": "app_store",
            "app_store": {"bundle_id": PKG}})
        if s < 400: by_type["app_store"] = d
    # credentials push
    if "play_store" in by_type:
        call("POST", f"/projects/{pid}/apps/{by_type['play_store']['id']}",
             {"play_store": {"play_service_account_credentials_json":
                             os.environ.get("PLAY_SA_JSON", "")}})
    if "app_store" in by_type:
        call("POST", f"/projects/{pid}/apps/{by_type['app_store']['id']}",
             {"app_store": {
                 "app_store_connect_api_key": os.environ.get("ASC_KEY_P8", ""),
                 "app_store_connect_api_key_id": "XNCL6YSP92",
                 "app_store_connect_api_key_issuer": "b2ce6a35-e81a-49bf-8d70-71266b8ae739",
                 "subscription_private_key": os.environ.get("ASC_SUBSCRIPTION_KEY_P8", ""),
                 "subscription_key_id": os.environ.get("ASC_SUBSCRIPTION_KEY_ID", ""),
                 "subscription_key_issuer": os.environ.get("ASC_SUBSCRIPTION_ISSUER_ID", ""),
                 "app_store_connect_vendor_number": "91129713"}})
    # products
    existing = {(p.get("app_id"), p.get("store_identifier")): p
                for p in items(f"/projects/{pid}/products?limit=100")}
    prod_ids = {}
    for suf in PRICES:
        for store_type in ("play_store", "app_store"):
            app = by_type.get(store_type)
            if not app: continue
            sid = f"{PKG}.{suf}"
            prod = existing.get((app["id"], sid))
            if not prod:
                s, d = call("POST", f"/projects/{pid}/products", {
                    "store_identifier": sid, "app_id": app["id"],
                    "type": "non_consumable", "display_name": suf})
                if s >= 400: continue
                prod = d
            prod_ids[(suf, store_type)] = prod["id"]
            log("RC_PRODUCT", suf, store_type, sid, prod["id"])
    # entitlement
    ents = {e.get("lookup_key"): e for e in items(f"/projects/{pid}/entitlements?limit=50")}
    if "pro" not in ents:
        s, d = call("POST", f"/projects/{pid}/entitlements",
                    {"lookup_key": "pro", "display_name": "Pro"})
        if s < 400: ents["pro"] = d
    if "pro" in ents and prod_ids:
        call("POST", f"/projects/{pid}/entitlements/{ents['pro']['id']}/actions/attach_products",
             {"product_ids": sorted(set(prod_ids.values()))})
    # offering default with lifetime + offer packages
    offs = {o.get("lookup_key"): o for o in items(f"/projects/{pid}/offerings?limit=50")}
    if "default" not in offs:
        s, d = call("POST", f"/projects/{pid}/offerings",
                    {"lookup_key": "default", "display_name": "Default"})
        if s < 400: offs["default"] = d
    if "default" in offs:
        oid = offs["default"]["id"]
        call("POST", f"/projects/{pid}/offerings/{oid}",
             {"is_current": True})
        pkgs = {p.get("lookup_key"): p for p in
                items(f"/projects/{pid}/offerings/{oid}/packages?limit=50")}
        for suf, key_name in [("pro_lifetime", "$rc_lifetime"),
                              ("pro_lifetime_offer", "lifetime_offer")]:
            if key_name not in pkgs:
                s, d = call("POST", f"/projects/{pid}/offerings/{oid}/packages",
                            {"lookup_key": key_name, "display_name": suf})
                if s < 400: pkgs[key_name] = d
            if key_name in pkgs:
                ids = [prod_ids[(suf, t)] for t in ("play_store", "app_store")
                       if (suf, t) in prod_ids]
                if ids:
                    call("POST", f"/projects/{pid}/packages/{pkgs[key_name]['id']}/actions/attach_products",
                         {"product_ids": ids})
    # public SDK keys
    for store_type, app in by_type.items():
        for path in [f"/projects/{pid}/apps/{app['id']}/public_api_keys",
                     f"/projects/{pid}/apps/{app['id']}/api_keys"]:
            s, d = call("GET", path)
            if s == 200:
                log("RC_PUBLIC_KEYS", store_type, json.dumps(d)[:600])
                break
    # readback
    log("RC_READBACK products", len(items(f"/projects/{pid}/products?limit=100")),
        "entitlements", [e.get("lookup_key") for e in items(f"/projects/{pid}/entitlements?limit=50")],
        "offerings", [o.get("lookup_key") for o in items(f"/projects/{pid}/offerings?limit=50")])

if APPLY:
    listings = parse_listings()
    for name, fn in (("PLAY_APPLY", lambda: play_apply(listings)),
                     ("ASC_APPLY", lambda: asc_apply(listings)),
                     ("RC_APPLY", rc_apply_all)):
        log(f"===== {name} =====")
        try: fn()
        except Exception:
            log(name + "_EXCEPTION"); traceback.print_exc()
    log("MILEAGE_APPLY_DONE")
