#!/usr/bin/env python3
"""phonewallpaper monetization align: Google Play + App Store + RevenueCat.

Modes: state | apply
Products only (plus RevenueCat project config). Store listing name/description,
screenshots and release submission belong to a separate lane and are never
touched here. Nothing is sent for review.

Unified products (same ids on Play, Apple, RevenueCat; entitlement `pro`):
  phonewallpaper.mo           monthly  $1.99
  phonewallpaper.yr           yearly   $14.99
  phonewallpaper.mo.discount  monthly  $0.99  (real discount offering)
  phonewallpaper.yr.discount  yearly   $9.99  (real discount offering)

Competitor basis (Dec 2026): Zedge+ $4.99/mo or $19.99/yr, Walli PRO
$2.99-$7.99, Backdrops Pro $4.99, Vellum $2.99 once, Everpix from $7.99/mo.
phonewallpaper (2878 wallpapers, 721 Premium) stays best value at
$1.99/$14.99; Apple yearly is lowered from $19.99 to match Play $14.99.

Secrets come from CI env only and are never printed. RevenueCat public SDK
keys (goog_/appl_, made to ship in the app) are printed so they can be put
in IAPConfig, exactly like the other RoidNet apps.
"""
import base64
import datetime
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

PKG = "com.roidnet.phonewallpaper"
PRODUCTS = {
    # pid: (play period, apple period, USD, EN name, AR name, offering, pkg key)
    "phonewallpaper.mo": ("P1M", "ONE_MONTH", "1.99", "Premium Monthly",
                          "بريميوم شهري", "default", "$rc_monthly"),
    "phonewallpaper.yr": ("P1Y", "ONE_YEAR", "14.99", "Premium Yearly",
                          "بريميوم سنوي", "default", "$rc_annual"),
    "phonewallpaper.mo.discount": ("P1M", "ONE_MONTH", "0.99",
                                   "Premium Monthly Offer",
                                   "عرض بريميوم شهري", "discount",
                                   "$rc_monthly"),
    "phonewallpaper.yr.discount": ("P1Y", "ONE_YEAR", "9.99",
                                   "Premium Yearly Offer",
                                   "عرض بريميوم سنوي", "discount",
                                   "$rc_annual"),
}
BENEFIT_PLAY = {
    "en-US": "All Premium open, ads removed.",
    "ar": "كل بريميوم مفتوح، بلا إعلانات.",
}
BENEFIT_APPLE = {
    "en-US": "All Premium wallpapers open, every ad removed.",
    "ar-SA": "كل خلفيات بريميوم مفتوحة مع إزالة كل الإعلانات.",
}
REVIEW_NOTE = (
    "Unlocks the single Pro entitlement shared by all phonewallpaper "
    "products: every Premium wallpaper (721 of 2878) can be downloaded, "
    "set and shared, and all ads (banner, native, interstitial, app-open, "
    "house) are removed. Free wallpapers stay open without purchase; a "
    "rewarded ad opens one Premium wallpaper for 24 hours. No account is "
    "needed. RevenueCat validates purchases and restore."
)
ASC_KEY_ID = os.environ.get("ASC_KEY_ID", "XNCL6YSP92")
ASC_ISSUER_ID = os.environ.get(
    "ASC_ISSUER_ID", "b2ce6a35-e81a-49bf-8d70-71266b8ae739")


def b64url(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def http(method, url, token, body=None, timeout=180):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = resp.read().decode()
            return resp.status, json.loads(payload or "{}")
    except urllib.error.HTTPError as e:
        payload = e.read().decode(errors="replace")
        try:
            return e.code, json.loads(payload or "{}")
        except json.JSONDecodeError:
            return e.code, {"raw": payload[:600]}


def secret_presence():
    names = ["REVENUECAT_DEV_KEY", "ASC_KEY_P8", "ASC_SUBSCRIPTION_KEY_P8",
             "ASC_SUBSCRIPTION_KEY_ID", "ASC_SUBSCRIPTION_ISSUER_ID",
             "FIREBASE_SA_JSON", "GOOGLE_PLAY_SERVICE_ACCOUNT_JSON"]
    print("SECRETS_PRESENT",
          {n: bool(os.environ.get(n, "").strip()) for n in names})


# ───────────────────────── Google Play ─────────────────────────

PLAY_BASE = "https://androidpublisher.googleapis.com/androidpublisher/v3"


def play_token():
    raw = ""
    for name in ("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON", "FIREBASE_SA_JSON",
                 "PLAY_SA_JSON", "PLAY_SERVICE_ACCOUNT_JSON"):
        if os.environ.get(name, "").strip():
            raw = os.environ[name].strip()
            print("PLAY_SA_FROM", name)
            break
    if not raw:
        print("PLAY missing service account secret")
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


def money(usd):
    units, _, frac = usd.partition(".")
    return {"currencyCode": "USD", "units": units,
            "nanos": int((frac + "000000000")[:9])}


def money_str(m):
    if not m:
        return "none"
    return (f"{m.get('currencyCode')} {m.get('units')}."
            f"{int(m.get('nanos', 0)) // 10000000:02d}")


def play_subs(token):
    st, data = http("GET", f"{PLAY_BASE}/applications/{PKG}/subscriptions",
                    token)
    print("PLAY_SUBS_LIST", st)
    return {s["productId"]: s for s in data.get("subscriptions", [])}


def play_describe(subs, label="PLAY"):
    base_plans = {}
    for pid, (period, _ap, usd, *_rest) in PRODUCTS.items():
        s = subs.get(pid)
        if not s:
            print(label, pid, "MISSING target", usd)
            continue
        for bp in s.get("basePlans", []):
            us = next((c for c in bp.get("regionalConfigs", [])
                       if c.get("regionCode") == "US"), {})
            print(label, pid, "basePlan", bp.get("basePlanId"),
                  "state", bp.get("state"),
                  "period", (bp.get("autoRenewingBasePlanType") or {})
                  .get("billingPeriodDuration"),
                  "US", money_str(us.get("price")), "target", usd,
                  "regions", len(bp.get("regionalConfigs", [])),
                  "listings", [l.get("languageCode")
                               for l in s.get("listings", [])])
            if bp.get("state") == "ACTIVE":
                base_plans[pid] = bp.get("basePlanId")
        # Offers on the base plans, if any (legacy discount mechanism).
        st, offers = http(
            "GET",
            f"{PLAY_BASE}/applications/{PKG}/subscriptions/{pid}"
            "/basePlans/-/offers", PLAY_TOKEN)
        if st < 400 and offers.get("subscriptionOffers"):
            print(label, pid, "offers",
                  [(o.get("basePlanId"), o.get("offerId"), o.get("state"))
                   for o in offers["subscriptionOffers"]])
    return base_plans


def play_convert(token, usd):
    st, data = http(
        "POST",
        f"{PLAY_BASE}/applications/{PKG}/pricing:convertRegionPrices",
        token, {"price": money(usd)})
    if st != 200:
        print("PLAY_CONVERT_FAILED", usd, st, json.dumps(data)[:300])
        return None
    return data


def play_apply(token):
    subs = play_subs(token)
    for pid, (period, _ap, usd, en, ar, _off, _pk) in PRODUCTS.items():
        conv = play_convert(token, usd)
        if not conv:
            continue
        regions_version = (conv.get("regionVersion") or {}).get("version")
        print("PLAY_REGIONS_VERSION", pid, regions_version)
        regional = conv.get("convertedRegionPrices", {})
        eur = (conv.get("convertedOtherRegionsPrice", {})
               .get("eurPrice", money(usd)))
        regional_configs = [
            {"regionCode": rc, "price": v["price"],
             "newSubscriberAvailability": True}
            for rc, v in regional.items()]
        other = {"usdPrice": money(usd), "eurPrice": eur,
                 "newSubscriberAvailability": True}
        existing = subs.get(pid)
        if existing:
            # Only fix the US price if it differs from the unified target;
            # preserve every other base-plan field as-is.
            bps = existing.get("basePlans", [])
            active = [bp for bp in bps if bp.get("state") == "ACTIVE"]
            us_price = None
            for bp in active:
                us = next((c for c in bp.get("regionalConfigs", [])
                           if c.get("regionCode") == "US"), {})
                us_price = money_str(us.get("price"))
            if us_price == f"USD {usd}":
                print("PLAY_PRICE_OK", pid, us_price)
                continue
            print("PLAY_PRICE_FIX", pid, "from", us_price, "to", usd)
            new_bps = []
            for bp in bps:
                bp = dict(bp)
                if bp.get("state") == "ACTIVE":
                    bp["regionalConfigs"] = regional_configs
                    bp["otherRegionsConfig"] = other
                new_bps.append(bp)
            body = {"packageName": PKG, "productId": pid,
                    "listings": existing.get("listings", []),
                    "basePlans": new_bps}
            st, data = http(
                "PATCH",
                f"{PLAY_BASE}/applications/{PKG}/subscriptions/{pid}"
                "?updateMask=listings,basePlans"
                f"&regionsVersion.version={regions_version}",
                token, body)
            print("PLAY_SUB_PATCH", pid, st,
                  json.dumps(data)[:400] if st >= 400 else "ok")
            continue
        base_plan_id = "monthly" if period == "P1M" else "yearly"
        body = {
            "packageName": PKG, "productId": pid,
            "listings": [
                {"languageCode": "en-US", "title": en,
                 "benefits": [BENEFIT_PLAY["en-US"]]},
                {"languageCode": "ar", "title": ar,
                 "benefits": [BENEFIT_PLAY["ar"]]}],
            "basePlans": [{
                "basePlanId": base_plan_id,
                "state": "ACTIVE",
                "autoRenewingBasePlanType": {
                    "billingPeriodDuration": period},
                "regionalConfigs": regional_configs,
                "otherRegionsConfig": other}],
        }
        st, data = http(
            "POST",
            f"{PLAY_BASE}/applications/{PKG}/subscriptions"
            f"?productId={pid}"
            f"&regionsVersion.version={regions_version}",
            token, body)
        print("PLAY_SUB_CREATE", pid, st,
              json.dumps(data)[:400] if st >= 400 else "ok")
        if st < 400:
            st2, data2 = http(
                "POST",
                f"{PLAY_BASE}/applications/{PKG}/subscriptions/{pid}"
                f"/basePlans/{base_plan_id}:activate", token, {})
            print("PLAY_SUB_ACTIVATE", pid, st2,
                  json.dumps(data2)[:300] if st2 >= 400 else "ok")
    subs = play_subs(token)
    return play_describe(subs, "PLAY_READBACK")


PLAY_TOKEN = None


# ───────────────────────── App Store Connect ─────────────────────────

ASC_BASE = "https://api.appstoreconnect.apple.com"


def asc_token():
    key = os.environ.get("ASC_KEY_P8", "").strip()
    if not key:
        print("ASC missing ASC_KEY_P8")
        return None
    if "BEGIN" not in key:
        key = ("-----BEGIN PRIVATE KEY-----\n" + key +
               "\n-----END PRIVATE KEY-----\n")
    now = int(time.time())
    header = b64url(json.dumps(
        {"alg": "ES256", "kid": ASC_KEY_ID, "typ": "JWT"}).encode())
    claim = b64url(json.dumps({
        "iss": ASC_ISSUER_ID, "iat": now, "exp": now + 1200,
        "aud": "appstoreconnect-v1"}).encode())
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    priv = serialization.load_pem_private_key(key.encode(), password=None)
    der = priv.sign(f"{header}.{claim}".encode(),
                    ec.ECDSA(hashes.SHA256()))
    r, s = utils.decode_dss_signature(der)
    sig = r.to_bytes(32, "big") + s.to_bytes(32, "big")
    return f"{header}.{claim}.{b64url(sig)}"


def asc_all(token, path):
    out, url = [], ASC_BASE + path
    while url:
        st, data = http("GET", url, token)
        if st >= 400:
            print("ASC_GET_FAILED", st, url.split("?")[0],
                  json.dumps(data)[:300])
            break
        out += data.get("data", [])
        url = (data.get("links") or {}).get("next")
    return out


def asc_app(token):
    st, data = http("GET", f"{ASC_BASE}/v1/apps?filter[bundleId]={PKG}",
                    token)
    apps = data.get("data", [])
    print("ASC_APP", st,
          [(a["id"], a["attributes"].get("name"),
            a["attributes"].get("sku")) for a in apps])
    return apps[0]["id"] if apps else None


def asc_usa_price(token, sid):
    rows_data, points = [], {}
    url = (f"{ASC_BASE}/v1/subscriptions/{sid}/prices"
           "?include=subscriptionPricePoint,territory&limit=200")
    while url:
        st, prices = http("GET", url, token)
        rows_data += prices.get("data", [])
        points.update({i["id"]: i for i in prices.get("included", [])
                       if i["type"] == "subscriptionPricePoints"})
        url = (prices.get("links") or {}).get("next")
    usa, rows, future = None, 0, []
    for pr in rows_data:
        rows += 1
        rel = pr.get("relationships", {})
        terr = (rel.get("territory", {}).get("data") or {}).get("id")
        if terr == "USA":
            pp = points.get(
                (rel.get("subscriptionPricePoint", {}).get("data")
                 or {}).get("id"), {})
            price = pp.get("attributes", {}).get("customerPrice")
            start = pr.get("attributes", {}).get("startDate")
            if start:
                future.append((start, price))
            else:
                usa = price
    return usa, rows, future


def asc_describe(token, aid, label="ASC"):
    versions = asc_all(token, f"/v1/apps/{aid}/appStoreVersions?limit=10")
    for v in versions:
        a = v["attributes"]
        print(label, "VERSION", a.get("versionString"),
              a.get("appStoreState"), a.get("releaseType"))
    groups = asc_all(token, f"/v1/apps/{aid}/subscriptionGroups")
    subs_by_pid = {}
    for g in groups:
        print(label, "GROUP", g["id"],
              g["attributes"].get("referenceName"))
        subs = asc_all(
            token, f"/v1/subscriptionGroups/{g['id']}/subscriptions")
        for s in subs:
            a = s["attributes"]
            subs_by_pid[a.get("productId")] = (g["id"], s)
            usa, rows, future = asc_usa_price(token, s["id"])
            locs = asc_all(
                token,
                f"/v1/subscriptions/{s['id']}/subscriptionLocalizations")
            print(label, "SUB", a.get("productId"), a.get("state"),
                  a.get("subscriptionPeriod"), "USA", usa,
                  "future", future, "price_rows", rows,
                  "locs", [l["attributes"].get("locale") for l in locs],
                  "reviewNote", bool(a.get("reviewNote")))
    for pid in PRODUCTS:
        if pid not in subs_by_pid:
            print(label, "SUB", pid, "MISSING target",
                  PRODUCTS[pid][2])
    return groups, subs_by_pid


def asc_price_point(token, sid, usd):
    url = (f"{ASC_BASE}/v1/subscriptions/{sid}/pricePoints"
           "?filter[territory]=USA&include=territory&limit=200")
    while url:
        st, data = http("GET", url, token)
        for p in data.get("data", []):
            terr = ((p.get("relationships", {}).get("territory", {})
                     .get("data") or {}).get("id"))
            if (p["attributes"].get("customerPrice") == usd
                    and terr in (None, "USA")):
                # A point whose territory is not USA is rejected by ASC
                # with UNSUPPORTED_TERRITORY; only accept a verified USA
                # point when territory data is present.
                if terr == "USA":
                    return p["id"]
        url = (data.get("links") or {}).get("next")
    print("ASC_PRICE_POINT_NOT_FOUND", sid, usd)
    return None


def asc_set_price(token, sid, usd, start_date=None, skip_usa=False):
    """Set USA price + equalizations. start_date None = immediate (new sub);
    a future date schedules a price change for an existing sub."""
    pp = asc_price_point(token, sid, usd)
    if not pp:
        return False
    attrs = {"startDate": start_date, "preserveCurrentPrice": False}
    st, data = (201, {}) if skip_usa else http(
        "POST", f"{ASC_BASE}/v1/subscriptionPrices", token, {
        "data": {"type": "subscriptionPrices", "attributes": attrs,
                 "relationships": {
                     "subscription": {"data": {
                         "type": "subscriptions", "id": sid}},
                     "subscriptionPricePoint": {"data": {
                         "type": "subscriptionPricePoints", "id": pp}},
                     "territory": {"data": {
                         "type": "territories", "id": "USA"}}}}})
    print("ASC_PRICE_USA", sid, usd, "start", start_date,
          "skip" if skip_usa else st,
          json.dumps(data)[:400] if st >= 400 else "ok")
    if st >= 400:
        return False
    st, data = http(
        "GET",
        f"{ASC_BASE}/v1/subscriptionPricePoints/{pp}/equalizations"
        "?include=territory&limit=200", token)
    eq = data.get("data", [])
    failed = 0
    for e in eq:
        terr = ((e.get("relationships", {}).get("territory", {})
                 .get("data") or {}).get("id"))
        if not terr:
            # Territory can ride in attributes on some responses.
            terr = e.get("attributes", {}).get("territory")
        if not terr:
            failed += 1
            if failed <= 2:
                print("ASC_PRICE_EQ_NO_TERRITORY", json.dumps(e)[:300])
            continue
        st2, d2 = http("POST", f"{ASC_BASE}/v1/subscriptionPrices", token, {
            "data": {"type": "subscriptionPrices", "attributes": attrs,
                     "relationships": {
                         "subscription": {"data": {
                             "type": "subscriptions", "id": sid}},
                         "subscriptionPricePoint": {"data": {
                             "type": "subscriptionPricePoints",
                             "id": e["id"]}},
                         "territory": {"data": {
                             "type": "territories", "id": terr}}}}})
        if st2 >= 400 and st2 != 409:
            failed += 1
            if failed <= 2:
                print("ASC_PRICE_EQ_FAIL", terr, st2,
                      json.dumps(d2)[:300])
    print("ASC_PRICES_ALL", sid, "rows", len(eq) + 1, "failed", failed)
    return failed == 0


def asc_apply(token, aid):
    groups, subs_by_pid = asc_describe(token, aid, "ASC_BEFORE")
    if not groups:
        print("ASC no subscription group; refusing to create a second one "
              "blindly")
        return
    gid = groups[0]["id"]
    # Group localizations (only fill gaps; never rename existing ones).
    glocs = asc_all(
        token, f"/v1/subscriptionGroups/{gid}/subscriptionGroupLocalizations")
    have = {l["attributes"]["locale"] for l in glocs}
    for locale, name in [("en-US", "Premium"), ("ar-SA", "بريميوم")]:
        if locale not in have:
            st, data = http(
                "POST", f"{ASC_BASE}/v1/subscriptionGroupLocalizations",
                token,
                {"data": {"type": "subscriptionGroupLocalizations",
                          "attributes": {"locale": locale, "name": name},
                          "relationships": {"subscriptionGroup": {
                              "data": {"type": "subscriptionGroups",
                                       "id": gid}}}}})
            print("ASC_GROUP_LOC", locale, st,
                  json.dumps(data)[:300] if st >= 400 else "ok")
    for pid, (_pp, period, usd, en, ar, _off, _pk) in PRODUCTS.items():
        entry = subs_by_pid.get(pid)
        created = False
        if entry is None:
            st, data = http("POST", f"{ASC_BASE}/v1/subscriptions", token, {
                "data": {"type": "subscriptions",
                         "attributes": {"name": en, "productId": pid,
                                        "subscriptionPeriod": period,
                                        "familySharable": False,
                                        "reviewNote": REVIEW_NOTE},
                         "relationships": {"group": {"data": {
                             "type": "subscriptionGroups", "id": gid}}}}})
            print("ASC_SUB_CREATE", pid, st,
                  json.dumps(data)[:400] if st >= 400 else "ok")
            if st >= 400:
                continue
            sub = data["data"]
            created = True
        else:
            sub = entry[1]
        sid = sub["id"]
        if not sub["attributes"].get("reviewNote"):
            st, data = http(
                "PATCH", f"{ASC_BASE}/v1/subscriptions/{sid}", token,
                {"data": {"type": "subscriptions", "id": sid,
                          "attributes": {"reviewNote": REVIEW_NOTE}}})
            print("ASC_SUB_REVIEW_NOTE", pid, st,
                  json.dumps(data)[:300] if st >= 400 else "ok")
        locs = asc_all(
            token, f"/v1/subscriptions/{sid}/subscriptionLocalizations")
        have_loc = {l["attributes"]["locale"] for l in locs}
        for locale, name in [("en-US", en), ("ar-SA", ar)]:
            if locale not in have_loc:
                st, data = http(
                    "POST", f"{ASC_BASE}/v1/subscriptionLocalizations",
                    token,
                    {"data": {"type": "subscriptionLocalizations",
                              "attributes": {
                                  "locale": locale, "name": name,
                                  "description": BENEFIT_APPLE[locale]},
                              "relationships": {"subscription": {
                                  "data": {"type": "subscriptions",
                                           "id": sid}}}}})
                print("ASC_SUB_LOC", pid, locale, st,
                      json.dumps(data)[:300] if st >= 400 else "ok")
        # A new subscription has no territory availability until it is
        # created; without it every price is UNSUPPORTED_TERRITORY.
        st, avail = http(
            "GET",
            f"{ASC_BASE}/v1/subscriptions/{sid}/subscriptionAvailability",
            token)
        if st >= 400 or not avail.get("data"):
            terrs = asc_all(token, "/v1/territories?limit=200")
            st, data = http(
                "POST", f"{ASC_BASE}/v1/subscriptionAvailabilities",
                token,
                {"data": {"type": "subscriptionAvailabilities",
                          "attributes": {
                              "availableInNewTerritories": True},
                          "relationships": {
                              "subscription": {"data": {
                                  "type": "subscriptions", "id": sid}},
                              "availableTerritories": {"data": [
                                  {"type": "territories", "id": t["id"]}
                                  for t in terrs]}}}})
            print("ASC_AVAILABILITY", pid, st, "territories", len(terrs),
                  json.dumps(data)[:400] if st >= 400 else "ok")
        usa, _rows, future = asc_usa_price(token, sid)
        if created or usa is None:
            asc_set_price(token, sid, usd)
        elif usa != usd:
            scheduled = [d for d, price in future if price == usd]
            if scheduled:
                print("ASC_PRICE_CHANGE_ALREADY_SCHEDULED", pid, future,
                      "rows", _rows)
                if _rows < 300:
                    asc_set_price(token, sid, usd,
                                  start_date=scheduled[0], skip_usa=True)
            else:
                # Price decrease to unify with Play: schedule from tomorrow;
                # existing subscribers move at their next renewal after it.
                start = (datetime.date.today()
                         + datetime.timedelta(days=2)).isoformat()
                print("ASC_PRICE_CHANGE", pid, "from", usa, "to", usd,
                      "start", start)
                if not asc_set_price(token, sid, usd, start_date=start):
                    start = (datetime.date.today()
                             + datetime.timedelta(days=8)).isoformat()
                    print("ASC_PRICE_CHANGE_RETRY", pid, "start", start)
                    asc_set_price(token, sid, usd, start_date=start)
        else:
            print("ASC_PRICE_OK", pid, usa)
    asc_describe(token, aid, "ASC_READBACK")


# ───────────────────────── RevenueCat ─────────────────────────

RC_BASE = "https://api.revenuecat.com/v2"
RC_KEY = os.environ.get("REVENUECAT_DEV_KEY", "").strip()


def rc(method, path, body=None):
    return http(method, RC_BASE + path, RC_KEY, body)


def rc_projects():
    projects, url = [], "/projects?limit=100"
    while url:
        st, data = rc("GET", url)
        if st >= 400:
            print("RC_PROJECTS_FAILED", st, json.dumps(data)[:300])
            return projects
        projects += data.get("items", [])
        nxt = data.get("next_page")
        url = nxt.replace(RC_BASE, "") if nxt else None
    return projects


def rc_find_project(projects):
    for p in projects:
        if (p.get("name") or "").strip().lower() == "phonewallpaper":
            return p
    return None


def rc_sample_identifier_format(projects):
    """Print subscription store_identifier shapes from a known fleet app so
    the Play base-plan suffix convention is evidence, not a guess."""
    for wanted in ("ekpssprep", "budgetplanner"):
        proj = next((p for p in projects
                     if (p.get("name") or "").lower() == wanted), None)
        if not proj:
            continue
        st, data = rc("GET", f"/projects/{proj['id']}/products?limit=100")
        print("RC_SAMPLE", wanted, proj["id"], st,
              [(p.get("store_identifier"), p.get("type"))
               for p in data.get("items", [])][:12])
        return


def rc_describe(project, label="RC"):
    pid = project["id"]
    print(label, "PROJECT", pid, project.get("name"))
    st, data = rc("GET", f"/projects/{pid}/apps?limit=100")
    apps = data.get("items", [])
    for a in apps:
        det = a.get("app_store") or a.get("play_store") or {}
        flags = {k: v for k, v in det.items()
                 if isinstance(v, bool) or k.endswith("vendor_number")}
        print(label, "APP", a["id"], a.get("type"), a.get("name"),
              det.get("bundle_id") or det.get("package_name"), flags)
    st, data = rc("GET", f"/projects/{pid}/products?limit=100")
    products = data.get("items", [])
    for p in products:
        print(label, "PRODUCT", p.get("app_id"),
              p.get("store_identifier"), p.get("type"), p["id"],
              p.get("state"))
    st, data = rc("GET", f"/projects/{pid}/entitlements?limit=100")
    entitlements = data.get("items", [])
    for e in entitlements:
        st2, attached = rc(
            "GET", f"/projects/{pid}/entitlements/{e['id']}/products"
            "?limit=100")
        print(label, "ENTITLEMENT", e.get("lookup_key"), e["id"],
              "products", [(p.get("app_id"), p.get("store_identifier"))
                           for p in attached.get("items", [])])
    st, data = rc("GET", f"/projects/{pid}/offerings?limit=100")
    offerings = data.get("items", [])
    for o in offerings:
        st2, pkgs = rc(
            "GET", f"/projects/{pid}/offerings/{o['id']}/packages?limit=100")
        for pk in pkgs.get("items", []):
            st3, attached = rc(
                "GET", f"/projects/{pid}/packages/{pk['id']}/products"
                "?limit=100")
            def prod_ref(p):
                inner = p.get("product") or p
                return (inner.get("app_id"),
                        inner.get("store_identifier") or p.get("product_id"))
            print(label, "PACKAGE", o.get("lookup_key"),
                  "current" if o.get("is_current") else "",
                  pk.get("lookup_key"), pk["id"], "products",
                  [prod_ref(p) for p in attached.get("items", [])])
    return apps, products, entitlements, offerings


def rc_public_keys(project_id, apps):
    for a in apps:
        if a.get("type") not in ("play_store", "app_store"):
            continue
        st, data = rc(
            "GET",
            f"/projects/{project_id}/apps/{a['id']}/public_api_keys")
        found = []

        def walk(obj):
            if isinstance(obj, str):
                if obj.startswith(("goog_", "appl_")):
                    found.append(obj)
            elif isinstance(obj, dict):
                for v in obj.values():
                    walk(v)
            elif isinstance(obj, list):
                for v in obj:
                    walk(v)

        walk(data)
        label = ("RC_PUBLIC_KEY_ANDROID" if a["type"] == "play_store"
                 else "RC_PUBLIC_KEY_IOS")
        # Public SDK keys ship inside the app; printing them is how they
        # reach IAPConfig, same as every other RoidNet app.
        print(label, st, found[0] if found else "MISSING")


def rc_apply(play_base_plans):
    projects = rc_projects()
    print("RC_PROJECTS_COUNT", len(projects))
    project = rc_find_project(projects)
    if project is None:
        st, data = rc("POST", "/projects", {"name": "phonewallpaper"})
        print("RC_PROJECT_CREATE", st,
              json.dumps(data)[:400] if st >= 400 else data.get("id"))
        if st >= 400:
            return
        project = data
    pid = project["id"]
    st, data = rc("GET", f"/projects/{pid}/apps?limit=100")
    apps = data.get("items", [])
    by_type = {a.get("type"): a for a in apps}
    if "play_store" not in by_type:
        st, data = rc("POST", f"/projects/{pid}/apps", {
            "name": "phonewallpaper Android", "type": "play_store",
            "play_store": {"package_name": PKG}})
        print("RC_APP_CREATE play_store", st,
              json.dumps(data)[:400] if st >= 400 else data.get("id"))
        if st < 400:
            by_type["play_store"] = data
    if "app_store" not in by_type:
        st, data = rc("POST", f"/projects/{pid}/apps", {
            "name": "phonewallpaper iOS", "type": "app_store",
            "app_store": {"bundle_id": PKG}})
        print("RC_APP_CREATE app_store", st,
              json.dumps(data)[:400] if st >= 400 else data.get("id"))
        if st < 400:
            by_type["app_store"] = data
    store_apps = [by_type[t] for t in ("play_store", "app_store")
                  if t in by_type]
    # Entitlement `pro` (single entitlement for every product).
    st, data = rc("GET", f"/projects/{pid}/entitlements?limit=100")
    entitlement = next((e for e in data.get("items", [])
                        if e.get("lookup_key") == "pro"), None)
    if entitlement is None:
        st, data = rc("POST", f"/projects/{pid}/entitlements", {
            "lookup_key": "pro", "display_name": "Pro"})
        print("RC_ENTITLEMENT_CREATE", st,
              json.dumps(data)[:400] if st >= 400 else data.get("id"))
        if st >= 400:
            return
        entitlement = data
    # Products: Apple id as-is; Play id with its active base plan suffix.
    st, data = rc("GET", f"/projects/{pid}/products?limit=100")
    have = {(p.get("app_id"), p.get("store_identifier")): p
            for p in data.get("items", [])}
    product_by_offering_pkg = {}
    all_product_ids = []
    for app in store_apps:
        for store_pid, (_pp, _ap, _usd, en, _ar, offering,
                        pkg_key) in PRODUCTS.items():
            if app["type"] == "play_store":
                bp = play_base_plans.get(store_pid)
                sid = f"{store_pid}:{bp}" if bp else store_pid
            else:
                sid = store_pid
            prod = have.get((app["id"], sid))
            if prod is None:
                st, data = rc("POST", f"/projects/{pid}/products", {
                    "store_identifier": sid, "app_id": app["id"],
                    "type": "subscription", "display_name": en})
                print("RC_PRODUCT_CREATE", app["type"], sid, st,
                      json.dumps(data)[:400] if st >= 400
                      else data.get("id"))
                if st >= 400:
                    continue
                prod = data
                have[(app["id"], sid)] = prod
            else:
                print("RC_PRODUCT_EXISTS", app["type"], sid)
            all_product_ids.append(prod["id"])
            product_by_offering_pkg.setdefault(
                (offering, pkg_key), []).append(prod["id"])
    st, data = rc(
        "POST",
        f"/projects/{pid}/entitlements/{entitlement['id']}"
        "/actions/attach_products",
        {"product_ids": all_product_ids})
    print("RC_ENTITLEMENT_ATTACH", st, len(all_product_ids),
          json.dumps(data)[:400] if st >= 400 else "ok")
    # Offerings: default (current) + discount (shown when paywall closes).
    st, data = rc("GET", f"/projects/{pid}/offerings?limit=100")
    offerings = {o.get("lookup_key"): o for o in data.get("items", [])}
    for lookup, is_current in [("default", True), ("discount", False)]:
        off = offerings.get(lookup)
        if off is None:
            st, data = rc("POST", f"/projects/{pid}/offerings", {
                "lookup_key": lookup,
                "display_name": lookup.title()})
            print("RC_OFFERING_CREATE", lookup, st,
                  json.dumps(data)[:400] if st >= 400 else data.get("id"))
            if st >= 400:
                continue
            off = data
            if is_current and not off.get("is_current"):
                st2, data2 = rc(
                    "POST", f"/projects/{pid}/offerings/{off['id']}",
                    {"is_current": True})
                print("RC_OFFERING_SET_CURRENT", lookup, st2,
                      json.dumps(data2)[:300] if st2 >= 400 else "ok")
        elif is_current and not off.get("is_current"):
            st, data = rc("POST", f"/projects/{pid}/offerings/{off['id']}",
                          {"is_current": True})
            print("RC_OFFERING_SET_CURRENT", lookup, st,
                  json.dumps(data)[:300] if st >= 400 else "ok")
        st, pkgs = rc(
            "GET", f"/projects/{pid}/offerings/{off['id']}/packages"
            "?limit=100")
        have_pkg = {pk.get("lookup_key"): pk
                    for pk in pkgs.get("items", [])}
        for position, pkg_key in enumerate(("$rc_monthly", "$rc_annual")):
            pk = have_pkg.get(pkg_key)
            if pk is None:
                st, data = rc(
                    "POST",
                    f"/projects/{pid}/offerings/{off['id']}/packages",
                    {"lookup_key": pkg_key,
                     "display_name": pkg_key.replace("$rc_", "").title(),
                     "position": position + 1})
                print("RC_PACKAGE_CREATE", lookup, pkg_key, st,
                      json.dumps(data)[:400] if st >= 400
                      else data.get("id"))
                if st >= 400:
                    continue
                pk = data
            ids = product_by_offering_pkg.get((lookup, pkg_key), [])
            if ids:
                st, data = rc(
                    "POST",
                    f"/projects/{pid}/packages/{pk['id']}"
                    "/actions/attach_products",
                    {"products": [{"product_id": i,
                                   "eligibility_criteria": "all"}
                                  for i in ids]})
                print("RC_PACKAGE_ATTACH", lookup, pkg_key, st,
                      json.dumps(data)[:400] if st >= 400 else "ok")
    # Store credentials from CI secrets (never printed).
    for app in store_apps:
        if app["type"] == "app_store":
            body = {"app_store": {
                "bundle_id": PKG,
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
            print("RC_IOS_CREDENTIAL_FIELDS", sorted(body["app_store"]))
            st, data = rc("POST", f"/projects/{pid}/apps/{app['id']}", body)
            print("RC_CREDENTIALS_IOS", st,
                  json.dumps(data)[:400] if st >= 400 else "ok")
            st, data = rc(
                "POST",
                f"/projects/{pid}/apps/{app['id']}"
                "/actions/configure_app_store_server_notifications",
                {"environment": "production", "overwrite": False})
            print("RC_ASN_PRODUCTION", st,
                  json.dumps(data)[:300] if st >= 400 else "ok")
            st, data = rc(
                "POST",
                f"/projects/{pid}/apps/{app['id']}"
                "/actions/configure_app_store_server_notifications",
                {"environment": "sandbox", "overwrite": False})
            print("RC_ASN_SANDBOX", st,
                  json.dumps(data)[:300] if st >= 400 else "ok")
        if app["type"] == "play_store":
            sa = ""
            for name in ("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON",
                         "FIREBASE_SA_JSON", "PLAY_SA_JSON"):
                if os.environ.get(name, "").strip():
                    sa = os.environ[name].strip()
                    print("RC_PLAY_SA_FROM", name)
                    break
            if sa:
                st, data = rc(
                    "POST", f"/projects/{pid}/apps/{app['id']}",
                    {"play_store": {
                        "package_name": PKG,
                        "play_service_account_credentials_json": sa}})
                print("RC_CREDENTIALS_PLAY", st,
                      json.dumps(data)[:400] if st >= 400 else "ok")
            else:
                print("RC_CREDENTIALS_PLAY missing_secret")
    apps, _p, _e, _o = rc_describe(project, "RC_READBACK")
    rc_public_keys(pid, apps)


def main():
    global PLAY_TOKEN
    mode = sys.argv[1] if len(sys.argv) > 1 else "state"
    print("MODE", mode, "package", PKG)
    secret_presence()
    PLAY_TOKEN = play_token()
    play_base_plans = {}
    if PLAY_TOKEN:
        subs = play_subs(PLAY_TOKEN)
        play_base_plans = play_describe(subs)
        if mode == "apply":
            play_base_plans = play_apply(PLAY_TOKEN) or play_base_plans
    token = asc_token()
    if token:
        aid = asc_app(token)
        if aid:
            if mode == "apply":
                asc_apply(token, aid)
            else:
                asc_describe(token, aid)
    if not RC_KEY:
        print("RC missing REVENUECAT_DEV_KEY in this repo scope")
    else:
        projects = rc_projects()
        print("RC_PROJECTS_COUNT", len(projects))
        rc_sample_identifier_format(projects)
        project = rc_find_project(projects)
        if mode == "apply":
            rc_apply(play_base_plans)
        elif project:
            apps, _p, _e, _o = rc_describe(project)
            rc_public_keys(project["id"], apps)
        else:
            print("RC_PROJECT phonewallpaper MISSING")
    print("RESULT done mode", mode)


if __name__ == "__main__":
    main()
