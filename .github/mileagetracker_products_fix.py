#!/usr/bin/env python3
"""mileagetracker products matching: Play / Apple / RevenueCat. No submission.

MODE=audit read-only. MODE=apply fixes API-fixable gaps for this app only:
- Apple IAP localizations (4 locales), availability, USA-base price schedule,
  review note, IAP review screenshot (repo paywall shot, padded to an
  accepted size; review asset only, store screenshots untouched).
- Play one-time products pro_lifetime / pro_lifetime_offer (plain ids) once
  a bundle exists; skipped with a clear log line while no bundle is uploaded.
- RevenueCat Android store_identifier correction (update if API allows,
  else create correct + archive wrong), entitlement pro + default offering
  packages (lifetime + lifetime_offer, both platforms).
Never submits/publishes/sends for review. 429 = hard stop. No secrets printed.
"""
import base64, hashlib, io, json, os, sys, time, urllib.error, urllib.parse, urllib.request

MODE = os.environ.get("MODE", "audit")
APPLY = MODE == "apply"
PKG = "com.roidnet.mileagetracker"
APP_SRC = os.environ.get("APP_SRC", "app-src")
PRICES = {"pro_lifetime": 29.99, "pro_lifetime_offer": 19.99}
RC_PROJECT = "projc5b595e9"
ASC_KEY_ID = os.environ.get("ASC_KEY_ID", "XNCL6YSP92")
ASC_ISSUER_ID = os.environ.get("ASC_ISSUER_ID", "b2ce6a35-e81a-49bf-8d70-71266b8ae739")

# Apple IAP localization: name <=30 chars, description <=45 chars.
IAP_NAMES = {
    "pro_lifetime": {
        "en-US": ("Pro Lifetime", "No ads, more vehicles, forever."),
        "ar-SA": ("Pro مدى الحياة", "بلا إعلانات ومركبات أكثر، للأبد."),
        "tr": ("Pro Ömür Boyu", "Reklamsız, daha çok araç, sonsuza dek."),
        "de-DE": ("Pro Lebenslang", "Keine Werbung, mehr Fahrzeuge, für immer."),
    },
    "pro_lifetime_offer": {
        "en-US": ("Pro Lifetime Offer", "Same lifetime unlock, lower price."),
        "ar-SA": ("Pro مدى الحياة - عرض", "نفس الفتح مدى الحياة بسعر أقل."),
        "tr": ("Pro Ömür Boyu Teklif", "Aynı ömür boyu açılım, daha düşük fiyat."),
        "de-DE": ("Pro Lebenslang Angebot", "Gleiche Freischaltung, niedrigerer Preis."),
    },
}
PLAY_LISTINGS = {
    "pro_lifetime": {
        "en-US": ("Pro Lifetime", "Remove all ads and use more than one vehicle, forever."),
        "ar": ("Pro مدى الحياة", "إزالة كل الإعلانات واستخدام أكثر من مركبة، للأبد."),
        "tr-TR": ("Pro Ömür Boyu", "Tüm reklamları kaldırın ve birden fazla araç kullanın, sonsuza dek."),
        "de-DE": ("Pro Lebenslang", "Alle Werbung entfernen und mehr als ein Fahrzeug nutzen, für immer."),
    },
    "pro_lifetime_offer": {
        "en-US": ("Pro Lifetime Offer", "The same lifetime unlock at a lower price."),
        "ar": ("Pro مدى الحياة - عرض", "نفس الفتح مدى الحياة بسعر أقل."),
        "tr-TR": ("Pro Ömür Boyu Teklif", "Aynı ömür boyu açılım, daha düşük fiyatla."),
        "de-DE": ("Pro Lebenslang Angebot", "Die gleiche lebenslange Freischaltung zu einem niedrigeren Preis."),
    },
}
REVIEW_NOTE = ("Pro Lifetime (com.roidnet.mileagetracker.pro_lifetime) and the "
               "lower-priced Pro Lifetime Offer "
               "(com.roidnet.mileagetracker.pro_lifetime_offer, shown once "
               "when the first paywall is closed) are the same non-consumable "
               "unlock: remove all ads and allow more than one vehicle, "
               "forever. No account is needed; the free tier is unlimited "
               "manual trip logging, every country mileage rate, and CSV/PDF "
               "reports. RevenueCat validates purchases and restore. Ads are "
               "non-personalized AdMob only; no ATT, no tracking.")

def log(*a):
    print(*a, flush=True)

def http(method, url, token=None, body=None, raw=None, headers=None, timeout=180):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    h = {"Content-Type": "application/json"}
    if token:
        h["Authorization"] = "Bearer " + token
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = resp.read().decode("utf-8", "replace")
            return resp.status, (json.loads(payload) if payload.strip() else {})
    except urllib.error.HTTPError as e:
        payload = e.read().decode("utf-8", "replace")
        if e.code == 429:
            log("429 RATE LIMIT HARD STOP", method, url.split("?")[0])
            raise SystemExit(3)
        try:
            return e.code, json.loads(payload or "{}")
        except json.JSONDecodeError:
            return e.code, {"raw": payload[:800]}

def b64url(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

def fmt(v):
    return None if v is None else f"{float(v):.2f}"

# ---------------- Play ----------------
def play_token():
    raw = ""
    for name in ("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON", "FIREBASE_SA_JSON", "PLAY_SA_JSON"):
        if os.environ.get(name, "").strip():
            raw = os.environ[name].strip()
            log("PLAY_SA_FROM", name)
            break
    if not raw:
        return None
    sa = json.loads(raw)
    now = int(time.time())
    header = b64url(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    claim = b64url(json.dumps({
        "iss": sa["client_email"],
        "scope": "https://www.googleapis.com/auth/androidpublisher",
        "aud": "https://oauth2.googleapis.com/token",
        "iat": now, "exp": now + 3600}).encode())
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    key = serialization.load_pem_private_key(sa["private_key"].encode(), password=None)
    sig = key.sign(f"{header}.{claim}".encode(), padding.PKCS1v15(), hashes.SHA256())
    body = urllib.parse.urlencode({
        "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
        "assertion": f"{header}.{claim}.{b64url(sig)}"}).encode()
    req = urllib.request.Request("https://oauth2.googleapis.com/token", data=body, method="POST")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read())["access_token"]

def money(v, cur="USD"):
    u = int(v); n = int(round((v - u) * 1e9))
    if n >= 1000000000:
        u, n = u + 1, n - 1000000000
    q = {"currencyCode": cur, "units": str(u)}
    if n:
        q["nanos"] = n
    return q

def mval(p):
    return int(p.get("units", "0")) + p.get("nanos", 0) / 1e9 if p else None

class Play:
    def __init__(self, token):
        self.t = token
        self.B = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
    def call(self, method, path, body=None):
        st, data = http(method, self.B + path, self.t, body)
        log("PLAY", method, path.split("?")[0], st)
        if st >= 400:
            log("PLAY_ERR", json.dumps(data)[:700])
        return st, data
    def read_state(self):
        st, edit = self.call("POST", "/edits", {})
        bundles, tracks, listings = [], [], []
        if st < 400:
            eid = edit["id"]
            _, d = self.call("GET", f"/edits/{eid}/bundles")
            bundles = d.get("bundles", [])
            _, d = self.call("GET", f"/edits/{eid}/apks")
            apks = d.get("apks", [])
            _, d = self.call("GET", f"/edits/{eid}/tracks")
            tracks = d.get("tracks", [])
            _, d = self.call("GET", f"/edits/{eid}/listings")
            listings = d.get("listings", [])
            _, d = self.call("GET", f"/edits/{eid}/details")
            log("PLAY_DETAILS", json.dumps(d)[:400])
            self.call("DELETE", f"/edits/{eid}")
            log("PLAY_BUNDLES", [(b.get("versionCode")) for b in bundles],
                "apks", [a.get("versionCode") for a in apks])
            for tr in tracks:
                for rel in tr.get("releases", []):
                    log("PLAY_TRACK", tr.get("track"), rel.get("status"), rel.get("versionCodes"))
            log("PLAY_LISTINGS", [(l.get("language"), l.get("title")) for l in listings])
        otps = {}
        st, d = self.call("GET", "/oneTimeProducts?pageSize=100")
        for s in d.get("oneTimeProducts", []):
            otps[s["productId"]] = s
            for po in s.get("purchaseOptions", []):
                cfgs = po.get("regionalPricingAndAvailabilityConfigs", [])
                us = next((c.get("price") for c in cfgs if c.get("regionCode") == "US"), None)
                log("PLAY_OTP", s["productId"], po.get("purchaseOptionId"), po.get("state"),
                    "US", fmt(mval(us)), "regions", len(cfgs),
                    "avail_regions", sum(1 for c in cfgs if c.get("availability") == "AVAILABLE"),
                    "listings", [(l.get("languageCode"), l.get("title")) for l in s.get("listings", [])])
        st, d = self.call("GET", "/subscriptions?pageSize=100")
        log("PLAY_SUBS", [s.get("productId") for s in d.get("subscriptions", [])])
        return bundles, otps
    def convert(self, usd):
        st, d = self.call("POST", "/pricing:convertRegionPrices", {"price": money(usd)})
        if st >= 400:
            return {}, {}
        return d.get("convertedRegionPrices", {}), d.get("convertedOtherRegionsPrice", {})
    def ensure_otp(self, suf, target, otps):
        pid = suf  # plain id, matches code + RevenueCat Android
        listings = [{"languageCode": loc, "title": t, "description": desc}
                    for loc, (t, desc) in PLAY_LISTINGS[suf].items()]
        if pid not in otps:
            conv, other = self.convert(target)
            regional = [{"regionCode": rc,
                         "price": (p.get("price") if isinstance(p, dict) and "price" in p else p),
                         "availability": "AVAILABLE"} for rc, p in conv.items()]
            if not any(x["regionCode"] == "US" for x in regional):
                regional.append({"regionCode": "US", "price": money(target),
                                 "availability": "AVAILABLE"})
            body = {"packageName": PKG, "productId": pid, "listings": listings,
                    "purchaseOptions": [{
                        "purchaseOptionId": "buy",
                        "buyOption": {"legacyCompatible": True},
                        "regionalPricingAndAvailabilityConfigs": regional,
                        "newRegionsConfig": {
                            "usdPrice": (other or {}).get("usdPrice", money(target)),
                            "eurPrice": (other or {}).get("eurPrice", money(round(target * 0.92, 2), "EUR")),
                            "availability": "AVAILABLE"}}]}
            st, _ = self.call("POST", "/oneTimeProducts:batchUpdate",
                              {"requests": [{"oneTimeProduct": body,
                                             "updateMask": "listings,purchaseOptions",
                                             "regionsVersion": {"version": "2026/01"},
                                             "allowMissing": True,
                                             "latencyTolerance": "PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT"}]})
            log("PLAY_CREATE_OTP", pid, st, "US", fmt(target), "regions", len(regional))
            if st < 400:
                st2, _ = self.call("POST", f"/oneTimeProducts/{pid}/purchaseOptions:batchUpdateStates",
                                   {"requests": [{"activatePurchaseOptionRequest": {
                                       "packageName": PKG, "productId": pid,
                                       "purchaseOptionId": "buy"}}]})
                log("PLAY_ACTIVATE_OTP", pid, st2)
            return
        s = otps[pid]
        have = {l.get("languageCode") for l in s.get("listings", [])}
        if any(l["languageCode"] not in have for l in listings):
            merged = list(s.get("listings", [])) + [l for l in listings if l["languageCode"] not in have]
            st, _ = self.call("POST", "/oneTimeProducts:batchUpdate",
                              {"requests": [{"oneTimeProduct": {"packageName": PKG,
                                                                "productId": pid,
                                                                "listings": merged},
                                             "updateMask": "listings",
                                             "regionsVersion": {"version": "2026/01"},
                                             "latencyTolerance": "PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT"}]})
            log("PLAY_PATCH_LISTINGS_OTP", pid, st)
        for po in s.get("purchaseOptions", []):
            if po.get("state") != "ACTIVE":
                st, _ = self.call("POST", f"/oneTimeProducts/{pid}/purchaseOptions:batchUpdateStates",
                                  {"requests": [{"activatePurchaseOptionRequest": {
                                      "packageName": PKG, "productId": pid,
                                      "purchaseOptionId": po["purchaseOptionId"]}}]})
                log("PLAY_ACTIVATE_OTP", pid, po["purchaseOptionId"], st)
        us = None
        for po in s.get("purchaseOptions", []):
            us = next((mval(c.get("price")) for c in
                       po.get("regionalPricingAndAvailabilityConfigs", [])
                       if c.get("regionCode") == "US"), None)
        if us is not None and abs(us - target) >= 0.005:
            log("PLAY_PRICE_MISMATCH", pid, fmt(us), "target", fmt(target),
                "(not live yet, patching via fresh regional conversion)")
            conv, other = self.convert(target)
            regional = [{"regionCode": rc,
                         "price": (p.get("price") if isinstance(p, dict) and "price" in p else p),
                         "availability": "AVAILABLE"} for rc, p in conv.items()]
            if not any(x["regionCode"] == "US" for x in regional):
                regional.append({"regionCode": "US", "price": money(target),
                                 "availability": "AVAILABLE"})
            body = {"packageName": PKG, "productId": pid,
                    "purchaseOptions": [{
                        "purchaseOptionId": "buy",
                        "buyOption": {"legacyCompatible": True},
                        "regionalPricingAndAvailabilityConfigs": regional,
                        "newRegionsConfig": {
                            "usdPrice": (other or {}).get("usdPrice", money(target)),
                            "eurPrice": (other or {}).get("eurPrice", money(round(target * 0.92, 2), "EUR")),
                            "availability": "AVAILABLE"}}]}
            st, _ = self.call("POST", "/oneTimeProducts:batchUpdate",
                              {"requests": [{"oneTimeProduct": body,
                                             "updateMask": "purchaseOptions",
                                             "regionsVersion": {"version": "2026/01"},
                                             "latencyTolerance": "PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT"}]})
            log("PLAY_PRICE_PATCH_OTP", pid, st)
            st, _ = self.call("POST", f"/oneTimeProducts/{pid}/purchaseOptions:batchUpdateStates",
                              {"requests": [{"activatePurchaseOptionRequest": {
                                  "packageName": PKG, "productId": pid,
                                  "purchaseOptionId": "buy"}}]})
            log("PLAY_REACTIVATE_OTP", pid, st)

def play_section():
    log("===== PLAY =====")
    tok = play_token()
    if not tok:
        log("PLAY_NO_TOKEN"); return
    play = Play(tok)
    bundles, otps = play.read_state()
    if not APPLY:
        return
    if not bundles:
        log("PLAY_NO_BUNDLE_PRODUCTS_SKIPPED blocker=AAB not uploaded yet; "
            "rerun mode=apply after internal draft upload")
        return
    for suf, price in PRICES.items():
        play.ensure_otp(suf, price, otps)
    log("PLAY_READBACK_BEGIN")
    play.read_state()

# ---------------- Apple ----------------
ASC = "https://api.appstoreconnect.apple.com"
def asc_token():
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    now = int(time.time())
    header = b64url(json.dumps({"alg": "ES256", "kid": ASC_KEY_ID, "typ": "JWT"}).encode())
    claim = b64url(json.dumps({"iss": ASC_ISSUER_ID, "iat": now, "exp": now + 900,
                               "aud": "appstoreconnect-v1"}).encode())
    key = serialization.load_pem_private_key(os.environ["ASC_KEY_P8"].strip().encode(), password=None)
    der = key.sign(f"{header}.{claim}".encode(), ec.ECDSA(hashes.SHA256()))
    r, s = utils.decode_dss_signature(der)
    sig = r.to_bytes(32, "big") + s.to_bytes(32, "big")
    return f"{header}.{claim}.{b64url(sig)}"

class Asc:
    def __init__(self):
        self._t = asc_token(); self._issued = time.time()
    @property
    def t(self):
        if time.time() - self._issued > 600:
            self._t = asc_token(); self._issued = time.time()
            log("ASC_TOKEN_REFRESHED")
        return self._t
    def call(self, method, path, body=None, quiet=False):
        st, data = http(method, ASC + path, self.t, body)
        if not quiet or st >= 400:
            log("ASC", method, path.split("?")[0], st)
        if st >= 400:
            log("ASC_ERR", json.dumps(data.get("errors") or data)[:700])
        return st, data
    def all(self, path):
        out, url = [], ASC + path
        while url:
            st, data = http("GET", url, self.t)
            if st >= 400:
                log("ASC_GET_FAIL", url.split("?")[0], st,
                    json.dumps(data.get("errors") or data)[:400])
                break
            out += data.get("data", []) if isinstance(data.get("data"), list) else []
            url = (data.get("links") or {}).get("next")
        return out
    def iap_prices(self, iid):
        st, data = self.call("GET", f"/v2/inAppPurchases/{iid}/iapPriceSchedule"
                                    "?include=manualPrices,baseTerritory", quiet=True)
        prices, sched_id, base = [], None, None
        if data.get("data"):
            sched_id = data["data"]["id"]
            rel = (data["data"].get("relationships") or {})
            base = ((rel.get("baseTerritory") or {}).get("data") or {}).get("id")
            st, dp = self.call("GET", f"/v1/inAppPurchasePriceSchedules/{sched_id}"
                                      "/manualPrices?include=inAppPurchasePricePoint,territory&limit=200",
                               quiet=True)
            points = {i["id"]: i["attributes"].get("customerPrice")
                      for i in dp.get("included", []) if i["type"] == "inAppPurchasePricePoints"}
            for row in dp.get("data", []):
                r = row.get("relationships", {})
                terr = ((r.get("territory") or {}).get("data") or {}).get("id")
                ppid = ((r.get("inAppPurchasePricePoint") or {}).get("data") or {}).get("id")
                prices.append((terr, points.get(ppid)))
            auto = self.all(f"/v1/inAppPurchasePriceSchedules/{sched_id}/automaticPrices?limit=200")
            log("ASC_IAP_PRICE_SCHEDULE", iid, sched_id, "base", base,
                "manual", prices, "automatic_count", len(auto))
        else:
            log("ASC_IAP_PRICE_SCHEDULE NONE", iid)
        return prices

def padded_paywall():
    path = os.path.join(APP_SRC, "test/shots/paywall_en.png")
    if not os.path.exists(path):
        log("ASC_SHOT_REPO_MISSING", path); return None
    raw = open(path, "rb").read()
    accepted = {(1179, 2556), (1290, 2796), (1242, 2688), (1284, 2778),
                (750, 1334), (1242, 2208), (1125, 2436), (828, 1792),
                (1170, 2532), (1080, 2340), (1440, 3120), (1320, 2868)}
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        log("ASC_SHOT_REPO", path, im.size, len(raw))
        if im.size in accepted:
            return raw
        # pad (never crop) to 1179x2556 with the top-left background colour
        target = (1179, 2556)
        scale = min(target[0] / im.width, target[1] / im.height)
        resized = im.resize((round(im.width * scale), round(im.height * scale)),
                            Image.LANCZOS)
        bg = im.getpixel((2, 2))
        canvas = Image.new("RGB", target, bg)
        canvas.paste(resized, ((target[0] - resized.width) // 2,
                               (target[1] - resized.height) // 2))
        out = io.BytesIO(); canvas.save(out, "PNG")
        log("ASC_SHOT_PADDED", target, len(out.getvalue()))
        return out.getvalue()
    except Exception as exc:
        log("ASC_SHOT_PAD_FAIL", type(exc).__name__, str(exc)[:200])
        return None

def asc_read(asc):
    apps = [a for a in asc.all(f"/v1/apps?filter[bundleId]={PKG}&limit=10")
            if (a.get("attributes") or {}).get("bundleId") == PKG]
    if len(apps) != 1:
        log("ASC_IDENTITY_FAIL", len(apps)); return None
    app = apps[0]; aid = app["id"]; at = app["attributes"]
    log("ASC_APP", aid, repr(at.get("name")), at.get("bundleId"), "sku", at.get("sku"),
        "primaryLocale", at.get("primaryLocale"),
        "contentRights", at.get("contentRightsDeclaration"))
    versions = asc.all(f"/v1/apps/{aid}/appStoreVersions?limit=10")
    for v in versions:
        a = v["attributes"]
        log("ASC_VERSION", v["id"], a.get("versionString"), a.get("appStoreState"),
            "releaseType", a.get("releaseType"), "copyright", a.get("copyright"),
            "usesIdfa", a.get("usesIdfa"))
        locs = asc.all(f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=50")
        for l in locs:
            la = l["attributes"]
            log("ASC_VERSION_LOC", la.get("locale"), "desc_len", len(la.get("description") or ""),
                "keywords_len", len(la.get("keywords") or ""),
                "promo", bool(la.get("promotionalText")),
                "support", la.get("supportUrl"), "marketing", la.get("marketingUrl"),
                "terms_in_desc", "app-terms" in (la.get("description") or ""),
                "privacy_in_desc", "app-privacy" in (la.get("description") or ""))
        st, rd = asc.call("GET", f"/v1/appStoreVersions/{v['id']}/appStoreReviewDetail", quiet=True)
        rda = (rd.get("data") or {}).get("attributes") or {}
        log("ASC_REVIEW_DETAIL", st, "notes_len", len(rda.get("notes") or ""),
            "contact", rda.get("contactEmail"), rda.get("contactPhone"),
            "demoRequired", rda.get("demoAccountRequired"))
    infos = asc.all(f"/v1/apps/{aid}/appInfos?limit=10")
    for info in infos:
        st, d = asc.call("GET", f"/v1/appInfos/{info['id']}?include=primaryCategory,secondaryCategory",
                         quiet=True)
        rel = ((d.get("data") or {}).get("relationships") or {})
        log("ASC_APPINFO", info["id"], (info["attributes"] or {}).get("state"),
            "primary", ((rel.get("primaryCategory") or {}).get("data") or {}).get("id"),
            "secondary", ((rel.get("secondaryCategory") or {}).get("data") or {}).get("id"))
        locs = asc.all(f"/v1/appInfos/{info['id']}/appInfoLocalizations?limit=50")
        for l in locs:
            la = l["attributes"]
            log("ASC_INFO_LOC", la.get("locale"), repr(la.get("name")),
                "subtitle", repr(la.get("subtitle")), "privacy", la.get("privacyPolicyUrl"))
    st, d = asc.call("GET", f"/v2/appAvailabilities/{aid}", quiet=True)
    terr_avail = asc.all(f"/v2/appAvailabilities/{aid}/territoryAvailabilities?limit=200") if st < 400 else []
    log("ASC_APP_AVAILABILITY", st, "territories", len(terr_avail),
        "available_true", sum(1 for i in terr_avail if (i.get("attributes") or {}).get("available")),
        "availableInNew", ((d.get("data") or {}).get("attributes") or {}).get("availableInNewTerritories"))
    iaps = {}
    for x in asc.all(f"/v1/apps/{aid}/inAppPurchasesV2?limit=50"):
        a = x["attributes"]; iid = x["id"]
        locs = asc.all(f"/v2/inAppPurchases/{iid}/inAppPurchaseLocalizations?limit=50")
        vers = asc.all(f"/v2/inAppPurchases/{iid}/versions?limit=10")
        st, avail = asc.call("GET", f"/v2/inAppPurchases/{iid}/inAppPurchaseAvailability",
                             quiet=True)
        avail_terr = 0
        if avail.get("data"):
            avail_terr = len(asc.all(
                f"/v1/inAppPurchaseAvailabilities/{avail['data']['id']}"
                "/availableTerritories?limit=200"))
        st2, shot = asc.call("GET", f"/v2/inAppPurchases/{iid}/appStoreReviewScreenshot", quiet=True)
        shot_data = shot.get("data")
        shot_state = ((shot_data or {}).get("attributes") or {}).get("assetDeliveryState")
        prices = asc.iap_prices(iid)
        log("ASC_IAP", a.get("productId"), iid, "state", a.get("state"),
            "type", a.get("inAppPurchaseType"), "name", repr(a.get("name")),
            "familySharable", a.get("familySharable"),
            "reviewNote_len", len(a.get("reviewNote") or ""),
            "versions", [(v["id"], (v["attributes"] or {}).get("state")) for v in vers],
            "locs", [(l["attributes"].get("locale"), l["attributes"].get("name"),
                      l["attributes"].get("description"),
                      (l["attributes"] or {}).get("state")) for l in locs],
            "availability", bool(avail.get("data")), "avail_territories", avail_terr,
            "review_shot", bool(shot_data), "shot_state", shot_state,
            "prices", prices)
        iaps[a.get("productId")] = {"obj": x, "locs": locs, "vers": vers,
                                    "avail": avail.get("data"), "avail_terr": avail_terr,
                                    "shot": shot_data, "prices": prices}
    return {"id": aid, "versions": versions, "infos": infos, "iaps": iaps}

def asc_apply(asc, info, territories):
    aid = info["id"]
    raw = None
    for suf, target in PRICES.items():
        pid = f"{PKG}.{suf}"
        entry = info["iaps"].get(pid)
        if not entry:
            log("ASC_IAP_MISSING_NOT_CREATING", pid); continue
        iid = entry["obj"]["id"]; attrs = entry["obj"]["attributes"]
        patch = {}
        if len(attrs.get("reviewNote") or "") < 50:
            patch["reviewNote"] = REVIEW_NOTE
        if attrs.get("familySharable") is None:
            patch["familySharable"] = False
        if patch:
            st, _ = asc.call("PATCH", f"/v2/inAppPurchases/{iid}",
                             {"data": {"type": "inAppPurchases", "id": iid,
                                       "attributes": patch}})
            log("ASC_IAP_PATCH", pid, sorted(patch), st)
        # localizations
        have = {l["attributes"].get("locale"): l for l in entry["locs"]}
        vers = entry["vers"]
        if any(loc not in have for loc in IAP_NAMES[suf]) and not vers:
            for _ in range(6):
                vers = asc.all(f"/v2/inAppPurchases/{iid}/versions?limit=10")
                if vers:
                    break
                time.sleep(10)
            if not vers:
                st, d = asc.call("POST", "/v1/inAppPurchaseVersions",
                                 {"data": {"type": "inAppPurchaseVersions",
                                           "relationships": {"inAppPurchase": {
                                               "data": {"type": "inAppPurchases", "id": iid}}}}})
                log("ASC_IAP_VERSION_CREATE", pid, st)
                if st < 400 and d.get("data"):
                    vers = [d["data"]]
        for locale, (name, desc) in IAP_NAMES[suf].items():
            assert len(name) <= 30 and len(desc) <= 45, (locale, name, desc)
            if locale in have:
                la = have[locale]["attributes"]
                if la.get("name") != name or la.get("description") != desc:
                    lid = have[locale]["id"]
                    st, _ = asc.call("PATCH", f"/v2/inAppPurchaseLocalizations/{lid}",
                                     {"data": {"type": "inAppPurchaseLocalizations", "id": lid,
                                               "attributes": {"name": name, "description": desc}}})
                    log("ASC_IAP_LOC_PATCH", pid, locale, st)
            elif vers:
                st, _ = asc.call("POST", "/v2/inAppPurchaseLocalizations",
                                 {"data": {"type": "inAppPurchaseLocalizations",
                                           "attributes": {"locale": locale, "name": name,
                                                          "description": desc},
                                           "relationships": {"version": {
                                               "data": {"type": "inAppPurchaseVersions",
                                                        "id": vers[0]["id"]}}}}})
                log("ASC_IAP_LOC_CREATE", pid, locale, st)
            else:
                log("ASC_IAP_LOC_NO_VERSION", pid, locale)
        # availability
        if not entry["avail"]:
            st, _ = asc.call("POST", "/v1/inAppPurchaseAvailabilities",
                             {"data": {"type": "inAppPurchaseAvailabilities",
                                       "attributes": {"availableInNewTerritories": True},
                                       "relationships": {
                                           "inAppPurchase": {"data": {"type": "inAppPurchases", "id": iid}},
                                           "availableTerritories": {"data": [
                                               {"type": "territories", "id": t} for t in territories]}}}})
            log("ASC_IAP_AVAIL_CREATE", pid, st, "territories", len(territories))
        elif entry["avail_terr"] and entry["avail_terr"] < len(territories):
            avid = entry["avail"]["id"]
            st, _ = asc.call("PATCH", f"/v1/inAppPurchaseAvailabilities/{avid}",
                             {"data": {"type": "inAppPurchaseAvailabilities", "id": avid,
                                       "attributes": {"availableInNewTerritories": True},
                                       "relationships": {"availableTerritories": {"data": [
                                           {"type": "territories", "id": t} for t in territories]}}}})
            log("ASC_IAP_AVAIL_PATCH", pid, st, "was", entry["avail_terr"])
        # price schedule USA base
        usa = next((p for t, p in entry["prices"] if t == "USA"), None)
        if usa is None or abs(float(usa) - target) >= 0.005:
            pp = None
            for p in asc.all(f"/v2/inAppPurchases/{iid}/pricePoints?filter[territory]=USA&limit=200"):
                if p["attributes"].get("customerPrice") == fmt(target):
                    pp = p["id"]; break
            log("ASC_IAP_PRICE_POINT", pid, fmt(target), pp)
            if pp:
                st, _ = asc.call("POST", "/v1/inAppPurchasePriceSchedules",
                                 {"data": {"type": "inAppPurchasePriceSchedules",
                                           "relationships": {
                                               "inAppPurchase": {"data": {"type": "inAppPurchases", "id": iid}},
                                               "baseTerritory": {"data": {"type": "territories", "id": "USA"}},
                                               "manualPrices": {"data": [{"type": "inAppPurchasePrices",
                                                                          "id": "${price1}"}]}}},
                                  "included": [{"type": "inAppPurchasePrices", "id": "${price1}",
                                                "attributes": {"startDate": None},
                                                "relationships": {
                                                    "inAppPurchasePricePoint": {
                                                        "data": {"type": "inAppPurchasePricePoints", "id": pp}},
                                                    "territory": {"data": {"type": "territories", "id": "USA"}}}}]})
                log("ASC_IAP_PRICE_SCHEDULE_POST", pid, st)
        # review screenshot
        shot = entry["shot"]
        shot_state = ((shot or {}).get("attributes") or {}).get("assetDeliveryState", {}).get("state") if shot else None
        if shot and shot_state == "FAILED":
            asc.call("DELETE", f"/v1/inAppPurchaseAppStoreReviewScreenshots/{shot['id']}")
            shot = None
        if not shot:
            if raw is None:
                raw = padded_paywall()
            if raw:
                st, data = asc.call("POST", "/v1/inAppPurchaseAppStoreReviewScreenshots",
                                    {"data": {"type": "inAppPurchaseAppStoreReviewScreenshots",
                                              "attributes": {"fileName": "paywall_en.png",
                                                             "fileSize": len(raw)},
                                              "relationships": {"inAppPurchaseV2": {
                                                  "data": {"type": "inAppPurchases", "id": iid}}}}})
                if st < 400:
                    shot_id = data["data"]["id"]
                    for op in data["data"]["attributes"].get("uploadOperations") or []:
                        headers = {h["name"]: h["value"] for h in op.get("requestHeaders", [])}
                        chunk = raw[op["offset"]:op["offset"] + op["length"]]
                        req = urllib.request.Request(op["url"], data=chunk,
                                                     method=op["method"], headers=headers)
                        with urllib.request.urlopen(req, timeout=300) as resp:
                            log("ASC_SHOT_UPLOAD_PART", pid, resp.status, len(chunk))
                    st, _ = asc.call("PATCH", f"/v1/inAppPurchaseAppStoreReviewScreenshots/{shot_id}",
                                     {"data": {"type": "inAppPurchaseAppStoreReviewScreenshots",
                                               "id": shot_id,
                                               "attributes": {"uploaded": True,
                                                              "sourceFileChecksum": hashlib.md5(raw).hexdigest()}}})
                    log("ASC_IAP_SHOT_UPLOAD", pid, shot_id, st)
            else:
                log("ASC_IAP_SHOT_NO_SOURCE", pid)

def asc_section():
    log("===== APPLE =====")
    asc = Asc()
    info = asc_read(asc)
    if not info or not APPLY:
        return
    territories = [t["id"] for t in asc.all("/v1/territories?limit=200")]
    log("ASC_TERRITORIES", len(territories))
    asc_apply(asc, info, territories)
    log("ASC_WAIT_STATE_SETTLE 20s"); time.sleep(20)
    log("ASC_READBACK_BEGIN")
    asc_read(asc)

# ---------------- RevenueCat ----------------
RC = "https://api.revenuecat.com/v2"
RC_KEY = os.environ.get("REVENUECAT_DEV_KEY", "").strip()
def rc_call(method, path, body=None):
    st, data = http(method, RC + path, RC_KEY, body)
    log("RC", method, path.split("?")[0], st)
    if st >= 400:
        log("RC_ERR", json.dumps(data)[:500])
    return st, data
def rc_items(path):
    out, url = [], path
    while url:
        st, data = http("GET", RC + url, RC_KEY)
        if st >= 400:
            log("RC_GET_FAIL", url, st, json.dumps(data)[:400]); break
        out += data.get("items", [])
        nxt = data.get("next_page")
        url = nxt.replace(RC, "") if nxt else None
    return out

def rc_read():
    apps = rc_items(f"/projects/{RC_PROJECT}/apps?limit=100")
    store_ids = {}
    for a in apps:
        det = a.get("app_store") or a.get("play_store") or {}
        store_ids[a["id"]] = a.get("type")
        flags = {k: v for k, v in det.items() if isinstance(v, bool)}
        log("RC_APP", a["id"], a.get("type"), a.get("name"),
            det.get("bundle_id") or det.get("package_name"), flags,
            "vendor_set", bool(det.get("app_store_connect_vendor_number")))
    products = rc_items(f"/projects/{RC_PROJECT}/products?limit=100")
    for p in sorted(products, key=lambda x: (str(x.get("app_id")), str(x.get("store_identifier")))):
        log("RC_PRODUCT", store_ids.get(p.get("app_id")), p.get("store_identifier"),
            p.get("type"), p["id"], p.get("state"), "app_id", p.get("app_id"))
    ents = rc_items(f"/projects/{RC_PROJECT}/entitlements?limit=100")
    ent_map = {}
    for e in ents:
        attached = rc_items(f"/projects/{RC_PROJECT}/entitlements/{e['id']}/products?limit=100")
        ent_map[e.get("lookup_key")] = (e, attached)
        log("RC_ENTITLEMENT", e.get("lookup_key"), e["id"], "count", len(attached),
            sorted((store_ids.get(p.get("app_id")), p.get("store_identifier"), p["id"]) for p in attached))
    offerings = rc_items(f"/projects/{RC_PROJECT}/offerings?limit=100")
    off_map = {}
    for o in offerings:
        pkgs = rc_items(f"/projects/{RC_PROJECT}/offerings/{o['id']}/packages?limit=100")
        off_map[o.get("lookup_key")] = (o, pkgs)
        for pk in pkgs:
            attached = rc_items(f"/projects/{RC_PROJECT}/packages/{pk['id']}/products?limit=100")
            def ref(p):
                inner = p.get("product") or p
                return (store_ids.get(inner.get("app_id")), inner.get("store_identifier"), inner.get("id"))
            pk["_refs"] = sorted(ref(p) for p in attached)
            log("RC_PACKAGE", o.get("lookup_key"), "current" if o.get("is_current") else "",
                pk.get("lookup_key"), pk["id"], pk["_refs"])
    return {"apps": apps, "products": products, "entitlements": ent_map,
            "offerings": off_map, "store_ids": store_ids}

def rc_section():
    log("===== REVENUECAT =====")
    if not RC_KEY:
        log("RC_NO_KEY"); return
    state = rc_read()
    if not APPLY:
        return
    by_type = {a["type"]: a for a in state["apps"] if a.get("type") in ("play_store", "app_store")}
    # identity guard
    for typ, a in by_type.items():
        det = a.get("app_store") or a.get("play_store") or {}
        ident = det.get("bundle_id") or det.get("package_name")
        if ident != PKG:
            log("RC_IDENTITY_FAIL", typ, ident); return
    wanted = []  # (suf, store_type, store_identifier)
    for suf in PRICES:
        wanted.append((suf, "app_store", f"{PKG}.{suf}"))
        wanted.append((suf, "play_store", suf))
    have = {(p.get("app_id"), p.get("store_identifier")): p for p in state["products"]}
    prod_ids = {}
    for suf, store_type, sid in wanted:
        app = by_type.get(store_type)
        if not app:
            log("RC_NO_APP", store_type, suf); continue
        prod = have.get((app["id"], sid))
        if prod is None and store_type == "play_store":
            # try renaming the bundle-prefixed Android record first
            wrong = have.get((app["id"], f"{PKG}.{suf}"))
            if wrong:
                st, _ = rc_call("POST", f"/projects/{RC_PROJECT}/products/{wrong['id']}",
                                {"store_identifier": sid})
                log("RC_PRODUCT_RENAME_TRY", wrong["id"], f"{PKG}.{suf}", "->", sid, st)
                if st < 400:
                    time.sleep(2)
                    check = rc_items(f"/projects/{RC_PROJECT}/products?limit=100")
                    renamed = next((p for p in check if p["id"] == wrong["id"]
                                    and p.get("store_identifier") == sid), None)
                    if renamed:
                        prod = renamed
                        log("RC_PRODUCT_RENAMED", prod["id"], sid)
        if prod is None:
            st, data = rc_call("POST", f"/projects/{RC_PROJECT}/products",
                               {"store_identifier": sid, "app_id": app["id"],
                                "type": "one_time" if store_type == "play_store" else "non_consumable",
                                "display_name": IAP_NAMES[suf]["en-US"][0]})
            log("RC_PRODUCT_CREATE", store_type, sid, st)
            if st >= 400:
                continue
            prod = data
        prod_ids[(suf, store_type)] = prod["id"]
    correct_ids = sorted(set(prod_ids.values()))
    # entitlement pro
    ents = state["entitlements"]
    if "pro" not in ents:
        st, data = rc_call("POST", f"/projects/{RC_PROJECT}/entitlements",
                           {"lookup_key": "pro", "display_name": "Pro"})
        log("RC_ENTITLEMENT_CREATE", st)
        if st < 400:
            ents["pro"] = (data, [])
    if "pro" in ents and correct_ids:
        st, _ = rc_call("POST", f"/projects/{RC_PROJECT}/entitlements/{ents['pro'][0]['id']}"
                                "/actions/attach_products", {"product_ids": correct_ids})
        log("RC_ENTITLEMENT_ATTACH", st, len(correct_ids))
    # default offering: two packages so both products reach the paywall
    offerings = state["offerings"]
    if "default" not in offerings:
        st, data = rc_call("POST", f"/projects/{RC_PROJECT}/offerings",
                           {"lookup_key": "default", "display_name": "Default"})
        log("RC_OFFERING_CREATE default", st)
        if st < 400:
            offerings["default"] = (data, [])
    if "default" in offerings:
        off, pkgs = offerings["default"]
        if not off.get("is_current"):
            st, _ = rc_call("POST", f"/projects/{RC_PROJECT}/offerings/{off['id']}",
                            {"is_current": True})
            log("RC_OFFERING_CURRENT", st)
        plan = [("pro_lifetime", "$rc_lifetime", 1),
                ("pro_lifetime_offer", "lifetime_offer", 2)]
        # reuse an existing package key already holding the product
        existing_key = {}
        for pk in pkgs:
            for store_type, sid, _pid in pk.get("_refs", []):
                existing_key[sid] = pk.get("lookup_key")
        pkg_map = {pk.get("lookup_key"): pk for pk in pkgs}
        for suf, key, pos in plan:
            ids = [prod_ids[(suf, t)] for t in ("play_store", "app_store")
                   if (suf, t) in prod_ids]
            if not ids:
                continue
            for sid in (suf, f"{PKG}.{suf}"):
                if sid in existing_key and existing_key[sid] != "$rc_lifetime" or \
                   (suf == "pro_lifetime" and sid in existing_key):
                    key = existing_key[sid]; break
            pk = pkg_map.get(key)
            if pk is None:
                st, data = rc_call("POST", f"/projects/{RC_PROJECT}/offerings/{off['id']}/packages",
                                   {"lookup_key": key,
                                    "display_name": IAP_NAMES[suf]["en-US"][0],
                                    "position": pos})
                log("RC_PACKAGE_CREATE", key, st)
                if st >= 400:
                    continue
                pk = data; pkg_map[key] = pk
            st, _ = rc_call("POST", f"/projects/{RC_PROJECT}/packages/{pk['id']}"
                                    "/actions/attach_products",
                            {"products": [{"product_id": i, "eligibility_criteria": "all"}
                                          for i in ids]})
            log("RC_PACKAGE_ATTACH", key, st, len(ids))
    # detach + archive wrong Android bundle-prefixed products (only if a
    # correct replacement exists and the wrong one was not renamed)
    state2 = rc_read()
    android = by_type.get("play_store")
    if android:
        for suf in PRICES:
            wrong = next((p for p in state2["products"]
                          if p.get("app_id") == android["id"]
                          and p.get("store_identifier") == f"{PKG}.{suf}"), None)
            if not wrong or (suf, "play_store") not in prod_ids:
                continue
            wid = wrong["id"]
            if "pro" in state2["entitlements"]:
                st, _ = rc_call("POST", f"/projects/{RC_PROJECT}/entitlements/"
                                        f"{state2['entitlements']['pro'][0]['id']}"
                                        "/actions/detach_products", {"product_ids": [wid]})
                log("RC_ENTITLEMENT_DETACH_WRONG", wid, st)
            for lookup, (off, pkgs) in state2["offerings"].items():
                for pk in pkgs:
                    if any(r[2] == wid for r in pk.get("_refs", [])):
                        st, _ = rc_call("POST", f"/projects/{RC_PROJECT}/packages/{pk['id']}"
                                                "/actions/detach_products",
                                        {"products": [{"product_id": wid}]})
                        log("RC_PACKAGE_DETACH_WRONG", lookup, pk.get("lookup_key"), wid, st)
                        if st >= 400:
                            st, _ = rc_call("POST", f"/projects/{RC_PROJECT}/packages/{pk['id']}"
                                                    "/actions/detach_products",
                                            {"product_ids": [wid]})
                            log("RC_PACKAGE_DETACH_WRONG_ALT", wid, st)
            st, _ = rc_call("POST", f"/projects/{RC_PROJECT}/products/{wid}/actions/archive", {})
            log("RC_PRODUCT_ARCHIVE_WRONG", wid, f"{PKG}.{suf}", st)
            if st >= 400:
                st, _ = rc_call("DELETE", f"/projects/{RC_PROJECT}/products/{wid}")
                log("RC_PRODUCT_DELETE_WRONG", wid, st)
    # credentials: push only missing
    for app in by_type.values():
        det = app.get("app_store") or app.get("play_store") or {}
        if app["type"] == "app_store":
            missing = not all(det.get(k) for k in ("app_store_connect_api_key_configured",
                                                   "subscription_key_configured"))
            log("RC_IOS_CREDENTIALS missing", missing,
                "vendor_set", bool(det.get("app_store_connect_vendor_number")))
            if missing:
                body = {"app_store": {
                    "bundle_id": PKG,
                    "app_store_connect_api_key": os.environ.get("ASC_KEY_P8", "").strip(),
                    "app_store_connect_api_key_id": ASC_KEY_ID,
                    "app_store_connect_api_key_issuer": ASC_ISSUER_ID,
                    "subscription_private_key": os.environ.get("ASC_SUBSCRIPTION_KEY_P8", "").strip(),
                    "subscription_key_id": os.environ.get("ASC_SUBSCRIPTION_KEY_ID", "").strip(),
                    "subscription_key_issuer": os.environ.get("ASC_SUBSCRIPTION_ISSUER_ID", "").strip(),
                    "app_store_connect_vendor_number": "91129713"}}
                body["app_store"] = {k: v for k, v in body["app_store"].items() if v}
                st, _ = rc_call("POST", f"/projects/{RC_PROJECT}/apps/{app['id']}", body)
                log("RC_CREDENTIALS_IOS_PUSH", st)
        if app["type"] == "play_store":
            configured = det.get("play_service_account_credentials_configured")
            log("RC_PLAY_CREDENTIALS configured", configured)
            if not configured:
                sa = ""
                for name in ("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON", "FIREBASE_SA_JSON", "PLAY_SA_JSON"):
                    if os.environ.get(name, "").strip():
                        sa = os.environ[name].strip(); break
                if sa:
                    st, _ = rc_call("POST", f"/projects/{RC_PROJECT}/apps/{app['id']}",
                                    {"play_store": {"package_name": PKG,
                                                    "play_service_account_credentials_json": sa}})
                    log("RC_CREDENTIALS_PLAY_PUSH", st)
    log("RC_READBACK_BEGIN")
    rc_read()

def main():
    log("MODE", MODE, "pkg", PKG)
    log("SECRETS_PRESENT", {n: bool(os.environ.get(n, "").strip()) for n in (
        "ASC_KEY_P8", "REVENUECAT_DEV_KEY", "ASC_SUBSCRIPTION_KEY_P8",
        "ASC_SUBSCRIPTION_KEY_ID", "ASC_SUBSCRIPTION_ISSUER_ID", "FIREBASE_SA_JSON")})
    for name, fn in (("APPLE", asc_section), ("PLAY", play_section), ("RC", rc_section)):
        try:
            fn()
        except SystemExit:
            raise
        except Exception:
            import traceback; log(name + "_EXCEPTION"); traceback.print_exc()
    log("MILEAGE_PRODUCTS_FIX_DONE", MODE)

if __name__ == "__main__":
    main()
