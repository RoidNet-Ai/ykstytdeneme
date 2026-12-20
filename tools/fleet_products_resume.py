#!/usr/bin/env python3
"""Fleet products resume 2026-12-20: 5 exam apps + pmpprep lifetime.

Modes: state (read-only) | apply (idempotent completion + parity).
Guard rails:
- Only com.roidnet.{asvabprep,ielts,nclexrn,realestateprep,satprep,pmpprep};
  identity verified live on Play (package in URL + tracks), Apple
  (bundleId exact) and RevenueCat (bundle/package) before any write.
- Never deletes anything. Never creates/deletes Apple discount records
  for the 5 exam apps (Muhammad decision pending on old empty records);
  no new identifiers invented anywhere.
- Price changes only toward the code/competitor-study target and only
  when the app is not live (Apple version READY_FOR_SALE or Play
  production completed => report mismatch, do not touch price).
- pmpprep Play lifetime products created at the live Apple US price.
- Never submits/publishes/withdraws a version; no certificates.
- Secrets from CI env only, never printed.
"""
import base64
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

MODE = sys.argv[1] if len(sys.argv) > 1 else "state"
APPLY = MODE == "apply"
ONLY = sys.argv[2] if len(sys.argv) > 2 else None
ASC_KEY_ID = os.environ.get("ASC_KEY_ID", "XNCL6YSP92")
ASC_ISSUER_ID = os.environ.get(
    "ASC_ISSUER_ID", "b2ce6a35-e81a-49bf-8d70-71266b8ae739")

SUFFIXES = ["pro_weekly", "pro_monthly", "pro_yearly", "pro_lifetime",
            "pro_yearly_discount", "pro_lifetime_discount"]
MAIN = SUFFIXES[:4]
DISCOUNT = SUFFIXES[4:]
PERIODS = {"pro_weekly": "P1W", "pro_monthly": "P1M", "pro_yearly": "P1Y",
           "pro_yearly_discount": "P1Y"}
APPLE_PERIODS = {"pro_weekly": "ONE_WEEK", "pro_monthly": "ONE_MONTH",
                 "pro_yearly": "ONE_YEAR", "pro_yearly_discount": "ONE_YEAR"}
PKG_KEYS = {"pro_weekly": "$rc_weekly", "pro_monthly": "$rc_monthly",
            "pro_yearly": "$rc_annual", "pro_lifetime": "$rc_lifetime",
            "pro_yearly_discount": "$rc_annual",
            "pro_lifetime_discount": "$rc_lifetime"}

# targets from code / competitor studies in each repo (verified 2026-12-20)
APPS = {
    "asvabprep": {"targets": {"pro_weekly": 3.99, "pro_monthly": 9.99,
                              "pro_yearly": 29.99, "pro_lifetime": 39.99,
                              "pro_yearly_discount": 19.99,
                              "pro_lifetime_discount": 29.99},
                  "ar": True, "es": False, "exam": "ASVAB"},
    "ielts": {"targets": {"pro_weekly": 2.99, "pro_monthly": 6.99,
                          "pro_yearly": 29.99, "pro_lifetime": 49.99,
                          "pro_yearly_discount": 19.99,
                          "pro_lifetime_discount": 34.99},
              "ar": True, "es": False, "exam": "IELTS"},
    "nclexrn": {"targets": {"pro_weekly": 2.99, "pro_monthly": 7.99,
                            "pro_yearly": 54.99, "pro_lifetime": 79.99,
                            "pro_yearly_discount": 39.99,
                            "pro_lifetime_discount": 59.99},
                "ar": True, "es": False, "exam": "NCLEX-RN"},
    "realestateprep": {"targets": {"pro_weekly": 3.99, "pro_monthly": 8.99,
                                   "pro_yearly": 34.99, "pro_lifetime": 49.99,
                                   "pro_yearly_discount": 24.99,
                                   "pro_lifetime_discount": 39.99},
                       "ar": False, "es": False, "exam": "real estate exam"},
    "satprep": {"targets": {"pro_weekly": 2.99, "pro_monthly": 6.99,
                            "pro_yearly": 24.99, "pro_lifetime": 34.99,
                            "pro_yearly_discount": 17.99,
                            "pro_lifetime_discount": 24.99},
                "ar": True, "es": False, "exam": "SAT"},
    "pmpprep": {"targets": {"pro_weekly": 6.99, "pro_monthly": 14.99,
                            "pro_yearly": 59.99, "pro_lifetime": 99.99,
                            "pro_yearly_discount": 44.99,
                            "pro_lifetime_discount": 74.99},
                "ar": True, "es": True, "exam": "PMP"},
}

NAMES = {
    "pro_weekly": {"en-US": ("Pro Weekly", "All questions open, no ads. Renews weekly."),
                   "ar-SA": ("Pro أسبوعي", "كل الأسئلة مفتوحة وبلا إعلانات. يتجدد أسبوعيًا."),
                   "es-ES": ("Pro Semanal", "Todas las preguntas abiertas, sin anuncios. Se renueva semanalmente.")},
    "pro_monthly": {"en-US": ("Pro Monthly", "All questions open, no ads. Renews monthly."),
                    "ar-SA": ("Pro شهري", "كل الأسئلة مفتوحة وبلا إعلانات. يتجدد شهريًا."),
                    "es-ES": ("Pro Mensual", "Todas las preguntas abiertas, sin anuncios. Se renueva mensualmente.")},
    "pro_yearly": {"en-US": ("Pro Yearly", "All questions open, no ads. Renews yearly."),
                   "ar-SA": ("Pro سنوي", "كل الأسئلة مفتوحة وبلا إعلانات. يتجدد سنويًا."),
                   "es-ES": ("Pro Anual", "Todas las preguntas abiertas, sin anuncios. Se renueva anualmente.")},
    "pro_yearly_discount": {"en-US": ("Pro Yearly Offer", "All questions open, no ads. Renews yearly."),
                            "ar-SA": ("Pro سنوي - عرض", "كل الأسئلة مفتوحة وبلا إعلانات. يتجدد سنويًا."),
                            "es-ES": ("Pro Anual Oferta", "Todas las preguntas abiertas, sin anuncios. Se renueva anualmente.")},
    "pro_lifetime": {"en-US": ("Pro Lifetime", "All questions open, no ads, forever."),
                     "ar-SA": ("Pro مدى الحياة", "كل الأسئلة مفتوحة وبلا إعلانات مدى الحياة."),
                     "es-ES": ("Pro De por vida", "Todas las preguntas abiertas, sin anuncios, para siempre.")},
    "pro_lifetime_discount": {"en-US": ("Pro Lifetime Offer", "All questions open, no ads, forever."),
                              "ar-SA": ("Pro مدى الحياة - عرض", "كل الأسئلة مفتوحة وبلا إعلانات مدى الحياة."),
                              "es-ES": ("Pro De por vida Oferta", "Todas las preguntas abiertas, sin anuncios, para siempre.")},
}
PLAY_LANG = {"en-US": "en-US", "ar-SA": "ar", "es-ES": "es-ES"}


def log(*a):
    print(*a, flush=True)


def http(method, url, token, body=None, timeout=180):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = resp.read().decode()
            return resp.status, json.loads(payload or "{}")
    except urllib.error.HTTPError as e:
        payload = e.read().decode(errors="replace")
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
    for name in ("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON", "FIREBASE_SA_JSON",
                 "PLAY_SA_JSON"):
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
    key = serialization.load_pem_private_key(
        sa["private_key"].encode(), password=None)
    sig = key.sign(f"{header}.{claim}".encode(),
                   padding.PKCS1v15(), hashes.SHA256())
    body = urllib.parse.urlencode({
        "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
        "assertion": f"{header}.{claim}.{b64url(sig)}"}).encode()
    req = urllib.request.Request(
        "https://oauth2.googleapis.com/token", data=body, method="POST")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read())["access_token"]


def money(v, cur="USD"):
    u = int(v)
    n = int(round((v - u) * 1e9))
    if n >= 1000000000:
        u, n = u + 1, n - 1000000000
    q = {"currencyCode": cur, "units": str(u)}
    if n:
        q["nanos"] = n
    return q


def mval(p):
    return int(p.get("units", "0")) + p.get("nanos", 0) / 1e9 if p else None


ZERO_DECIMAL = ("JPY", "KRW", "VND", "IDR", "CLP", "COP", "HUF", "TWD",
                "XOF", "XAF", "ISK", "UGX", "PYG", "KHR", "LAK", "MMK")


def snap(p, f):
    if f == 1.0:
        return p
    cur = p["currencyCode"]
    v = mval(p) * f
    if cur in ZERO_DECIMAL:
        v = round(v / 100) * 100 if v >= 10000 else \
            round(v / 10) * 10 if v >= 1000 else round(v)
    elif v >= 10:
        v = round(v) - 0.01
    else:
        v = round(v, 2)
    return money(max(v, 0.01), cur)


def play_pid(pkg, suf):
    # qualified discount subscription id exceeds Play length limit;
    # realestateprep RC already uses plain subscription ids, match them
    if suf == "pro_yearly_discount":
        return suf
    if pkg == "com.roidnet.realestateprep" and suf in PERIODS:
        return suf
    return f"{pkg}.{suf}"


def play_listings(app, suf, benefits=False):
    cfg = APPS[app]
    out = []
    for locale, (title, desc) in NAMES[suf].items():
        if locale == "ar-SA" and not cfg["ar"]:
            continue
        if locale == "es-ES" and not cfg["es"]:
            continue
        item = {"languageCode": PLAY_LANG[locale], "title": title,
                "description": desc}
        if benefits:
            item["benefits"] = ["Unlock all questions"]
        out.append(item)
    return out


class Play:
    def __init__(self, token, pkg):
        self.t = token
        self.pkg = pkg
        self.B = ("https://androidpublisher.googleapis.com/androidpublisher"
                  f"/v3/applications/{pkg}")

    def call(self, method, path, body=None):
        st, data = http(method, self.B + path, self.t, body)
        log("PLAY", self.pkg, method, path.split("?")[0], st)
        if st >= 400:
            log("PLAY_ERR", json.dumps(data)[:700])
        return st, data

    def convert(self, usd):
        st, data = self.call("POST", "/pricing:convertRegionPrices",
                             {"price": money(usd)})
        if st >= 400:
            return {}, {}
        return (data.get("convertedRegionPrices", {}),
                data.get("convertedOtherRegionsPrice", {}))

    def production_live(self):
        st, edit = self.call("POST", "/edits", {})
        if st >= 400:
            return None
        eid = edit.get("id")
        live = False
        st, tracks = self.call("GET", f"/edits/{eid}/tracks")
        for tr in tracks.get("tracks", []):
            for rel in tr.get("releases", []):
                log("PLAY_TRACK", self.pkg, tr.get("track"),
                    rel.get("status"), rel.get("versionCodes"))
                if tr.get("track") == "production" and \
                        rel.get("status") == "completed":
                    live = True
        self.call("DELETE", f"/edits/{eid}")
        return live

    def read(self):
        subs, otps = {}, {}
        st, data = self.call("GET", "/subscriptions")
        for s in data.get("subscriptions", []):
            subs[s["productId"]] = s
            for bp in s.get("basePlans", []):
                us = next((c.get("price") for c in bp.get("regionalConfigs", [])
                           if c.get("regionCode") == "US"), None)
                log("PLAY_SUB", self.pkg, s["productId"], bp.get("basePlanId"),
                    bp.get("state"), "US", fmt(mval(us)),
                    "regions", len(bp.get("regionalConfigs", [])),
                    "listings", [(l.get("languageCode"), l.get("title"))
                                 for l in s.get("listings", [])])
        st, data = self.call("GET", "/oneTimeProducts")
        for s in data.get("oneTimeProducts", []):
            otps[s["productId"]] = s
            for po in s.get("purchaseOptions", []):
                cfgs = po.get("regionalPricingAndAvailabilityConfigs", [])
                us = next((c.get("price") for c in cfgs
                           if c.get("regionCode") == "US"), None)
                log("PLAY_OTP", self.pkg, s["productId"],
                    po.get("purchaseOptionId"), po.get("state"),
                    "US", fmt(mval(us)), "regions", len(cfgs),
                    "listings", [(l.get("languageCode"), l.get("title"))
                                 for l in s.get("listings", [])])
        return subs, otps

    def us_price(self, subs, otps, suf):
        pid = play_pid(self.pkg, suf)
        if suf in PERIODS:
            s = subs.get(pid)
            if not s:
                return None, None
            for bp in s.get("basePlans", []):
                us = next((c.get("price") for c in bp.get("regionalConfigs", [])
                           if c.get("regionCode") == "US"), None)
                if us:
                    return mval(us), bp.get("basePlanId")
            return None, (s.get("basePlans") or [{}])[0].get("basePlanId")
        s = otps.get(pid)
        if not s:
            return None, None
        for po in s.get("purchaseOptions", []):
            us = next((c.get("price") for c in
                       po.get("regionalPricingAndAvailabilityConfigs", [])
                       if c.get("regionCode") == "US"), None)
            if us:
                return mval(us), po.get("purchaseOptionId")
        return None, None

    def ensure_sub(self, app, suf, target, subs, live):
        pid = play_pid(self.pkg, suf)
        if pid not in subs:
            conv, other = self.convert(target)
            regional = [{"regionCode": rc, "newSubscriberAvailability": True,
                         "price": (p.get("price") if isinstance(p, dict)
                                   and "price" in p else p)}
                        for rc, p in conv.items()]
            if not any(x["regionCode"] == "US" for x in regional):
                regional.append({"regionCode": "US",
                                 "newSubscriberAvailability": True,
                                 "price": money(target)})
            bp_id = suf.replace("pro_", "").replace("_", "-")
            body = {"productId": pid,
                    "listings": play_listings(app, suf, benefits=True),
                    "basePlans": [{
                        "basePlanId": bp_id,
                        "autoRenewingBasePlanType": {
                            "billingPeriodDuration": PERIODS[suf],
                            "gracePeriodDuration": "P3D",
                            "resubscribeState": "RESUBSCRIBE_STATE_ACTIVE"},
                        "regionalConfigs": regional,
                        "otherRegionsConfig": {
                            "usdPrice": (other or {}).get(
                                "usdPrice", money(target)),
                            "eurPrice": (other or {}).get(
                                "eurPrice", money(round(target * 0.92, 2),
                                                  "EUR")),
                            "newSubscriberAvailability": True}}]}
            st, _ = self.call(
                "POST",
                f"/subscriptions?productId={pid}&regionsVersion.version=2026/01",
                body)
            log("PLAY_CREATE_SUB", self.pkg, pid, st, "US", fmt(target))
            if st < 400:
                st2, _ = self.call(
                    "POST", f"/subscriptions/{pid}/basePlans/{bp_id}:activate",
                    {})
                log("PLAY_ACTIVATE_SUB", self.pkg, pid, bp_id, st2)
            return
        s = subs[pid]
        # listings: merge missing locales only
        have = {l.get("languageCode") for l in s.get("listings", [])}
        want = play_listings(app, suf, benefits=True)
        if any(w["languageCode"] not in have for w in want):
            merged = list(s.get("listings", [])) + \
                [w for w in want if w["languageCode"] not in have]
            st, _ = self.call(
                "PATCH",
                f"/subscriptions/{pid}?updateMask=listings"
                "&regionsVersion.version=2026/01",
                {"productId": pid, "listings": merged})
            log("PLAY_PATCH_LISTINGS", self.pkg, pid, st)
        for bp in s.get("basePlans", []):
            if bp.get("state") != "ACTIVE":
                st, _ = self.call(
                    "POST",
                    f"/subscriptions/{pid}/basePlans/{bp['basePlanId']}:activate",
                    {})
                log("PLAY_ACTIVATE_SUB", self.pkg, pid, bp["basePlanId"], st)
        # price parity
        us, _bp = self.us_price(subs, {}, suf)
        if us is not None and abs(us - target) >= 0.005:
            if live:
                log("PLAY_PRICE_MISMATCH_LIVE_NOT_TOUCHED", self.pkg, suf,
                    fmt(us), "target", fmt(target))
                return
            st, x = self.call("GET", f"/subscriptions/{pid}")
            if st >= 400:
                return
            rv = (x.get("regionsVersion") or {}).get("version", "2026/01")
            changed = False
            for bp in x.get("basePlans", []):
                rc = {c["regionCode"]: c for c in bp.get("regionalConfigs", [])}
                old = mval(rc["US"]["price"]) if "US" in rc else None
                if old is None or abs(old - target) < 0.005:
                    continue
                f = target / old
                for code, cfg in rc.items():
                    cfg["price"] = money(target) if code == "US" \
                        else snap(cfg["price"], f)
                o = bp.get("otherRegionsConfig") or {}
                if o.get("usdPrice"):
                    o["usdPrice"] = money(target)
                if o.get("eurPrice"):
                    o["eurPrice"] = snap(o["eurPrice"], f)
                bp.pop("state", None)
                changed = True
            if changed:
                st, _ = self.call(
                    "PATCH",
                    f"/subscriptions/{pid}?updateMask=basePlans"
                    f"&regionsVersion.version={rv}", x)
                log("PLAY_PRICE_PATCH_SUB", self.pkg, suf, fmt(us), "->",
                    fmt(target), st)

    def ensure_otp(self, app, suf, target, otps, live):
        pid = play_pid(self.pkg, suf)
        if pid not in otps:
            conv, other = self.convert(target)
            regional = [{"regionCode": rc,
                         "price": (p.get("price") if isinstance(p, dict)
                                   and "price" in p else p),
                         "availability": "AVAILABLE"}
                        for rc, p in conv.items()]
            if not any(x["regionCode"] == "US" for x in regional):
                regional.append({"regionCode": "US", "price": money(target),
                                 "availability": "AVAILABLE"})
            body = {"packageName": self.pkg, "productId": pid,
                    "listings": play_listings(app, suf),
                    "purchaseOptions": [{
                        "purchaseOptionId": "buy",
                        "buyOption": {"legacyCompatible": True},
                        "regionalPricingAndAvailabilityConfigs": regional,
                        "newRegionsConfig": {
                            "usdPrice": (other or {}).get(
                                "usdPrice", money(target)),
                            "eurPrice": (other or {}).get(
                                "eurPrice", money(round(target * 0.92, 2),
                                                  "EUR")),
                            "availability": "AVAILABLE"}}]}
            st, _ = self.call("POST", "/oneTimeProducts:batchUpdate",
                              {"requests": [{
                                  "oneTimeProduct": body,
                                  "updateMask": "listings,purchaseOptions",
                                  "regionsVersion": {"version": "2026/01"},
                                  "allowMissing": True,
                                  "latencyTolerance":
                                  "PRODUCT_UPDATE_LATENCY_TOLERANCE_"
                                  "LATENCY_TOLERANT"}]})
            log("PLAY_CREATE_OTP", self.pkg, pid, st, "US", fmt(target))
            if st < 400:
                st2, _ = self.call(
                    "POST",
                    f"/oneTimeProducts/{pid}/purchaseOptions:batchUpdateStates",
                    {"requests": [{"activatePurchaseOptionRequest": {
                        "packageName": self.pkg, "productId": pid,
                        "purchaseOptionId": "buy"}}]})
                log("PLAY_ACTIVATE_OTP", self.pkg, pid, "buy", st2)
            return
        s = otps[pid]
        have = {l.get("languageCode") for l in s.get("listings", [])}
        want = play_listings(app, suf)
        if any(w["languageCode"] not in have for w in want):
            merged = list(s.get("listings", [])) + \
                [w for w in want if w["languageCode"] not in have]
            st, _ = self.call("POST", "/oneTimeProducts:batchUpdate",
                              {"requests": [{
                                  "oneTimeProduct": {
                                      "packageName": self.pkg,
                                      "productId": pid, "listings": merged},
                                  "updateMask": "listings",
                                  "regionsVersion": {"version": "2026/01"},
                                  "latencyTolerance":
                                  "PRODUCT_UPDATE_LATENCY_TOLERANCE_"
                                  "LATENCY_TOLERANT"}]})
            log("PLAY_PATCH_LISTINGS_OTP", self.pkg, pid, st)
        for po in s.get("purchaseOptions", []):
            if po.get("state") != "ACTIVE":
                st, _ = self.call(
                    "POST",
                    f"/oneTimeProducts/{pid}/purchaseOptions:batchUpdateStates",
                    {"requests": [{"activatePurchaseOptionRequest": {
                        "packageName": self.pkg, "productId": pid,
                        "purchaseOptionId": po["purchaseOptionId"]}}]})
                log("PLAY_ACTIVATE_OTP", self.pkg, pid,
                    po["purchaseOptionId"], st)
        us, _po = self.us_price({}, otps, suf)
        if us is not None and abs(us - target) >= 0.005:
            if live:
                log("PLAY_PRICE_MISMATCH_LIVE_NOT_TOUCHED", self.pkg, suf,
                    fmt(us), "target", fmt(target))
                return
            st, x = self.call("GET", f"/oneTimeProducts/{pid}")
            if st >= 400:
                return
            rv = (x.get("regionsVersion") or {}).get("version", "2026/01")
            changed = False
            for po in x.get("purchaseOptions", []):
                rc = {c["regionCode"]: c for c in
                      po.get("regionalPricingAndAvailabilityConfigs", [])}
                old = mval(rc["US"]["price"]) if "US" in rc else None
                if old is None or abs(old - target) < 0.005:
                    continue
                f = target / old
                for code, cfg in rc.items():
                    cfg["price"] = money(target) if code == "US" \
                        else snap(cfg["price"], f)
                n = po.get("newRegionsConfig") or {}
                if n.get("usdPrice"):
                    n["usdPrice"] = money(target)
                if n.get("eurPrice"):
                    n["eurPrice"] = snap(n["eurPrice"], f)
                po.pop("state", None)
                changed = True
            if changed:
                st, _ = self.call("POST", "/oneTimeProducts:batchUpdate",
                                  {"requests": [{
                                      "oneTimeProduct": x,
                                      "updateMask": "purchaseOptions",
                                      "regionsVersion": {"version": rv},
                                      "latencyTolerance":
                                      "PRODUCT_UPDATE_LATENCY_TOLERANCE_"
                                      "LATENCY_TOLERANT"}]})
                log("PLAY_PRICE_PATCH_OTP", self.pkg, suf, fmt(us), "->",
                    fmt(target), st)


# ---------------- Apple ----------------
ASC = "https://api.appstoreconnect.apple.com"


def asc_token():
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    now = int(time.time())
    header = b64url(json.dumps(
        {"alg": "ES256", "kid": ASC_KEY_ID, "typ": "JWT"}).encode())
    claim = b64url(json.dumps({
        "iss": ASC_ISSUER_ID, "iat": now, "exp": now + 900,
        "aud": "appstoreconnect-v1"}).encode())
    key = serialization.load_pem_private_key(
        os.environ["ASC_KEY_P8"].strip().encode(), password=None)
    der = key.sign(f"{header}.{claim}".encode(), ec.ECDSA(hashes.SHA256()))
    r, s = utils.decode_dss_signature(der)
    sig = r.to_bytes(32, "big") + s.to_bytes(32, "big")
    return f"{header}.{claim}.{b64url(sig)}"


class Asc:
    def __init__(self, token):
        self._t = token
        self._issued = time.time()

    @property
    def t(self):
        # ASC JWT max 20 min; refresh well before expiry (apply runs long)
        if time.time() - self._issued > 600:
            self._t = asc_token()
            self._issued = time.time()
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
            out += data.get("data", []) if isinstance(
                data.get("data"), list) else []
            url = (data.get("links") or {}).get("next")
        return out

    def sub_usa(self, sid):
        rows, points, url = [], {}, (
            f"{ASC}/v1/subscriptions/{sid}/prices"
            "?include=subscriptionPricePoint,territory&limit=200")
        while url:
            st, data = http("GET", url, self.t)
            if st >= 400:
                break
            rows += data.get("data", [])
            points.update({i["id"]: i for i in data.get("included", [])
                           if i["type"] == "subscriptionPricePoints"})
            url = (data.get("links") or {}).get("next")
        usa = None
        for pr in rows:
            rel = pr.get("relationships", {})
            terr = (rel.get("territory", {}).get("data") or {}).get("id")
            if terr == "USA" and not pr.get("attributes", {}).get("startDate"):
                pp = points.get((rel.get("subscriptionPricePoint", {})
                                 .get("data") or {}).get("id"), {})
                usa = (pp.get("attributes") or {}).get("customerPrice")
        return usa, len(rows)

    def iap_prices(self, iid):
        st, data = self.call(
            "GET", f"/v2/inAppPurchases/{iid}/iapPriceSchedule"
            "?include=manualPrices,baseTerritory", quiet=True)
        prices = []
        if data.get("data"):
            st, dp = self.call(
                "GET",
                f"/v1/inAppPurchasePriceSchedules/{data['data']['id']}"
                "/manualPrices?include=inAppPurchasePricePoint,territory"
                "&limit=50", quiet=True)
            points = {i["id"]: i["attributes"].get("customerPrice")
                      for i in dp.get("included", [])
                      if i.get("type") == "inAppPurchasePricePoints"}
            for row in dp.get("data", []):
                rel = row.get("relationships", {})
                terr = (rel.get("territory", {}).get("data") or {}).get("id")
                ppid = (rel.get("inAppPurchasePricePoint", {}).get("data")
                        or {}).get("id")
                prices.append((terr, points.get(ppid)))
        return prices

    def read_app(self, pkg):
        apps = self.all(f"/v1/apps?filter[bundleId]={pkg}&limit=10")
        exact = [a for a in apps
                 if (a.get("attributes") or {}).get("bundleId") == pkg]
        for a in apps:
            at = a.get("attributes") or {}
            log("ASC_APP_CANDIDATE", pkg, a["id"], at.get("name"),
                at.get("bundleId"), at.get("sku"))
        if len(exact) != 1:
            log("ASC_IDENTITY_FAIL", pkg, len(exact))
            return None
        app_id = exact[0]["id"]
        versions = []
        for v in self.all(f"/v1/apps/{app_id}/appStoreVersions?limit=10"):
            a = v["attributes"]
            versions.append(a)
            log("ASC_VERSION", pkg, v["id"], a.get("versionString"),
                a.get("appStoreState"), a.get("releaseType"))
        subs, groups = {}, []
        for g in self.all(f"/v1/apps/{app_id}/subscriptionGroups?limit=10"):
            groups.append(g)
            glocs = self.all(
                f"/v1/subscriptionGroups/{g['id']}"
                "/subscriptionGroupLocalizations?limit=50")
            log("ASC_GROUP", pkg, g["id"],
                g["attributes"].get("referenceName"),
                [(l["attributes"].get("locale"),
                  l["attributes"].get("name")) for l in glocs])
            for s in self.all(f"/v1/subscriptionGroups/{g['id']}"
                              "/subscriptions?limit=50"):
                a = s["attributes"]
                usa, rows = self.sub_usa(s["id"])
                locs = self.all(f"/v1/subscriptions/{s['id']}"
                                "/subscriptionLocalizations?limit=50")
                st, avail = http(
                    "GET", f"{ASC}/v1/subscriptions/{s['id']}"
                    "/subscriptionAvailability", self.t)
                st2, shot = http(
                    "GET", f"{ASC}/v1/subscriptions/{s['id']}"
                    "/appStoreReviewScreenshot", self.t)
                log("ASC_SUB", pkg, a.get("productId"), s["id"],
                    a.get("state"), a.get("subscriptionPeriod"),
                    "USA", usa, "price_rows", rows,
                    "locs", [(l["attributes"].get("locale"),
                              l["attributes"].get("name")) for l in locs],
                    "availability", bool(avail.get("data")),
                    "review_shot", bool(shot.get("data")),
                    "shot_state", ((shot.get("data") or {})
                                   .get("attributes") or {})
                    .get("assetDeliveryState"),
                    "reviewNote", bool(a.get("reviewNote")))
                subs[a.get("productId")] = {
                    "group": g["id"], "obj": s, "usa": usa, "rows": rows,
                    "locs": locs, "avail": bool(avail.get("data")),
                    "shot": shot.get("data")}
        iaps = {}
        for x in self.all(f"/v1/apps/{app_id}/inAppPurchasesV2?limit=50"):
            a = x["attributes"]
            locs = self.all(f"/v2/inAppPurchases/{x['id']}"
                            "/inAppPurchaseLocalizations?limit=50")
            st, avail = http(
                "GET", f"{ASC}/v2/inAppPurchases/{x['id']}"
                "/inAppPurchaseAvailability", self.t)
            st2, shot = http(
                "GET", f"{ASC}/v2/inAppPurchases/{x['id']}"
                "/appStoreReviewScreenshot", self.t)
            prices = self.iap_prices(x["id"])
            log("ASC_IAP", pkg, a.get("productId"), x["id"], a.get("state"),
                a.get("inAppPurchaseType"), "prices", prices,
                "locs", [(l["attributes"].get("locale"),
                          l["attributes"].get("name")) for l in locs],
                "availability", bool(avail.get("data")),
                "review_shot", bool(shot.get("data")),
                "shot_state", ((shot.get("data") or {}).get("attributes")
                               or {}).get("assetDeliveryState"),
                "reviewNote", bool(a.get("reviewNote")))
            iaps[a.get("productId")] = {
                "obj": x, "prices": prices, "locs": locs,
                "avail": bool(avail.get("data")), "shot": shot.get("data")}
        live = any(v.get("appStoreState") == "READY_FOR_SALE"
                   for v in versions)
        return {"id": app_id, "pkg": pkg, "versions": versions, "live": live,
                "groups": groups, "subs": subs, "iaps": iaps}

    # --- completion helpers ---
    def shot_raw(self, info):
        # reuse a COMPLETE review screenshot from this same app
        candidates = []
        for pid, e in info["subs"].items():
            if e.get("shot"):
                candidates.append(("sub", e["obj"]["id"], e["shot"]))
        for pid, e in info["iaps"].items():
            if e.get("shot"):
                candidates.append(("iap", e["obj"]["id"], e["shot"]))
        for kind, oid, shot in candidates:
            attrs = shot.get("attributes") or {}
            state = (attrs.get("assetDeliveryState") or {}).get("state")
            ia = attrs.get("imageAsset") or {}
            tpl = ia.get("templateUrl")
            if state == "COMPLETE" and tpl:
                url = (tpl.replace("{w}", str(ia.get("width") or 1179))
                       .replace("{h}", str(ia.get("height") or 2556))
                       .replace("{f}", "png"))
                try:
                    with urllib.request.urlopen(url, timeout=180) as resp:
                        raw = resp.read()
                    log("ASC_SHOT_SOURCE", kind, oid, len(raw))
                    return raw
                except Exception as exc:
                    log("ASC_SHOT_DOWNLOAD_FAIL", oid, type(exc).__name__)
        # fallback: the app's own store screenshot from its public repo
        fallbacks = {
            "com.roidnet.nclexrn":
                "store/art/current/phone/en/01_rounds.png",
            "com.roidnet.realestateprep":
                "test/screenshots/en/01_home.png",
            "com.roidnet.satprep":
                "store/art/current/phone/en/01_map.png",
        }
        # pkg known from candidates context via info
        pkg = info.get("pkg")
        path = fallbacks.get(pkg)
        if path:
            url = (f"https://raw.githubusercontent.com/RoidNet-Ai/"
                   f"{pkg.split('.')[-1]}/main/{path}")
            try:
                with urllib.request.urlopen(url, timeout=180) as resp:
                    raw = resp.read()
                if raw[:8] == b"\x89PNG\r\n\x1a\n" and len(raw) > 24:
                    w = int.from_bytes(raw[16:20], "big")
                    h = int.from_bytes(raw[20:24], "big")
                    log("ASC_SHOT_REPO", pkg, path, w, h, len(raw))
                    accepted = {(1179, 2556), (1290, 2796), (1242, 2688),
                                (1284, 2778), (750, 1334), (1242, 2208),
                                (1125, 2436), (828, 1792), (1170, 2532),
                                (1080, 2340), (1440, 3120), (1320, 2868)}
                    if (w, h) in accepted:
                        return raw
                    log("ASC_SHOT_REPO_DIMS_NOT_ACCEPTED", w, h)
            except Exception as exc:
                log("ASC_SHOT_REPO_FAIL", pkg, type(exc).__name__)
        log("ASC_SHOT_SOURCE NONE")
        return None

    def upload_shot(self, kind, oid, raw):
        if kind == "sub":
            path = "/v1/subscriptionAppStoreReviewScreenshots"
            typ = "subscriptionAppStoreReviewScreenshots"
            rel = {"subscription": {"data": {"type": "subscriptions",
                                             "id": oid}}}
        else:
            path = "/v1/inAppPurchaseAppStoreReviewScreenshots"
            typ = "inAppPurchaseAppStoreReviewScreenshots"
            rel = {"inAppPurchaseV2": {"data": {"type": "inAppPurchases",
                                                "id": oid}}}
        st, data = self.call("POST", path, {"data": {
            "type": typ,
            "attributes": {"fileName": "01.png", "fileSize": len(raw)},
            "relationships": rel}})
        if st >= 400:
            return st
        shot_id = data["data"]["id"]
        for op in data["data"]["attributes"].get("uploadOperations") or []:
            headers = {h["name"]: h["value"]
                       for h in op.get("requestHeaders", [])}
            chunk = raw[op["offset"]:op["offset"] + op["length"]]
            req = urllib.request.Request(op["url"], data=chunk,
                                         method=op["method"],
                                         headers=headers)
            with urllib.request.urlopen(req, timeout=300) as resp:
                log("ASC_SHOT_UPLOAD_PART", resp.status, len(chunk))
        st, _ = self.call("PATCH", f"{path}/{shot_id}", {"data": {
            "type": typ, "id": shot_id,
            "attributes": {"uploaded": True,
                           "sourceFileChecksum":
                           hashlib.md5(raw).hexdigest()}}})
        return st

    def complete_sub(self, app, suf, entry, target, territories, raw, live):
        pkg = f"com.roidnet.{app}"
        sid = entry["obj"]["id"]
        cfg = APPS[app]
        note = review_note(app)
        if not entry["obj"]["attributes"].get("reviewNote"):
            st, _ = self.call("PATCH", f"/v1/subscriptions/{sid}",
                              {"data": {"type": "subscriptions", "id": sid,
                                        "attributes": {"reviewNote": note}}})
            log("ASC_SUB_REVIEWNOTE", pkg, suf, st)
        have = {l["attributes"].get("locale") for l in entry["locs"]}
        for locale, (name, desc) in NAMES[suf].items():
            if locale == "ar-SA" and not cfg["ar"]:
                continue
            if locale == "es-ES" and not cfg["es"]:
                continue
            if locale not in have:
                st, _ = self.call("POST", "/v1/subscriptionLocalizations",
                                  {"data": {
                                      "type": "subscriptionLocalizations",
                                      "attributes": {"locale": locale,
                                                     "name": name,
                                                     "description": desc},
                                      "relationships": {"subscription": {
                                          "data": {"type": "subscriptions",
                                                   "id": sid}}}}})
                log("ASC_SUB_LOC", pkg, suf, locale, st)
        if not entry["avail"]:
            st, _ = self.call("POST", "/v1/subscriptionAvailabilities",
                              {"data": {
                                  "type": "subscriptionAvailabilities",
                                  "attributes": {
                                      "availableInNewTerritories": True},
                                  "relationships": {
                                      "subscription": {"data": {
                                          "type": "subscriptions",
                                          "id": sid}},
                                      "availableTerritories": {"data": [
                                          {"type": "territories", "id": t}
                                          for t in territories]}}}})
            log("ASC_SUB_AVAIL", pkg, suf, st)
        usa, rows = entry["usa"], entry["rows"]
        if target and (usa is None or abs(float(usa) - target) >= 0.005
                       or rows < 175):
            if live and usa is not None and abs(float(usa) - target) >= 0.005:
                log("ASC_SUB_PRICE_MISMATCH_LIVE_NOT_TOUCHED", pkg, suf,
                    usa, "target", fmt(target))
            else:
                self.set_sub_price(pkg, suf, sid, fmt(target))
        shot = entry.get("shot")
        shot_state = ((shot or {}).get("attributes") or {}) \
            .get("assetDeliveryState", {}).get("state") if shot else None
        if shot and shot_state == "FAILED":
            self.call("DELETE",
                      f"/v1/subscriptionAppStoreReviewScreenshots/{shot['id']}")
            shot = None
        if not shot and raw:
            st = self.upload_shot("sub", sid, raw)
            log("ASC_SUB_SHOT", pkg, suf, st)
        elif not shot:
            log("ASC_SUB_SHOT_MISSING_NO_SOURCE", pkg, suf)

    def set_sub_price(self, pkg, suf, sid, target_str):
        pp = None
        url = (f"/v1/subscriptions/{sid}/pricePoints"
               "?filter[territory]=USA&include=territory&limit=200")
        while url and not pp:
            st, data = self.call("GET", url, quiet=True)
            for p in data.get("data", []):
                terr = ((p.get("relationships", {}).get("territory", {})
                         .get("data") or {}).get("id"))
                if p["attributes"].get("customerPrice") == target_str \
                        and terr == "USA":
                    pp = p["id"]
                    break
            nxt = (data.get("links") or {}).get("next")
            url = nxt.replace(ASC, "") if nxt else None
        log("ASC_SUB_PRICE_POINT", pkg, suf, target_str, pp)
        if not pp:
            return
        attrs = {"startDate": None, "preserveCurrentPrice": False}
        st, _ = self.call("POST", "/v1/subscriptionPrices", {"data": {
            "type": "subscriptionPrices", "attributes": attrs,
            "relationships": {
                "subscription": {"data": {"type": "subscriptions",
                                          "id": sid}},
                "subscriptionPricePoint": {"data": {
                    "type": "subscriptionPricePoints", "id": pp}},
                "territory": {"data": {"type": "territories",
                                       "id": "USA"}}}}})
        log("ASC_SUB_PRICE_USA", pkg, suf, target_str, st)
        st, data = self.call(
            "GET", f"/v1/subscriptionPricePoints/{pp}/equalizations"
            "?include=territory&limit=200", quiet=True)
        from concurrent.futures import ThreadPoolExecutor

        def post_eq(e):
            terr = ((e.get("relationships", {}).get("territory", {})
                     .get("data") or {}).get("id"))
            if not terr:
                return 1
            time.sleep(0.35)
            st2, _ = http("POST", f"{ASC}/v1/subscriptionPrices", self.t,
                          {"data": {"type": "subscriptionPrices",
                                    "attributes": attrs,
                                    "relationships": {
                                        "subscription": {"data": {
                                            "type": "subscriptions",
                                            "id": sid}},
                                        "subscriptionPricePoint": {"data": {
                                            "type": "subscriptionPricePoints",
                                            "id": e["id"]}},
                                        "territory": {"data": {
                                            "type": "territories",
                                            "id": terr}}}}})
            return 1 if (st2 >= 400 and st2 != 409) else 0
        with ThreadPoolExecutor(max_workers=2) as ex:
            failed = sum(ex.map(post_eq, data.get("data", [])))
        log("ASC_SUB_PRICES_ALL", pkg, suf, "equalizations",
            len(data.get("data", [])), "failed", failed)

    def complete_iap(self, app, suf, entry, target, territories, raw, live):
        pkg = f"com.roidnet.{app}"
        iid = entry["obj"]["id"]
        cfg = APPS[app]
        note = review_note(app)
        attrs = entry["obj"]["attributes"]
        if not attrs.get("reviewNote"):
            st, _ = self.call("PATCH", f"/v2/inAppPurchases/{iid}",
                              {"data": {"type": "inAppPurchases", "id": iid,
                                        "attributes": {
                                            "reviewNote": note}}})
            log("ASC_IAP_REVIEWNOTE", pkg, suf, st)
        have = {l["attributes"].get("locale") for l in entry["locs"]}
        want = [loc for loc in NAMES[suf]
                if not (loc == "ar-SA" and not cfg["ar"])
                and not (loc == "es-ES" and not cfg["es"])]
        if any(loc not in have for loc in want):
            vers = []
            for _ in range(6):
                vers = self.all(f"/v2/inAppPurchases/{iid}/versions?limit=10")
                if vers:
                    break
                time.sleep(10)
            log("ASC_IAP_VERSIONS", pkg, suf,
                [(v["id"], v["attributes"].get("state")) for v in vers])
            for locale in want:
                if locale in have or not vers:
                    continue
                name, desc = NAMES[suf][locale]
                st, _ = self.call("POST", "/v2/inAppPurchaseLocalizations",
                                  {"data": {
                                      "type": "inAppPurchaseLocalizations",
                                      "attributes": {"locale": locale,
                                                     "name": name,
                                                     "description": desc},
                                      "relationships": {"version": {"data": {
                                          "type": "inAppPurchaseVersions",
                                          "id": vers[0]["id"]}}}}})
                log("ASC_IAP_LOC", pkg, suf, locale, st)
        if not entry["avail"]:
            st, _ = self.call("POST", "/v1/inAppPurchaseAvailabilities",
                              {"data": {
                                  "type": "inAppPurchaseAvailabilities",
                                  "attributes": {
                                      "availableInNewTerritories": True},
                                  "relationships": {
                                      "inAppPurchase": {"data": {
                                          "type": "inAppPurchases",
                                          "id": iid}},
                                      "availableTerritories": {"data": [
                                          {"type": "territories", "id": t}
                                          for t in territories]}}}})
            log("ASC_IAP_AVAIL", pkg, suf, st)
        prices = entry["prices"]
        usa = next((p for t, p in prices if t == "USA"), None)
        if target and (usa is None or abs(float(usa) - target) >= 0.005):
            if live and usa is not None:
                log("ASC_IAP_PRICE_MISMATCH_LIVE_NOT_TOUCHED", pkg, suf,
                    usa, "target", fmt(target))
            else:
                pp = None
                for p in self.all(f"/v2/inAppPurchases/{iid}/pricePoints"
                                  "?filter[territory]=USA&limit=200"):
                    if p["attributes"].get("customerPrice") == fmt(target):
                        pp = p["id"]
                        break
                log("ASC_IAP_PRICE_POINT", pkg, suf, fmt(target), pp)
                if pp:
                    st, _ = self.call(
                        "POST", "/v1/inAppPurchasePriceSchedules",
                        {"data": {"type": "inAppPurchasePriceSchedules",
                                  "relationships": {
                                      "inAppPurchase": {"data": {
                                          "type": "inAppPurchases",
                                          "id": iid}},
                                      "baseTerritory": {"data": {
                                          "type": "territories",
                                          "id": "USA"}},
                                      "manualPrices": {"data": [{
                                          "type": "inAppPurchasePrices",
                                          "id": "${price1}"}]}}},
                         "included": [{"type": "inAppPurchasePrices",
                                       "id": "${price1}",
                                       "attributes": {"startDate": None},
                                       "relationships": {
                                           "inAppPurchasePricePoint": {
                                               "data": {
                                                   "type":
                                                   "inAppPurchasePricePoints",
                                                   "id": pp}},
                                           "territory": {"data": {
                                               "type": "territories",
                                               "id": "USA"}}}}]})
                    log("ASC_IAP_PRICE_SCHEDULE", pkg, suf, fmt(target), st)
        shot = entry.get("shot")
        shot_state = ((shot or {}).get("attributes") or {}) \
            .get("assetDeliveryState", {}).get("state") if shot else None
        if shot and shot_state == "FAILED":
            self.call(
                "DELETE",
                f"/v1/inAppPurchaseAppStoreReviewScreenshots/{shot['id']}")
            shot = None
        if not shot and raw:
            st = self.upload_shot("iap", iid, raw)
            log("ASC_IAP_SHOT", pkg, suf, st)
        elif not shot:
            log("ASC_IAP_SHOT_MISSING_NO_SOURCE", pkg, suf)


def review_note(app):
    exam = APPS[app]["exam"]
    return (f"Pro products unlock the full {exam} question bank (the first "
            "35% of every section, capped at 100 questions, is free) and "
            "remove all ads. No account is needed. RevenueCat validates "
            "purchases and restore. The discount products "
            "(pro_yearly_discount, pro_lifetime_discount) are the same Pro "
            "entitlement at a lower price, shown once when the first "
            "paywall is closed.")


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
            log("RC_GET_FAIL", url, st, json.dumps(data)[:400])
            break
        out += data.get("items", [])
        nxt = data.get("next_page")
        url = nxt.replace(RC, "") if nxt else None
    return out


def rc_discover(pkgs):
    """Map pkg -> (project, apps) by bundle/package identity."""
    projects = rc_items("/projects?limit=100")
    log("RC_PROJECTS_TOTAL", len(projects))
    found = {p: [] for p in pkgs}
    for proj in projects:
        apps = rc_items(f"/projects/{proj['id']}/apps?limit=100")
        for a in apps:
            det = a.get("app_store") or a.get("play_store") or {}
            ident = det.get("bundle_id") or det.get("package_name")
            if ident in found:
                found[ident].append((proj, a))
    result = {}
    for pkg, hits in found.items():
        by_proj = {}
        for proj, a in hits:
            by_proj.setdefault(proj["id"], (proj, []))[1].append(a)
        for pid, (proj, apps) in by_proj.items():
            log("RC_CANDIDATE", pkg, pid, proj.get("name"),
                [(a["id"], a.get("type")) for a in apps])
        if not by_proj:
            log("RC_NOT_FOUND", pkg)
            continue
        # prefer project holding both platforms; if tie, most apps
        ranked = sorted(by_proj.values(),
                        key=lambda pa: len({a.get("type") for a in pa[1]}),
                        reverse=True)
        best_types = len({a.get("type") for a in ranked[0][1]})
        tied = [pa for pa in ranked
                if len({a.get("type") for a in pa[1]}) == best_types]
        if len(tied) > 1:
            # disambiguate by product count
            counts = []
            for proj, apps in tied:
                prods = rc_items(f"/projects/{proj['id']}/products?limit=100")
                counts.append((len(prods), proj, apps))
                log("RC_TIE_PRODUCTS", pkg, proj["id"], len(prods))
            counts.sort(key=lambda x: x[0], reverse=True)
            if len(counts) > 1 and counts[0][0] == counts[1][0]:
                log("RC_AMBIGUOUS", pkg)
                continue
            result[pkg] = (counts[0][1], counts[0][2])
        else:
            result[pkg] = ranked[0]
        log("RC_CHOSEN", pkg, result[pkg][0]["id"],
            result[pkg][0].get("name"))
    return result


def rc_read(pkg, proj, apps):
    pid = proj["id"]
    store_ids = {a["id"]: a.get("type") for a in apps}
    for a in apps:
        det = a.get("app_store") or a.get("play_store") or {}
        flags = {k: v for k, v in det.items() if isinstance(v, bool)}
        log("RC_APP", pkg, pid, a["id"], a.get("type"), a.get("name"),
            det.get("bundle_id") or det.get("package_name"), flags,
            "vendor_set", bool(det.get("app_store_connect_vendor_number")))
    products = rc_items(f"/projects/{pid}/products?limit=100")
    for p in sorted(products, key=lambda x: (str(x.get("app_id")),
                                             str(x.get("store_identifier")))):
        log("RC_PRODUCT", pkg, store_ids.get(p.get("app_id")),
            p.get("store_identifier"), p.get("type"), p["id"],
            p.get("state"))
    ents = rc_items(f"/projects/{pid}/entitlements?limit=100")
    ent_map = {}
    for e in ents:
        attached = rc_items(
            f"/projects/{pid}/entitlements/{e['id']}/products?limit=100")
        ent_map[e.get("lookup_key")] = (e, attached)
        log("RC_ENTITLEMENT", pkg, e.get("lookup_key"), e["id"], "count",
            len(attached),
            sorted((store_ids.get(p.get("app_id")),
                    p.get("store_identifier")) for p in attached))
    offerings = rc_items(f"/projects/{pid}/offerings?limit=100")
    off_map = {}
    for o in offerings:
        pkgs = rc_items(f"/projects/{pid}/offerings/{o['id']}/packages"
                        "?limit=100")
        off_map[o.get("lookup_key")] = (o, pkgs)
        for pk in pkgs:
            attached = rc_items(
                f"/projects/{pid}/packages/{pk['id']}/products?limit=100")

            def ref(p):
                inner = p.get("product") or p
                return (store_ids.get(inner.get("app_id")),
                        inner.get("store_identifier"))
            pk["_refs"] = sorted(ref(p) for p in attached)
            log("RC_PACKAGE", pkg, o.get("lookup_key"),
                "current" if o.get("is_current") else "",
                pk.get("lookup_key"), pk["id"],
                pk["_refs"])
    return {"products": products, "entitlements": ent_map,
            "offerings": off_map, "store_ids": store_ids}


def rc_apply(pkg, proj, apps, state, wanted):
    """wanted: list of (suf, store_type, store_identifier, rc_type)."""
    pid = proj["id"]
    by_type = {a["type"]: a for a in apps
               if a.get("type") in ("play_store", "app_store")}
    have = {(p.get("app_id"), p.get("store_identifier")): p
            for p in state["products"]}
    prod_ids = {}  # (suf, store_type) -> rc product id
    for suf, store_type, sid, rc_type in wanted:
        app = by_type.get(store_type)
        if not app:
            log("RC_NO_APP", pkg, store_type, suf)
            continue
        prod = have.get((app["id"], sid))
        if prod is None:
            st, data = rc_call("POST", f"/projects/{pid}/products",
                               {"store_identifier": sid,
                                "app_id": app["id"], "type": rc_type,
                                "display_name":
                                NAMES[suf]["en-US"][0]})
            log("RC_PRODUCT_CREATE", pkg, store_type, sid, st)
            if st >= 400:
                continue
            prod = data
            have[(app["id"], sid)] = prod
        prod_ids[(suf, store_type)] = prod["id"]
    # entitlement pro
    ents = state["entitlements"]
    if "pro" not in ents:
        st, data = rc_call("POST", f"/projects/{pid}/entitlements",
                           {"lookup_key": "pro", "display_name": "Pro"})
        log("RC_ENTITLEMENT_CREATE", pkg, st)
        if st < 400:
            ents["pro"] = (data, [])
    if "pro" in ents:
        ids = sorted(set(prod_ids.values()))
        if ids:
            st, _ = rc_call(
                "POST",
                f"/projects/{pid}/entitlements/{ents['pro'][0]['id']}"
                "/actions/attach_products", {"product_ids": ids})
            log("RC_ENTITLEMENT_ATTACH", pkg, st, len(ids))
    # offerings
    offerings = state["offerings"]
    # yearly package key: keep existing convention if present
    yearly_key = "$rc_annual"
    for lookup, (off, pkgs) in offerings.items():
        for pk in pkgs:
            if pk.get("lookup_key") in ("$rc_yearly", "$rc_annual"):
                yearly_key = pk["lookup_key"]
    pkg_keys = dict(PKG_KEYS)
    pkg_keys["pro_yearly"] = yearly_key
    pkg_keys["pro_yearly_discount"] = yearly_key
    plan = [("default", MAIN, True),
            (None, DISCOUNT, False)]  # discount lookup resolved below
    discount_lookup = next(
        (k for k in ("welcome", "discount") if k in offerings), "welcome")
    plan[1] = (discount_lookup, DISCOUNT, False)
    for lookup, sufs, make_current in plan:
        ids_by_key = {}
        # reuse an existing package key when it already holds this product
        existing_key = {}
        if lookup in offerings:
            for pk in offerings[lookup][1]:
                for store_type, sid in pk.get("_refs", []):
                    existing_key[(store_type, sid)] = pk.get("lookup_key")
        wanted_map = {(s, t): sid for (s, t, sid, _rt) in wanted}
        for suf in sufs:
            ids = [prod_ids[(suf, t)] for t in ("play_store", "app_store")
                   if (suf, t) in prod_ids]
            if ids:
                key = pkg_keys[suf]
                for t in ("play_store", "app_store"):
                    sid = wanted_map.get((suf, t))
                    if sid and (t, sid) in existing_key:
                        key = existing_key[(t, sid)]
                        break
                ids_by_key.setdefault(key, []).extend(ids)
        if not ids_by_key:
            continue
        if lookup not in offerings:
            st, data = rc_call("POST", f"/projects/{pid}/offerings",
                               {"lookup_key": lookup,
                                "display_name": lookup.title()})
            log("RC_OFFERING_CREATE", pkg, lookup, st)
            if st >= 400:
                continue
            offerings[lookup] = (data, [])
        off, pkgs = offerings[lookup]
        if make_current and not off.get("is_current"):
            st, _ = rc_call("POST", f"/projects/{pid}/offerings/{off['id']}",
                            {"is_current": True})
            log("RC_OFFERING_CURRENT", pkg, lookup, st)
        pkg_map = {pk.get("lookup_key"): pk for pk in pkgs}
        for pos, (key, ids) in enumerate(sorted(ids_by_key.items())):
            pk = pkg_map.get(key)
            if pk is None:
                st, data = rc_call(
                    "POST", f"/projects/{pid}/offerings/{off['id']}/packages",
                    {"lookup_key": key,
                     "display_name": key.replace("$rc_", "").title(),
                     "position": pos + 1})
                log("RC_PACKAGE_CREATE", pkg, lookup, key, st)
                if st >= 400:
                    continue
                pk = data
            st, _ = rc_call(
                "POST", f"/projects/{pid}/packages/{pk['id']}"
                "/actions/attach_products",
                {"products": [{"product_id": i,
                               "eligibility_criteria": "all"}
                              for i in ids]})
            log("RC_PACKAGE_ATTACH", pkg, lookup, key, st, len(ids))
    # credentials: push only missing
    for app in by_type.values():
        det = app.get("app_store") or app.get("play_store") or {}
        if app["type"] == "app_store":
            missing = not all(det.get(k) for k in (
                "app_store_connect_api_key_configured",
                "subscription_key_configured"))
            log("RC_IOS_CREDENTIALS", pkg, "missing", missing)
            if missing:
                body = {"app_store": {
                    "bundle_id": pkg,
                    "app_store_connect_api_key":
                        os.environ.get("ASC_KEY_P8", "").strip(),
                    "app_store_connect_api_key_id": ASC_KEY_ID,
                    "app_store_connect_api_key_issuer": ASC_ISSUER_ID,
                    "subscription_private_key":
                        os.environ.get("ASC_SUBSCRIPTION_KEY_P8", "").strip(),
                    "subscription_key_id":
                        os.environ.get("ASC_SUBSCRIPTION_KEY_ID", "").strip(),
                    "subscription_key_issuer":
                        os.environ.get("ASC_SUBSCRIPTION_ISSUER_ID",
                                       "").strip(),
                    "app_store_connect_vendor_number": "91129713"}}
                body["app_store"] = {k: v for k, v in body["app_store"].items()
                                     if v}
                st, _ = rc_call("POST",
                                f"/projects/{pid}/apps/{app['id']}", body)
                log("RC_CREDENTIALS_IOS_PUSH", pkg, st)
        if app["type"] == "play_store":
            configured = det.get("play_service_account_credentials_configured")
            log("RC_PLAY_CREDENTIALS", pkg, "configured", configured)
            if not configured:
                sa = ""
                for name in ("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON",
                             "FIREBASE_SA_JSON", "PLAY_SA_JSON"):
                    if os.environ.get(name, "").strip():
                        sa = os.environ[name].strip()
                        break
                if sa:
                    st, _ = rc_call(
                        "POST", f"/projects/{pid}/apps/{app['id']}",
                        {"play_store": {
                            "package_name": pkg,
                            "play_service_account_credentials_json": sa}})
                    log("RC_CREDENTIALS_PLAY_PUSH", pkg, st)


def main():
    apps = [a for a in APPS if not ONLY or a == ONLY]
    log("MODE", MODE, "apps", apps)
    log("SECRETS_PRESENT", {n: bool(os.environ.get(n, "").strip()) for n in (
        "ASC_KEY_P8", "REVENUECAT_DEV_KEY", "ASC_SUBSCRIPTION_KEY_P8",
        "ASC_SUBSCRIPTION_KEY_ID", "ASC_SUBSCRIPTION_ISSUER_ID",
        "FIREBASE_SA_JSON", "GOOGLE_PLAY_SERVICE_ACCOUNT_JSON")})
    ptoken = play_token()
    asc = Asc(asc_token())
    territories = [t["id"] for t in asc.all("/v1/territories?limit=200")]
    log("ASC_TERRITORIES", len(territories))
    rc_map = rc_discover([f"com.roidnet.{a}" for a in apps]) if RC_KEY else {}
    for app in apps:
        pkg = f"com.roidnet.{app}"
        cfg = APPS[app]
        log("=== APP", app, pkg, "targets", cfg["targets"])
        play = Play(ptoken, pkg) if ptoken else None
        subs, otps, play_live = {}, {}, None
        if play:
            subs, otps = play.read()
            play_live = play.production_live()
            log("PLAY_LIVE", pkg, play_live)
        info = asc.read_app(pkg)
        apple_live = bool(info and info["live"])
        live = bool(play_live) or apple_live
        log("LIVE", pkg, "play", play_live, "apple", apple_live)
        # parity snapshot
        for suf in SUFFIXES:
            play_us, bp = play.us_price(subs, otps, suf) if play else (None, None)
            apple_us = None
            if info:
                e = info["subs"].get(f"{pkg}.{suf}")
                if e:
                    apple_us = e["usa"]
                else:
                    e2 = info["iaps"].get(f"{pkg}.{suf}")
                    if e2:
                        apple_us = next((p for t, p in e2["prices"]
                                         if t == "USA"), None)
            log("PARITY", pkg, suf, "target", fmt(cfg["targets"][suf]),
                "play_us", fmt(play_us), "apple_us", apple_us)
        rc_state = None
        if pkg in rc_map:
            proj, rc_apps = rc_map[pkg]
            rc_state = rc_read(pkg, proj, rc_apps)
        if not APPLY:
            continue
        if info is None:
            log("SKIP_APPLY_NO_APPLE_IDENTITY", pkg)
            continue
        # ---- Play writes ----
        if play:
            if app == "pmpprep":
                # lifetime only, at live Apple US price
                for suf in ("pro_lifetime", "pro_lifetime_discount"):
                    e2 = info["iaps"].get(f"{pkg}.{suf}")
                    apple_us = next((p for t, p in (e2 or {}).get(
                        "prices", []) if t == "USA"), None)
                    target = float(apple_us) if apple_us else \
                        cfg["targets"][suf]
                    log("PMPPREP_LIFETIME_TARGET", suf, "apple_us", apple_us,
                        "using", fmt(target))
                    play.ensure_otp(app, suf, target, otps, live)
            else:
                for suf in SUFFIXES:
                    target = cfg["targets"][suf]
                    if suf in PERIODS:
                        play.ensure_sub(app, suf, target, subs, live)
                    else:
                        play.ensure_otp(app, suf, target, otps, live)
            subs, otps = play.read()
        # ---- Apple writes (existing products only; no discount creation
        # for the 5 exam apps, no deletions) ----
        raw = asc.shot_raw(info)
        apple_sufs = SUFFIXES if app == "pmpprep" else MAIN
        for suf in apple_sufs:
            target = cfg["targets"][suf]
            apple_suf = suf + "_offer" if (app == "pmpprep"
                                           and suf in DISCOUNT) else suf
            if suf in PERIODS:
                e = info["subs"].get(f"{pkg}.{apple_suf}")
                if e:
                    asc.complete_sub(app, suf, e, target, territories,
                                     raw, live)
                else:
                    log("ASC_SUB_MISSING_NOT_CREATED", pkg, suf)
            else:
                e = info["iaps"].get(f"{pkg}.{apple_suf}")
                if e:
                    # pmpprep: do not reprice Apple; target = its own price
                    t = target
                    if app == "pmpprep":
                        usa = next((p for tt, p in e["prices"]
                                    if tt == "USA"), None)
                        t = float(usa) if usa else target
                    asc.complete_iap(app, suf, e, t, territories, raw, live)
                else:
                    log("ASC_IAP_MISSING_NOT_CREATED", pkg, suf)
        if app != "pmpprep":
            for suf in DISCOUNT:
                e = info["subs"].get(f"{pkg}.{suf}") or \
                    info["iaps"].get(f"{pkg}.{suf}")
                log("ASC_DISCOUNT_BLOCKED_DECISION_PENDING", pkg, suf,
                    "record", bool(e),
                    "state", (e["obj"]["attributes"].get("state")
                              if e else None))
        # group localizations
        for g in info["groups"]:
            glocs = asc.all(f"/v1/subscriptionGroups/{g['id']}"
                            "/subscriptionGroupLocalizations?limit=50")
            have = {l["attributes"].get("locale") for l in glocs}
            want = [("en-US", "Pro")]
            if cfg["ar"]:
                want.append(("ar-SA", "Pro"))
            if cfg["es"]:
                want.append(("es-ES", "Pro"))
            for locale, name in want:
                if locale not in have:
                    st, _ = asc.call(
                        "POST", "/v1/subscriptionGroupLocalizations",
                        {"data": {"type": "subscriptionGroupLocalizations",
                                  "attributes": {"locale": locale,
                                                 "name": name},
                                  "relationships": {"subscriptionGroup": {
                                      "data": {"type": "subscriptionGroups",
                                               "id": g["id"]}}}}})
                    log("ASC_GROUP_LOC", pkg, locale, st)
        # ---- RevenueCat writes: only products that exist in stores ----
        if pkg in rc_map and rc_state is not None:
            proj, rc_apps = rc_map[pkg]
            wanted = []
            for suf in SUFFIXES:
                pid_play = play_pid(pkg, suf)
                if suf in PERIODS:
                    s = subs.get(pid_play)
                    if s:
                        bp = next((b["basePlanId"] for b in
                                   s.get("basePlans", [])
                                   if b.get("state") == "ACTIVE"), None) or \
                            (s.get("basePlans") or [{}])[0].get("basePlanId")
                        if bp:
                            wanted.append((suf, "play_store",
                                           f"{pid_play}:{bp}",
                                           "subscription"))
                    if f"{pkg}.{suf}" in info["subs"]:
                        wanted.append((suf, "app_store", f"{pkg}.{suf}",
                                       "subscription"))
                else:
                    if pid_play in otps:
                        wanted.append((suf, "play_store", pid_play,
                                       "non_consumable"))
                    if f"{pkg}.{suf}" in info["iaps"]:
                        wanted.append((suf, "app_store", f"{pkg}.{suf}",
                                       "non_consumable"))
            log("RC_WANTED", pkg, wanted)
            rc_apply(pkg, proj, rc_apps, rc_state, wanted)
    log("RESULT done mode", MODE)


if __name__ == "__main__":
    main()
