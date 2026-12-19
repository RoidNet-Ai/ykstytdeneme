#!/usr/bin/env python3
"""Targeted store product fixes (CI only, no submission/publish/delete).

Modes:
  inspect                 read-only detail for collage/invoice/asvab/ielts/ai.math
  collage <pid|all>       expand Play regions from same-price sibling products (US kept)
  invoice                 add Apple availability to premium_yearly if missing
  exam <asvabprep|ielts>  complete Apple products at documented plan prices,
                          create the two discount products, no review submission
  verify                  same as inspect (independent read-back)

Identity guard: package + Apple app id must match the audited values before
any write. Secrets come from CI env only and are never printed.
"""
import base64
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request

ASC = "https://api.appstoreconnect.apple.com"
ASC_KEY_ID = os.environ.get("ASC_KEY_ID", "XNCL6YSP92")
ASC_ISSUER_ID = os.environ.get(
    "ASC_ISSUER_ID", "b2ce6a35-e81a-49bf-8d70-71266b8ae739")
PLAY = "https://androidpublisher.googleapis.com/androidpublisher/v3"
FAIL = []

APPS = {
    "collage.arabic": ("com.roidnet.collage.arabic", "6849205419"),
    "invoice": ("com.roidnet.invoice", "6839984804"),
    "asvabprep": ("com.roidnet.asvabprep", "6848823898"),
    "ielts": ("com.roidnet.ielts", "6848824362"),
    "ai.math": ("com.roidnet.ai.math.solver.tutor.camera.exercise",
                "6792240159"),
}
# Documented plan prices (docs/competitor-study.md + products-and-pricing.md
# in asvabprep; docs/competitor-study.md + AppConfig price* in ielts).
PLAN = {
    "asvabprep": {"pro_weekly": "3.99", "pro_monthly": "9.99",
                  "pro_yearly": "29.99", "pro_yearly_discount": "19.99",
                  "pro_lifetime": "39.99",
                  "pro_lifetime_discount": "29.99"},
    "ielts": {"pro_weekly": "2.99", "pro_monthly": "6.99",
              "pro_yearly": "29.99", "pro_yearly_discount": "19.99",
              "pro_lifetime": "49.99", "pro_lifetime_discount": "34.99"},
}
DESC = {
    "asvabprep": ("All ASVAB sections and mocks open. No ads.",
                  "كل أقسام ASVAB والامتحانات التجريبية مفتوحة، بلا إعلانات."),
    "ielts": ("All IELTS skills and mocks open. No ads.",
              "كل مهارات IELTS والامتحانات التجريبية مفتوحة، بلا إعلانات."),
}
NAMES = {
    "pro_weekly": ("Pro Weekly", "برو أسبوعي"),
    "pro_monthly": ("Pro Monthly", "برو شهري"),
    "pro_yearly": ("Pro Yearly", "برو سنوي"),
    "pro_lifetime": ("Pro Lifetime", "برو مدى الحياة"),
    "pro_yearly_discount": ("Pro Yearly Offer", "عرض برو السنوي"),
    "pro_lifetime_discount": ("Pro Lifetime Offer", "عرض برو مدى الحياة"),
}
PERIODS = {"pro_weekly": "ONE_WEEK", "pro_monthly": "ONE_MONTH",
           "pro_yearly": "ONE_YEAR", "pro_yearly_discount": "ONE_YEAR"}
EXTRA_LOCALE = {
    "asvabprep": ("es-MX", {
        "pro_weekly": "Pro Semanal", "pro_monthly": "Pro Mensual",
        "pro_yearly": "Pro Anual", "pro_lifetime": "Pro de por vida",
        "pro_yearly_discount": "Oferta Pro Anual",
        "pro_lifetime_discount": "Oferta Pro de por vida"},
        "Todas las secciones ASVAB abiertas. Sin anuncios."),
    "ielts": ("tr", {
        "pro_weekly": "Pro Haftalık", "pro_monthly": "Pro Aylık",
        "pro_yearly": "Pro Yıllık", "pro_lifetime": "Pro Ömür Boyu",
        "pro_yearly_discount": "Pro Yıllık Teklif",
        "pro_lifetime_discount": "Pro Ömür Boyu Teklif"},
        "Tüm IELTS becerileri ve denemeleri açık. Reklamsız."),
}
REVIEW_IMG = {
    "asvabprep": ("asvabprep",
                  "fastlane/metadata/android/en-US/images/"
                  "phoneScreenshots/08.png"),
    "ielts": ("ielts",
              "store/fastlane/metadata/android/en-US/images/"
              "phoneScreenshots/10_settings.png"),
}


def http(method, url, token=None, body=None):
    h = {"Content-Type": "application/json"}
    if token:
        h["Authorization"] = "Bearer " + token
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            raw = r.read().decode("utf-8", "replace")
            return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw or "{}")
        except Exception:
            return e.code, {"raw": raw[:400]}


def b64url(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def asc_token():
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    now = int(time.time())
    header = b64url(json.dumps(
        {"alg": "ES256", "kid": ASC_KEY_ID, "typ": "JWT"}).encode())
    claim = b64url(json.dumps({
        "iss": ASC_ISSUER_ID, "iat": now, "exp": now + 1200,
        "aud": "appstoreconnect-v1"}).encode())
    pem = os.environ["ASC_KEY_P8"].strip()
    if "BEGIN" not in pem:
        pem = ("-----BEGIN PRIVATE KEY-----\n" + pem +
               "\n-----END PRIVATE KEY-----")
    key = serialization.load_pem_private_key(pem.encode(), None)
    der = key.sign(f"{header}.{claim}".encode(), ec.ECDSA(hashes.SHA256()))
    r, s = utils.decode_dss_signature(der)
    sig = r.to_bytes(32, "big") + s.to_bytes(32, "big")
    return f"{header}.{claim}.{b64url(sig)}"


def play_token():
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request as GReq
    for name in ("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON", "FIREBASE_SA_JSON",
                 "PLAY_SA_JSON"):
        if os.environ.get(name, "").strip():
            creds = service_account.Credentials.from_service_account_info(
                json.loads(os.environ[name]),
                scopes=["https://www.googleapis.com/auth/androidpublisher"])
            creds.refresh(GReq())
            return creds.token
    return None


def money_str(p):
    if not p:
        return None
    return f"{float(p.get('units') or 0) + (p.get('nanos') or 0)/1e9:.2f}"


def money_obj(usd):
    units, _, frac = usd.partition(".")
    return {"currencyCode": "USD", "units": units,
            "nanos": int((frac + "000000000")[:9])}


# ------------------------------------------------------------------- ASC
class Asc:
    def __init__(self):
        self.tok = asc_token()
        self.throttled = False

    def call(self, method, path, body=None, quiet=False):
        if self.throttled:  # hard stop: no further ASC request after 429
            return 429, {}
        url = path if path.startswith("http") else ASC + path
        st, out = http(method, url, self.tok, body)
        if st == 429:
            self.throttled = True
            print("THROTTLE 429 from ASC: no further ASC requests",
                  flush=True)
        if not quiet:
            extra = ""
            if st >= 400:
                extra = " " + json.dumps(out)[:350]
                if method != "GET":
                    FAIL.append(f"asc {method} {path[:70]} {st}")
            print("ASC", method, path[:95], "->", st, extra, flush=True)
        return st, out

    def all(self, path):
        out, url = [], path
        while url:
            st, data = self.call("GET", url, quiet=True)
            if st >= 400 or not isinstance(data, dict):
                print("ASC GET", url[:95], "->", st)
                return out
            out += data.get("data", []) if isinstance(
                data.get("data"), list) else []
            url = (data.get("links") or {}).get("next")
        return out

    def guard(self, slug):
        pkg, app_id = APPS[slug]
        st, app = self.call("GET", f"/v1/apps/{app_id}", quiet=True)
        attrs = (app.get("data") or {}).get("attributes") or {}
        ok = st == 200 and attrs.get("bundleId") == pkg
        print(f"GUARD {slug} app={app_id} bundle={attrs.get('bundleId')} "
              f"name={attrs.get('name')} ok={ok}")
        if not ok:
            raise SystemExit(f"identity guard failed for {slug}")
        return app_id

    def territories(self):
        return [t["id"] for t in self.all("/v1/territories?limit=200")]

    def sub_usa_price(self, sid):
        st, data = self.call(
            "GET", f"/v1/subscriptions/{sid}/prices?filter[territory]=USA"
                   "&include=subscriptionPricePoint&limit=50", quiet=True)
        if st != 200:
            return None, 0
        points = {i["id"]: (i.get("attributes") or {}).get("customerPrice")
                  for i in data.get("included", [])
                  if i.get("type") == "subscriptionPricePoints"}
        usa = None
        for row in data.get("data", []):
            if not (row.get("attributes") or {}).get("startDate"):
                ppid = (((row.get("relationships") or {})
                         .get("subscriptionPricePoint") or {})
                        .get("data") or {}).get("id")
                usa = points.get(ppid)
        return usa, len(data.get("data", []))

    def iap_usa_price(self, iid):
        st, data = self.call(
            "GET", f"/v2/inAppPurchases/{iid}/iapPriceSchedule"
                   "?include=manualPrices,baseTerritory", quiet=True)
        if st != 200 or not data.get("data"):
            return None, 0
        st, dp = self.call(
            "GET", f"/v1/inAppPurchasePriceSchedules/{data['data']['id']}"
                   "/manualPrices?include=inAppPurchasePricePoint,territory"
                   "&limit=200", quiet=True)
        if st != 200:
            return None, 0
        points = {i["id"]: (i.get("attributes") or {}).get("customerPrice")
                  for i in dp.get("included", [])
                  if i.get("type") == "inAppPurchasePricePoints"}
        usa = None
        for row in dp.get("data", []):
            rel = row.get("relationships") or {}
            terr = ((rel.get("territory") or {}).get("data") or {}).get("id")
            if terr == "USA":
                ppid = ((rel.get("inAppPurchasePricePoint") or {})
                        .get("data") or {}).get("id")
                usa = points.get(ppid)
        return usa, len(dp.get("data", []))

    def apple_detail(self, slug):
        app_id = self.guard(slug)
        vers = self.all(f"/v1/apps/{app_id}/appStoreVersions?limit=5")
        print(" versions", [(v["attributes"].get("versionString"),
                             v["attributes"].get("appStoreState"))
                            for v in vers])
        groups = self.all(f"/v1/apps/{app_id}/subscriptionGroups?limit=50")
        for g in groups:
            glocs = self.all(
                f"/v1/subscriptionGroups/{g['id']}/subscriptionGroupLocalizations?limit=50")
            print(f" group {g['id']} ref="
                  f"{g['attributes'].get('referenceName')} locs="
                  f"{[l['attributes'].get('locale') for l in glocs]}")
            for s in self.all(
                    f"/v1/subscriptionGroups/{g['id']}/subscriptions"
                    "?limit=50"):
                sid, a = s["id"], s["attributes"]
                locs = self.all(
                    f"/v1/subscriptions/{sid}/subscriptionLocalizations?limit=50")
                usa, rows = self.sub_usa_price(sid)
                st, av = self.call(
                    "GET", f"/v1/subscriptions/{sid}/subscriptionAvailability",
                    quiet=True)
                terr = []
                if av.get("data"):
                    terr = self.all(
                        f"/v1/subscriptionAvailabilities/{av['data']['id']}"
                        "/availableTerritories?limit=200")
                st2, shot = self.call(
                    "GET", f"/v1/subscriptions/{sid}/appStoreReviewScreenshot",
                    quiet=True)
                print(f" sub {a.get('productId')} id={sid} "
                      f"state={a.get('state')} period="
                      f"{a.get('subscriptionPeriod')} usa={usa} rows={rows} "
                      f"locs={[l['attributes'].get('locale') for l in locs]}"
                      f" avail_terr={len(terr)} shot="
                      f"{bool(shot.get('data'))}({st2})")
        for x in self.all(f"/v1/apps/{app_id}/inAppPurchasesV2?limit=50"):
            iid, a = x["id"], x["attributes"]
            locs = self.all(
                f"/v2/inAppPurchases/{iid}/inAppPurchaseLocalizations?limit=50")
            usa, rows = self.iap_usa_price(iid)
            st, av = self.call(
                "GET", f"/v2/inAppPurchases/{iid}/inAppPurchaseAvailability", quiet=True)
            terr = []
            if av.get("data"):
                terr = self.all(
                    f"/v1/inAppPurchaseAvailabilities/{av['data']['id']}"
                    "/availableTerritories?limit=200")
            st2, shot = self.call(
                "GET", f"/v2/inAppPurchases/{iid}/appStoreReviewScreenshot",
                quiet=True)
            print(f" iap {a.get('productId')} id={iid} state={a.get('state')}"
                  f" type={a.get('inAppPurchaseType')} usa={usa} rows={rows} "
                  f"locs={[l['attributes'].get('locale') for l in locs]} "
                  f"avail_terr={len(terr)} shot={bool(shot.get('data'))}"
                  f"({st2})")


# ------------------------------------------------------------------ Play
class Play:
    def __init__(self):
        self.tok = play_token()

    def call(self, method, path, body=None, quiet=False):
        st, out = http(method, PLAY + path, self.tok, body)
        if not quiet:
            extra = ""
            if st >= 400:
                extra = " " + json.dumps(out)[:350]
                if method != "GET":
                    FAIL.append(f"play {method} {path[:70]} {st}")
            print("PLAY", method, path[:95], "->", st, extra, flush=True)
        return st, out

    def detail(self, slug):
        pkg, _ = APPS[slug]
        base = f"/applications/{pkg}"
        st, subs = self.call("GET", base + "/subscriptions?pageSize=100",
                             quiet=True)
        print(f" play {slug} subs_http={st}")
        for sub in (subs or {}).get("subscriptions") or []:
            for bp in sub.get("basePlans") or []:
                cfgs = bp.get("regionalConfigs") or []
                us = next((c for c in cfgs if c.get("regionCode") == "US"),
                          None)
                auto = bp.get("autoRenewingBasePlanType") or {}
                print(f"  sub {sub.get('productId')} plan="
                      f"{bp.get('basePlanId')} state={bp.get('state')} "
                      f"period={auto.get('billingPeriodDuration')} "
                      f"us={money_str((us or {}).get('price'))} "
                      f"regions={len(cfgs)} other="
                      f"{bool(bp.get('otherRegionsConfig'))}")
        st, otp = self.call("GET", base + "/oneTimeProducts?pageSize=100",
                            quiet=True)
        print(f" play {slug} otp_http={st}")
        for p in (otp or {}).get("oneTimeProducts") or []:
            for po in p.get("purchaseOptions") or []:
                cfgs = po.get("regionalPricingAndAvailabilityConfigs") or []
                us = next((c for c in cfgs if c.get("regionCode") == "US"),
                          None)
                print(f"  otp {p.get('productId')} opt="
                      f"{po.get('purchaseOptionId')} state={po.get('state')} "
                      f"us={money_str((us or {}).get('price'))} "
                      f"regions={len(cfgs)} new_regions="
                      f"{bool(po.get('newRegionsConfig'))}")


def inspect():
    asc, play = Asc(), Play()
    for slug in ("collage.arabic", "invoice", "asvabprep", "ielts",
                 "ai.math"):
        print(f"===== {slug} =====")
        asc.apple_detail(slug)
        play.detail(slug)


# --------------------------------------------------------------- collage
def collage(target):
    play = Play()
    pkg, _ = APPS["collage.arabic"]
    base = f"/applications/{pkg}"
    # identity: products must be exactly the six audited ids
    st, subs = play.call("GET", base + "/subscriptions?pageSize=100",
                         quiet=True)
    st2, otp = play.call("GET", base + "/oneTimeProducts?pageSize=100",
                         quiet=True)
    sub_list = (subs or {}).get("subscriptions") or []
    otp_list = (otp or {}).get("oneTimeProducts") or []
    print("GUARD collage play subs", [s["productId"] for s in sub_list],
          "otp", [p["productId"] for p in otp_list])
    assert st == 200 and st2 == 200 and len(sub_list) == 4 \
        and len(otp_list) == 2, "collage identity guard"

    # Region prices copied from sibling fleet products at the exact same
    # US price (174 regions, audited run 50543884323). convertRegionPrices
    # returned 404 for this package in inspect run 50544582468.
    SOURCES = {
        "1.99": ("com.roidnet.mealplan.grocerylist", "sub", "pro_weekly"),
        "3.99": ("com.roidnet.mealplan.grocerylist", "sub", "pro_monthly"),
        "19.99": ("com.roidnet.mealplan.grocerylist", "sub", "pro_yearly"),
        "14.99": ("com.roidnet.mealplan.grocerylist", "sub", "pro_yrdisc"),
        "39.99": ("com.roidnet.photo.pdf.scan", "otp", "pro_lifetime"),
        "29.99": ("com.roidnet.home.cleaning.rotation", "otp",
                  "pro_lifetime_discount"),
    }
    cache = {}

    def converted(usd):
        if usd in cache:
            return cache[usd]
        spkg, kind, spid = SOURCES[usd]
        if kind == "sub":
            st, out = play.call(
                "GET", f"/applications/{spkg}/subscriptions/{spid}",
                quiet=True)
            assert st == 200, f"source {spkg} {spid} {st}"
            bp = out["basePlans"][0]
            cfgs = bp.get("regionalConfigs") or []
            other = bp.get("otherRegionsConfig")
        else:
            st, out = play.call(
                "GET", f"/applications/{spkg}/oneTimeProducts/{spid}",
                quiet=True)
            assert st == 200, f"source {spkg} {spid} {st}"
            po = out["purchaseOptions"][0]
            cfgs = po.get("regionalPricingAndAvailabilityConfigs") or []
            other = po.get("newRegionsConfig")
        conv = {c["regionCode"]: {"price": c["price"]} for c in cfgs}
        print(f"SOURCE {usd} from {spkg}/{spid} regions={len(conv)}")
        assert len(conv) >= 174, len(conv)
        assert money_str(conv["US"]["price"]) == usd, conv["US"]
        cache[usd] = (conv, other)
        return cache[usd]

    for sub in sub_list:
        pid = sub["productId"]
        if target not in ("all", pid):
            continue
        bp = sub["basePlans"][0]
        cfgs = bp.get("regionalConfigs") or []
        us = next(c for c in cfgs if c["regionCode"] == "US")
        usd = money_str(us["price"])
        if len(cfgs) > 50:
            print("SKIP sub already expanded", pid, len(cfgs))
            continue
        conv, other = converted(usd)
        new_bp = dict(bp)
        new_bp["regionalConfigs"] = [
            {"regionCode": rc, "newSubscriberAvailability": True,
             "price": v["price"]} for rc, v in sorted(conv.items())]
        if other:
            new_bp["otherRegionsConfig"] = {
                "usdPrice": other.get("usdPrice"),
                "eurPrice": other.get("eurPrice"),
                "newSubscriberAvailability": True}
        body = {"packageName": pkg, "productId": pid,
                "listings": sub.get("listings") or [],
                "basePlans": [new_bp]}
        play.call("PATCH", f"{base}/subscriptions/{pid}"
                           "?updateMask=listings,basePlans"
                           "&regionsVersion.version=2026/01", body)
        play.call("POST", f"{base}/subscriptions/{pid}/basePlans/"
                          f"{bp['basePlanId']}:activate", {})
    for p in otp_list:
        pid = p["productId"]
        if target not in ("all", pid):
            continue
        po = p["purchaseOptions"][0]
        cfgs = po.get("regionalPricingAndAvailabilityConfigs") or []
        us = next(c for c in cfgs if c["regionCode"] == "US")
        usd = money_str(us["price"])
        if len(cfgs) > 50:
            print("SKIP otp already expanded", pid, len(cfgs))
            continue
        conv, other = converted(usd)
        new_po = dict(po)
        new_po["regionalPricingAndAvailabilityConfigs"] = [
            {"regionCode": rc, "price": v["price"],
             "availability": "AVAILABLE"}
            for rc, v in sorted(conv.items())]
        if other:
            new_po["newRegionsConfig"] = {
                "usdPrice": other.get("usdPrice"),
                "eurPrice": other.get("eurPrice"),
                "availability": "AVAILABLE"}
        body = {"packageName": pkg, "productId": pid,
                "listings": p.get("listings") or [],
                "purchaseOptions": [new_po]}
        play.call("POST", f"{base}/oneTimeProducts:batchUpdate", {
            "requests": [{"oneTimeProduct": body,
                          "updateMask": "listings,purchaseOptions",
                          "regionsVersion": {"version": "2026/01"},
                          "allowMissing": False,
                          "latencyTolerance":
                              "PRODUCT_UPDATE_LATENCY_TOLERANCE_"
                              "LATENCY_TOLERANT"}]})
        play.call("POST",
                  f"{base}/oneTimeProducts/{pid}/purchaseOptions"
                  ":batchUpdateStates",
                  {"requests": [{"activatePurchaseOptionRequest": {
                      "packageName": pkg, "productId": pid,
                      "purchaseOptionId": po["purchaseOptionId"]}}]})
    print("--- read-back collage ---")
    play.detail("collage.arabic")


# --------------------------------------------------------------- invoice
def invoice():
    asc = Asc()
    app_id = asc.guard("invoice")
    groups = asc.all(f"/v1/apps/{app_id}/subscriptionGroups?limit=50")
    target = None
    for g in groups:
        for s in asc.all(f"/v1/subscriptionGroups/{g['id']}/subscriptions"
                         "?limit=50"):
            if s["attributes"].get("productId") == \
                    "com.roidnet.invoice.premium_yearly":
                target = s
    assert target, "premium_yearly not found"
    sid = target["id"]
    print("invoice premium_yearly", sid, target["attributes"].get("state"))
    st, av = asc.call("GET", f"/v1/subscriptions/{sid}/subscriptionAvailability",
                      quiet=True)
    print(" availability http", st, "present", bool(av.get("data")))
    if not av.get("data"):
        terr = asc.territories()
        print(" territories", len(terr))
        asc.call("POST", "/v1/subscriptionAvailabilities", {"data": {
            "type": "subscriptionAvailabilities",
            "attributes": {"availableInNewTerritories": True},
            "relationships": {
                "subscription": {"data": {"type": "subscriptions",
                                          "id": sid}},
                "availableTerritories": {"data": [
                    {"type": "territories", "id": t} for t in terr]}}}})
    print("--- read-back invoice ---")
    asc.apple_detail("invoice")


# ------------------------------------------------------------------ exam
def fetch_review_image(slug):
    repo, path = REVIEW_IMG[slug]
    tok = os.environ.get("GH_TOKEN", "")
    url = (f"https://api.github.com/repos/RoidNet-Ai/{repo}"
           f"/contents/{path}?ref=main")
    st, out = http("GET", url, tok or None)
    if st >= 400:
        st, out = http("GET", url, None)
    assert st == 200 and out.get("content"), f"review image {slug} {st}"
    data = base64.b64decode(out["content"])
    print(f"review image {slug} {path} bytes={len(data)}")
    # Apple review screenshots need iPhone dimensions (1179x2556 works,
    # 1080x1920 fails IMAGE_INCORRECT_DIMENSIONS). Center-crop + resize.
    try:
        import io
        from PIL import Image
        im = Image.open(io.BytesIO(data)).convert("RGB")
        print(" review image size", im.size)
        if im.size != (1179, 2556):
            target = 1179 / 2556
            w, h = im.size
            if w / h > target:
                nw = int(h * target)
                im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
            else:
                nh = int(w / target)
                im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
            im = im.resize((1179, 2556))
            buf = io.BytesIO()
            im.save(buf, "PNG")
            data = buf.getvalue()
            print(" review image resized bytes", len(data))
    except Exception as e:
        print(" review image resize failed", type(e).__name__)
    return data


def upload_shot(asc, kind, rel, rel_type, pid_internal, img, existing_path):
    st, shot = asc.call("GET", existing_path, quiet=True)
    if shot.get("data"):
        state = ((shot["data"].get("attributes") or {})
                 .get("assetDeliveryState") or {}).get("state")
        print(" shot exists", kind, pid_internal, state)
        if state != "FAILED":
            return
        asc.call("DELETE", f"/v1/{kind}/{shot['data']['id']}")
    st, created = asc.call("POST", f"/v1/{kind}", {"data": {
        "type": kind,
        "attributes": {"fileName": "paywall.png", "fileSize": len(img)},
        "relationships": {rel: {"data": {"type": rel_type,
                                         "id": pid_internal}}}}})
    if st >= 400:
        return
    d = created["data"]
    for op in d["attributes"].get("uploadOperations") or []:
        chunk = img[op["offset"]:op["offset"] + op["length"]]
        req = urllib.request.Request(
            op["url"], data=chunk, method=op["method"],
            headers={h["name"]: h["value"]
                     for h in op.get("requestHeaders", [])})
        with urllib.request.urlopen(req, timeout=90) as r:
            print(" shot upload chunk", r.status)
    asc.call("PATCH", f"/v1/{kind}/{d['id']}", {"data": {
        "type": kind, "id": d["id"],
        "attributes": {"uploaded": True,
                       "sourceFileChecksum": hashlib.md5(img).hexdigest()}}})


def exam(slug):
    asc = Asc()
    pkg, _ = APPS[slug]
    app_id = asc.guard(slug)
    plan, desc = PLAN[slug], DESC[slug]
    terr = asc.territories()
    print("territories", len(terr))
    img = fetch_review_image(slug)

    groups = asc.all(f"/v1/apps/{app_id}/subscriptionGroups?limit=50")
    assert len(groups) == 1, f"groups {len(groups)}"
    group_id = groups[0]["id"]
    glocs = {l["attributes"]["locale"] for l in asc.all(
        f"/v1/subscriptionGroups/{group_id}/subscriptionGroupLocalizations?limit=50")}
    extra_locale, extra_names, extra_desc = EXTRA_LOCALE[slug]
    for locale, name in (("en-US", "Pro"), ("ar-SA", "برو"),
                         (extra_locale, "Pro")):
        if locale not in glocs:
            asc.call("POST", "/v1/subscriptionGroupLocalizations", {"data": {
                "type": "subscriptionGroupLocalizations",
                "attributes": {"locale": locale, "name": name},
                "relationships": {"subscriptionGroup": {"data": {
                    "type": "subscriptionGroups", "id": group_id}}}}})

    subs = {s["attributes"]["productId"]: s for s in asc.all(
        f"/v1/subscriptionGroups/{group_id}/subscriptions?limit=50")}
    print("existing subs", sorted(subs))
    for suf, period in PERIODS.items():
        pid = f"{pkg}.{suf}"
        sub = subs.get(pid)
        if not sub:
            st, created = asc.call("POST", "/v1/subscriptions", {"data": {
                "type": "subscriptions",
                "attributes": {"name": NAMES[suf][0], "productId": pid,
                               "subscriptionPeriod": period,
                               "groupLevel": 1, "familySharable": False},
                "relationships": {"group": {"data": {
                    "type": "subscriptionGroups", "id": group_id}}}}})
            sub = created.get("data") or {}
        sid = sub.get("id")
        print("sub", suf, sid, (sub.get("attributes") or {}).get("state"))
        if not sid:
            FAIL.append(f"sub create {suf}")
            continue
        locs = {l["attributes"]["locale"] for l in asc.all(
            f"/v1/subscriptions/{sid}/subscriptionLocalizations?limit=50")}
        for locale, name, d in (("en-US", NAMES[suf][0], desc[0]),
                                ("ar-SA", NAMES[suf][1], desc[1]),
                                (extra_locale, extra_names[suf],
                                 extra_desc)):
            if locale not in locs:
                asc.call("POST", "/v1/subscriptionLocalizations", {"data": {
                    "type": "subscriptionLocalizations",
                    "attributes": {"locale": locale, "name": name,
                                   "description": d},
                    "relationships": {"subscription": {"data": {
                        "type": "subscriptions", "id": sid}}}}})
        usa, _ = asc.sub_usa_price(sid)
        print(" sub usa price", suf, usa, "plan", plan[suf])
        if usa != plan[suf]:
            points = asc.all(
                f"/v1/subscriptions/{sid}/pricePoints"
                "?filter[territory]=USA&limit=200")
            point = next((p for p in points
                          if p["attributes"].get("customerPrice")
                          == plan[suf]), None)
            if point:
                asc.call("POST", "/v1/subscriptionPrices", {"data": {
                    "type": "subscriptionPrices",
                    "attributes": {"preserveCurrentPrice": False},
                    "relationships": {
                        "subscription": {"data": {
                            "type": "subscriptions", "id": sid}},
                        "subscriptionPricePoint": {"data": {
                            "type": "subscriptionPricePoints",
                            "id": point["id"]}}}}})
            else:
                print(" PRICE POINT NOT FOUND", suf, plan[suf])
                FAIL.append(f"sub price point {suf}")
        st, av = asc.call("GET", f"/v1/subscriptions/{sid}/subscriptionAvailability",
                          quiet=True)
        if not av.get("data"):
            asc.call("POST", "/v1/subscriptionAvailabilities", {"data": {
                "type": "subscriptionAvailabilities",
                "attributes": {"availableInNewTerritories": True},
                "relationships": {
                    "subscription": {"data": {"type": "subscriptions",
                                              "id": sid}},
                    "availableTerritories": {"data": [
                        {"type": "territories", "id": t}
                        for t in terr]}}}})
        else:
            cur = asc.all(f"/v1/subscriptionAvailabilities/"
                          f"{av['data']['id']}/availableTerritories"
                          "?limit=200")
            print(" sub avail territories", suf, len(cur))
            if len(cur) < len(terr):
                asc.call("POST", "/v1/subscriptionAvailabilities", {"data": {
                    "type": "subscriptionAvailabilities",
                    "attributes": {"availableInNewTerritories": True},
                    "relationships": {
                        "subscription": {"data": {
                            "type": "subscriptions", "id": sid}},
                        "availableTerritories": {"data": [
                            {"type": "territories", "id": t}
                            for t in terr]}}}})
        # Re-post USA price after availability expansion: Apple equalizes
        # prices to all available territories (collage subs have 175 price
        # rows; exam subs created with 1-territory availability have 1).
        points = asc.all(f"/v1/subscriptions/{sid}/pricePoints"
                         "?filter[territory]=USA&limit=200")
        point = next((pp for pp in points
                      if pp["attributes"].get("customerPrice")
                      == plan[suf]), None)
        if point:
            asc.call("POST", "/v1/subscriptionPrices", {"data": {
                "type": "subscriptionPrices",
                "attributes": {"preserveCurrentPrice": False},
                "relationships": {
                    "subscription": {"data": {"type": "subscriptions",
                                              "id": sid}},
                    "subscriptionPricePoint": {"data": {
                        "type": "subscriptionPricePoints",
                        "id": point["id"]}}}}})
            total = asc.all(f"/v1/subscriptions/{sid}/prices?limit=200")
            print(" sub price rows total", suf, len(total))
        upload_shot(asc, "subscriptionAppStoreReviewScreenshots",
                    "subscription", "subscriptions", sid, img,
                    f"/v1/subscriptions/{sid}/appStoreReviewScreenshot")

    iaps = {i["attributes"]["productId"]: i for i in asc.all(
        f"/v1/apps/{app_id}/inAppPurchasesV2?limit=50")}
    print("existing iaps", sorted(iaps))
    for suf in ("pro_lifetime", "pro_lifetime_discount"):
        pid = f"{pkg}.{suf}"
        iap = iaps.get(pid)
        if not iap:
            st, created = asc.call("POST", "/v2/inAppPurchases", {"data": {
                "type": "inAppPurchases",
                "attributes": {"name": NAMES[suf][0], "productId": pid,
                               "inAppPurchaseType": "NON_CONSUMABLE",
                               "familySharable": False},
                "relationships": {"app": {"data": {"type": "apps",
                                                   "id": app_id}}}}})
            iap = created.get("data") or {}
        iid = iap.get("id")
        print("iap", suf, iid, (iap.get("attributes") or {}).get("state"))
        if not iid:
            FAIL.append(f"iap create {suf}")
            continue
        locs = {l["attributes"]["locale"] for l in asc.all(
            f"/v2/inAppPurchases/{iid}/inAppPurchaseLocalizations?limit=50")}
        for locale, name, d in (("en-US", NAMES[suf][0], desc[0]),
                                ("ar-SA", NAMES[suf][1], desc[1]),
                                (extra_locale, extra_names[suf],
                                 extra_desc)):
            if locale not in locs:
                asc.call("POST", "/v1/inAppPurchaseLocalizations", {"data": {
                    "type": "inAppPurchaseLocalizations",
                    "attributes": {"locale": locale, "name": name,
                                   "description": d},
                    "relationships": {"inAppPurchaseV2": {"data": {
                        "type": "inAppPurchases", "id": iid}}}}})
        usa, _ = asc.iap_usa_price(iid)
        print(" iap usa price", suf, usa, "plan", plan[suf])
        if usa != plan[suf]:
            point, url = None, (f"/v2/inAppPurchases/{iid}/pricePoints"
                                "?filter[territory]=USA&limit=200")
            while url and not point:
                st, points = asc.call("GET", url, quiet=True)
                point = next((p for p in points.get("data", [])
                              if p["attributes"].get("customerPrice")
                              == plan[suf]), None)
                nxt = (points.get("links") or {}).get("next")
                url = nxt.replace(ASC, "") if nxt else None
            if point:
                asc.call("POST", "/v1/inAppPurchasePriceSchedules", {"data": {
                    "type": "inAppPurchasePriceSchedules",
                    "relationships": {
                        "inAppPurchase": {"data": {
                            "type": "inAppPurchases", "id": iid}},
                        "baseTerritory": {"data": {
                            "type": "territories", "id": "USA"}},
                        "manualPrices": {"data": [{
                            "type": "inAppPurchasePrices",
                            "id": "${newprice}"}]}}},
                    "included": [{
                        "type": "inAppPurchasePrices", "id": "${newprice}",
                        "attributes": {"startDate": None},
                        "relationships": {"inAppPurchasePricePoint": {
                            "data": {"type": "inAppPurchasePricePoints",
                                     "id": point["id"]}}}}]})
            else:
                print(" IAP PRICE POINT NOT FOUND", suf, plan[suf])
                FAIL.append(f"iap price point {suf}")
        st, av = asc.call("GET", f"/v2/inAppPurchases/{iid}/inAppPurchaseAvailability",
                          quiet=True)
        if not av.get("data"):
            asc.call("POST", "/v1/inAppPurchaseAvailabilities", {"data": {
                "type": "inAppPurchaseAvailabilities",
                "attributes": {"availableInNewTerritories": True},
                "relationships": {
                    "inAppPurchase": {"data": {"type": "inAppPurchases",
                                               "id": iid}},
                    "availableTerritories": {"data": [
                        {"type": "territories", "id": t}
                        for t in terr]}}}})
        else:
            cur = asc.all(f"/v1/inAppPurchaseAvailabilities/"
                          f"{av['data']['id']}/availableTerritories"
                          "?limit=200")
            print(" iap avail territories", suf, len(cur))
            if len(cur) < len(terr):
                asc.call("POST", "/v1/inAppPurchaseAvailabilities", {"data": {
                    "type": "inAppPurchaseAvailabilities",
                    "attributes": {"availableInNewTerritories": True},
                    "relationships": {
                        "inAppPurchase": {"data": {
                            "type": "inAppPurchases", "id": iid}},
                        "availableTerritories": {"data": [
                            {"type": "territories", "id": t}
                            for t in terr]}}}})
        upload_shot(asc, "inAppPurchaseAppStoreReviewScreenshots",
                    "inAppPurchaseV2", "inAppPurchases", iid, img,
                    f"/v2/inAppPurchases/{iid}/appStoreReviewScreenshot")
    print(f"--- read-back {slug} ---")
    asc.apple_detail(slug)


def probe(slug):
    asc = Asc()
    app_id = asc.guard(slug)
    if slug in ("asvabprep", "ielts", "collage.arabic"):
        groups = asc.all(f"/v1/apps/{app_id}/subscriptionGroups?limit=50")
        for g in groups:
            for s in asc.all(f"/v1/subscriptionGroups/{g['id']}"
                             "/subscriptions?limit=50"):
                print(" SUBATTR", s["attributes"])
                vers = asc.all(f"/v1/subscriptions/{s['id']}/versions"
                               "?limit=10")
                for v in vers:
                    print("  SUBVER", v["id"], v["attributes"])
                st, shot = asc.call(
                    "GET", f"/v1/subscriptions/{s['id']}"
                           "/appStoreReviewScreenshot", quiet=True)
                sa = (shot.get("data") or {}).get("attributes") or {}
                prices = asc.all(f"/v1/subscriptions/{s['id']}/prices"
                                 "?limit=200")
                print("  PRICES total", len(prices))
                locs = asc.all(f"/v1/subscriptions/{s['id']}"
                               "/subscriptionLocalizations?limit=50")
                print("  LOCS", [(l["attributes"].get("locale"),
                                  l["attributes"].get("name"),
                                  bool(l["attributes"].get("description")))
                                 for l in locs])
                print("  SHOT", sa.get("assetDeliveryState"),
                      (sa.get("imageAsset") or {}).get("width"),
                      (sa.get("imageAsset") or {}).get("height"))
        for x in asc.all(f"/v1/apps/{app_id}/inAppPurchasesV2?limit=50"):
            print(" IAPATTR", x["attributes"])
            vers = asc.all(f"/v2/inAppPurchases/{x['id']}/versions?limit=10")
            for v in vers:
                print("  IAPVER", v["id"], v["attributes"])
        return
    for path in (f"/v1/apps/{app_id}/inAppPurchases?limit=50",
                 f"/v1/apps/{app_id}/inAppPurchasesV2?limit=50",
                 f"/v1/apps/{app_id}/subscriptionGroups?limit=50"
                 "&include=subscriptions",
                 "/v1/subscriptions?filter[productId]="
                 f"com.roidnet.{slug}.pro_yearly_discount",
                 "/v2/inAppPurchases?filter[productId]="
                 f"com.roidnet.{slug}.pro_lifetime_discount"):
        st, out = asc.call("GET", path)
        data = out.get("data") or []
        if isinstance(data, list):
            print(" probe rows", [(d.get("id"),
                                   (d.get("attributes") or {}).get(
                                       "productId"),
                                   (d.get("attributes") or {}).get("state"))
                                  for d in data])
        inc = out.get("included") or []
        if inc:
            print(" probe included", [(d.get("type"), d.get("id"),
                                       (d.get("attributes") or {}).get(
                                           "productId")) for d in inc])


def equalize(slug, suf):
    asc = Asc()
    pkg, _ = APPS[slug]
    app_id = asc.guard(slug)
    plan = PLAN[slug]
    groups = asc.all(f"/v1/apps/{app_id}/subscriptionGroups?limit=50")
    sub = None
    for g in groups:
        for s in asc.all(f"/v1/subscriptionGroups/{g['id']}/subscriptions"
                         "?limit=50"):
            if s["attributes"].get("productId") == f"{pkg}.{suf}":
                sub = s
    if asc.throttled:
        FAIL.append(f"equalize {suf} 429")
        return
    assert sub, suf
    sid = sub["id"]
    points = asc.all(f"/v1/subscriptions/{sid}/pricePoints"
                     "?filter[territory]=USA&limit=200")
    point = next(pp for pp in points
                 if pp["attributes"].get("customerPrice") == plan[suf])
    print("usa point", point["id"], plan[suf])
    eq = asc.all(f"/v1/subscriptionPricePoints/{point['id']}/equalizations"
                 "?limit=200&include=territory")
    print("equalizations", len(eq),
          [(e["id"], e["attributes"].get("customerPrice"),
            e["attributes"].get("territory")) for e in eq[:3]])
    existing = asc.all(f"/v1/subscriptions/{sid}/prices?limit=200"
                       "&include=territory,subscriptionPricePoint")
    if asc.throttled or not eq:
        FAIL.append(f"equalize {suf} 429")
        return
    print("existing price rows", len(existing))
    have = set()
    for row in existing:
        ppid = (((row.get("relationships") or {})
                 .get("subscriptionPricePoint") or {})
                .get("data") or {}).get("id")
        if ppid:
            have.add(ppid)
    done = 0
    for e in eq:
        if e["id"] in have:
            continue
        st, _ = asc.call("POST", "/v1/subscriptionPrices", {"data": {
            "type": "subscriptionPrices",
            "attributes": {"preserveCurrentPrice": False},
            "relationships": {
                "subscription": {"data": {"type": "subscriptions",
                                          "id": sid}},
                "subscriptionPricePoint": {"data": {
                    "type": "subscriptionPricePoints",
                    "id": e["id"]}}}}}, quiet=True)
        if st < 300:
            done += 1
            time.sleep(0.35)  # pace price posts under ASC quota
        elif st == 429:
            print(" THROTTLE 429: stopping equalize immediately")
            FAIL.append(f"equalize {suf} 429")
            break
        else:
            print(" price post failed", e["id"], st)
            FAIL.append(f"equalize {suf} {st}")
    print("equalized posted", done)
    if asc.throttled:
        print("read-back skipped: ASC throttled")
        return
    total = asc.all(f"/v1/subscriptions/{sid}/prices?limit=200")
    print("price rows total now", len(total))
    asc.apple_detail(slug)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "inspect"
    arg = sys.argv[2] if len(sys.argv) > 2 else "all"
    print("MODE", mode, arg)
    if mode in ("inspect", "verify"):
        inspect()
    elif mode == "collage":
        collage(arg)
    elif mode == "invoice":
        invoice()
    elif mode == "equalize":
        slug, suf = arg.split(":")
        equalize(slug, suf)
    elif mode == "probe":
        probe(arg)
    elif mode == "exam":
        assert arg in PLAN, arg
        exam(arg)
    else:
        raise SystemExit(f"unknown mode {mode}")
    print("FAILURES", FAIL)
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
