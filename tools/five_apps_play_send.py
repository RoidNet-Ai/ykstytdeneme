#!/usr/bin/env python3
"""ibsdiary Play execution ONLY (Muhammad upload/send order).
Guarded to com.roidnet.ibsdiary. No Apple writes at all.
Modes (MODE env): audit | internal | prepare | send | verify
- internal: upload AAB (AAB_PATH) to internal track as draft, commit
  changesNotSentForReview=true (plain fallback only if Play says the
  flag must not be set for internal), read back. Never production.
- prepare: Play one-time products create/activate, listings+contact
  commit-not-sent only, Data Safety POST, RevenueCat play_store
  products/entitlement/offerings verify (create play side if missing).
- send: ONE edit with listings+details+images+production release
  (completed, release notes en-US+ar), validate, commit
  changesNotSentForReview=false (plain fallback only if Play says the
  flag must not be set), then independent read-back in a fresh edit.
- audit/verify: read-only Play + RevenueCat read-back.
Images from APP_SRC (checkout of RoidNet-Ai/ibsdiary):
icon store/icon-512.png, feature store/screenshots/graphics/{en,ar}/feature.png,
phone store/screenshots/google-play/{en,ar}/01..08.png (exactly 8 required),
tablet store/screenshots/ipad/{en,ar}/*.png attempted for seven/ten inch.
429 = hard stop. Secrets from CI env only, never printed.
"""
import csv, glob, hashlib, io, json, os, struct, sys
os.environ.setdefault("MODE", "audit")  # store_prepare import must not apply
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import requests
import five_apps_store_prepare as SP

MODE = os.environ.get("PLAY_MODE", "audit")
PKG = SP.PKG
assert SP.PKG == PKG
CODE = os.environ.get("VERSION_CODE", "5")
VNAME = os.environ.get("VERSION_NAME", "1.1.3")
APP_SRC = os.environ.get("APP_SRC", "app-src")
FAIL = []

def log(*a): print(*a, flush=True)

def session():
    ps = SP.play_session()
    if ps is None:
        log("PLAY no SA secret"); sys.exit(2)
    return ps

B = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
U = f"https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/{PKG}"

def call(ps, method, url, **kw):
    r = ps.request(method, url, timeout=600, **kw)
    if r.status_code == 429:
        log("429 RATE LIMIT HARD STOP", method, url); sys.exit(3)
    return r

def readback(ps, tag):
    r = call(ps, "POST", f"{B}/edits", json={})
    log(tag, "edit insert", r.status_code)
    if r.status_code >= 400:
        log(tag, r.text[:800]); FAIL.append("edit insert"); return
    eid = r.json()["id"]
    rr = call(ps, "GET", f"{B}/edits/{eid}/tracks")
    for tr in rr.json().get("tracks", []):
        for rel in tr.get("releases", []):
            log(tag, "track", tr.get("track"), rel.get("status"),
                rel.get("versionCodes"), rel.get("name"),
                [(n.get("language"), len(n.get("text") or ""))
                 for n in rel.get("releaseNotes", [])])
    rr = call(ps, "GET", f"{B}/edits/{eid}/bundles")
    log(tag, "bundles", rr.status_code,
        [b.get("versionCode") for b in (rr.json().get("bundles") or [])])
    rr = call(ps, "GET", f"{B}/edits/{eid}/listings")
    for li in rr.json().get("listings", []):
        log(tag, "listing", li.get("language"), repr(li.get("title")),
            "shortLen", len(li.get("shortDescription") or ""),
            "fullLen", len(li.get("fullDescription") or ""))
        for typ in ("icon", "featureGraphic", "phoneScreenshots",
                    "sevenInchScreenshots", "tenInchScreenshots"):
            ri = call(ps, "GET", f"{B}/edits/{eid}/listings/{li.get('language')}/{typ}")
            imgs = (ri.json().get("images") or []) if ri.status_code < 400 else []
            log(tag, "images", li.get("language"), typ, ri.status_code, len(imgs))
    rr = call(ps, "GET", f"{B}/edits/{eid}/details")
    log(tag, "details", rr.status_code, rr.text[:500])
    call(ps, "DELETE", f"{B}/edits/{eid}")

def products_read(ps, tag):
    seen = {}
    rr = call(ps, "GET", f"{B}/subscriptions", params={"pageSize": 50})
    for s_ in (rr.json().get("subscriptions", []) if rr.content else []):
        for bp in s_.get("basePlans", []):
            log(tag, "SUB", s_.get("productId"), bp.get("basePlanId"), bp.get("state"),
                "US", SP.us_price(bp.get("regionalConfigs")),
                "regions", len(bp.get("regionalConfigs") or []))
            seen[s_.get("productId")] = bp.get("state")
    rr = call(ps, "GET", f"{B}/oneTimeProducts", params={"pageSize": 50})
    log(tag, "otp list", rr.status_code)
    for p_ in (rr.json().get("oneTimeProducts", []) if rr.content else []):
        for o in p_.get("purchaseOptions", []):
            log(tag, "OTP", p_.get("productId"), o.get("purchaseOptionId"), o.get("state"),
                "US", SP.us_price(o.get("regionalPricingAndAvailabilityConfigs")),
                "regions", len(o.get("regionalPricingAndAvailabilityConfigs") or []))
            seen[p_.get("productId")] = o.get("state")
    return seen

def rc_verify(create_missing=False):
    key = os.environ.get("REVENUECAT_DEV_KEY", "").strip()
    if not key:
        log("RC no dev key"); FAIL.append("rc key"); return
    H = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    proj = SP.RC_PROJECT
    if not proj:
        rr = requests.get("https://api.revenuecat.com/v2/projects?limit=100", headers=H, timeout=60)
        for p in (rr.json().get("items") or []) if rr.status_code < 400 else []:
            ra = requests.get(f"https://api.revenuecat.com/v2/projects/{p['id']}/apps?limit=100", headers=H, timeout=60)
            for a in (ra.json().get("items") or []) if ra.status_code < 400 else []:
                b = (a.get("app_store") or {}).get("bundle_id") or (a.get("play_store") or {}).get("package_name") or ""
                if b == PKG:
                    proj = p["id"]; break
            if proj: break
        log("RC project resolved", proj)
    RB = f"https://api.revenuecat.com/v2/projects/{proj}"
    def rc(method, path, body=None):
        r = requests.request(method, RB + path, headers=H, json=body, timeout=60)
        if r.status_code == 429:
            log("429 RATE LIMIT HARD STOP rc"); sys.exit(3)
        return r
    def items(path):
        out, url = [], path
        while url:
            r = rc("GET", url)
            if r.status_code >= 400:
                log("RC GET", url, r.status_code, r.text[:300]); return out
            d = r.json(); out += d.get("items", [])
            url = d.get("next_page")
            if url and url.startswith("http"):
                url = url.split("/v2/projects/" + proj, 1)[-1]
        return out
    apps = items("/apps?limit=50")
    play_app = next((a for a in apps if a.get("type") == "play_store"), None)
    log("RC play app", play_app and play_app.get("id"),
        (play_app or {}).get("play_store", {}).get("package_name"))
    if not play_app:
        FAIL.append("rc play app"); return
    prods = items("/products?limit=100")
    by_ident = {(p.get("app_id"), p.get("store_identifier")): p for p in prods}
    want = []
    for pid, (kind, _p, usd, en, ar, bp, period) in SP.PRODUCTS.items():
        ident = f"{pid}:{bp}" if kind == "sub" else pid
        want.append((pid, ident, en))
        p = by_ident.get((play_app["id"], ident))
        log("RC_PRODUCT", ident, bool(p), p and p.get("id"), p and p.get("type"))
        if not p and create_missing:
            r = rc("POST", "/products", {"store_identifier": ident,
                   "app_id": play_app["id"],
                   "type": "subscription" if kind == "sub" else "one_time",
                   "display_name": en})
            log("RC_PRODUCT create", ident, r.status_code, r.text[:300] if r.status_code >= 400 else "")
            if r.status_code < 400:
                p = r.json(); by_ident[(play_app["id"], ident)] = p
            else:
                FAIL.append(f"rc create {ident}")
    ents = items("/entitlements?limit=50")
    ent = next((e for e in ents if e.get("lookup_key") == "pro"), None)
    log("RC entitlement pro", ent and ent.get("id"))
    if ent:
        attached = items(f"/entitlements/{ent['id']}/products?limit=100")
        refs = sorted(p.get("store_identifier") for p in attached
                      if p.get("app_id") == play_app["id"])
        log("RC entitlement play products", refs)
        missing = [by_ident[(play_app["id"], i)]["id"] for _pid, i, _en in want
                   if (play_app["id"], i) in by_ident and i not in refs]
        if missing and create_missing:
            r = rc("POST", f"/entitlements/{ent['id']}/actions/attach_products",
                   {"product_ids": missing})
            log("RC attach", r.status_code, r.text[:300] if r.status_code >= 400 else "")
    for off in items("/offerings?limit=50"):
        pkgs = items(f"/offerings/{off['id']}/packages?limit=50")
        for pk in pkgs:
            attached = items(f"/packages/{pk['id']}/products?limit=50")
            refs = sorted(p.get("store_identifier") for p in attached
                          if p.get("app_id") == play_app["id"])
            log("RC offering", off.get("lookup_key"), "current", off.get("is_current"),
                pk.get("lookup_key"), refs)

def internal(ps):
    aab = os.environ["AAB_PATH"]
    data = open(aab, "rb").read()
    log("AAB bytes", len(data), "sha256", hashlib.sha256(data).hexdigest()[:16],
        "magic", data[:2])
    assert data[:2] == b"PK", "not a zip/aab"
    r = call(ps, "POST", f"{B}/edits", json={}); eid = r.json()["id"]
    rr = call(ps, "GET", f"{B}/edits/{eid}/bundles")
    codes = [str(b.get("versionCode")) for b in (rr.json().get("bundles") or [])]
    log("bundles before", codes)
    if CODE not in codes:
        r = call(ps, "POST", f"{U}/edits/{eid}/bundles?uploadType=media",
                 data=data, headers={"Content-Type": "application/octet-stream"})
        log("UPLOAD_BUNDLE", r.status_code, r.text[:800] if r.status_code >= 400 else
            json.dumps({k: r.json().get(k) for k in ("versionCode", "sha1", "sha256")})[:300])
        if r.status_code >= 400:
            FAIL.append("bundle upload"); call(ps, "DELETE", f"{B}/edits/{eid}"); return
        assert str(r.json().get("versionCode")) == CODE, r.json()
    else:
        log("bundle already uploaded", CODE)
    r = call(ps, "PUT", f"{B}/edits/{eid}/tracks/internal",
             json={"track": "internal",
                   "releases": [{"name": VNAME, "versionCodes": [CODE], "status": "draft"}]})
    log("TRACK internal draft", r.status_code, r.text[:500] if r.status_code >= 400 else "")
    if r.status_code >= 400:
        FAIL.append("internal track"); return
    r = call(ps, "POST", f"{B}/edits/{eid}:commit",
             params={"changesNotSentForReview": "true"}, json={})
    log("COMMIT not-sent", r.status_code, r.text[:600] if r.status_code >= 400 else "")
    if r.status_code == 400 and "must not be set" in r.text:
        r = call(ps, "POST", f"{B}/edits/{eid}:commit", json={})
        log("COMMIT plain (internal auto-send)", r.status_code,
            r.text[:600] if r.status_code >= 400 else "")
    if r.status_code >= 400:
        FAIL.append("internal commit"); return
    readback(ps, "AFTER_INTERNAL")

def prepare(ps):
    # one-time products (lifetime + discount) create/activate; subs verify/activate
    def convert(usd):
        rr = call(ps, "POST", f"{B}/pricing:convertRegionPrices", json={"price": SP.money(usd)})
        log("CONVERT", usd, rr.status_code)
        if rr.status_code >= 400: return {}, {}
        d = rr.json()
        return d.get("convertedRegionPrices", {}), d.get("convertedOtherRegionsPrice", {})
    for pid, (kind, _per, usd, en, ar, bp, period) in SP.PRODUCTS.items():
        if kind == "sub":
            rr = call(ps, "GET", f"{B}/subscriptions/{pid}")
            log("SUB get", pid, rr.status_code)
            if rr.status_code < 400:
                for b in rr.json().get("basePlans", []):
                    if b.get("state") != "ACTIVE":
                        r2 = call(ps, "POST", f"{B}/subscriptions/{pid}/basePlans/{b['basePlanId']}:activate", json={})
                        log("SUB activate", pid, b["basePlanId"], r2.status_code)
            else:
                FAIL.append(f"sub missing {pid}")
            continue
        rr = call(ps, "GET", f"{B}/oneTimeProducts/{pid}")
        log("OTP get", pid, rr.status_code)
        if rr.status_code == 404:
            conv, other = convert(usd)
            regional = [{"regionCode": rc_, "availability": "AVAILABLE",
                         "price": (v.get("price") if isinstance(v, dict) and "price" in v else v)}
                        for rc_, v in conv.items()]
            if not any(x["regionCode"] == "US" for x in regional):
                regional.append({"regionCode": "US", "availability": "AVAILABLE", "price": SP.money(usd)})
            for x in regional:
                if x["regionCode"] == "US": x["price"] = SP.money(usd)
            body = {"packageName": PKG, "productId": pid,
                    "listings": [{"languageCode": "en-US", "title": en, "description": SP.PDESC["en-US"]},
                                 {"languageCode": "ar", "title": ar, "description": SP.PDESC["ar-SA"]}],
                    "purchaseOptions": [{"purchaseOptionId": "buy",
                                         "buyOption": {"legacyCompatible": True},
                                         "regionalPricingAndAvailabilityConfigs": regional,
                                         "newRegionsConfig": {
                                             "usdPrice": (other or {}).get("usdPrice", SP.money(usd)),
                                             "eurPrice": (other or {}).get("eurPrice",
                                                 {"currencyCode": "EUR", "units": str(int(float(usd) * 0.92)), "nanos": 0}),
                                             "availability": "AVAILABLE"}}]}
            rr = call(ps, "POST", f"{B}/oneTimeProducts:batchUpdate", json={"requests": [{
                "oneTimeProduct": body, "updateMask": "listings,purchaseOptions",
                "regionsVersion": {"version": "2026/01"}, "allowMissing": True,
                "latencyTolerance": "PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT"}]})
            log("OTP create", pid, rr.status_code, rr.text[:1000] if rr.status_code >= 400 else "")
            if rr.status_code >= 400:
                FAIL.append(f"otp create {pid}"); continue
            rr = call(ps, "GET", f"{B}/oneTimeProducts/{pid}")
        if rr.status_code < 400:
            for o in rr.json().get("purchaseOptions", []):
                if o.get("state") != "ACTIVE":
                    r2 = call(ps, "POST", f"{B}/oneTimeProducts/{pid}/purchaseOptions:batchUpdateStates",
                              json={"requests": [{"activatePurchaseOptionRequest": {
                                  "packageName": PKG, "productId": pid,
                                  "purchaseOptionId": o["purchaseOptionId"]}}]})
                    log("OTP activate", pid, o["purchaseOptionId"], r2.status_code,
                        r2.text[:400] if r2.status_code >= 400 else "")
    seen = products_read(ps, "AFTER_PRODUCTS")
    for pid in SP.PRODUCTS:
        if seen.get(pid) != "ACTIVE":
            FAIL.append(f"product not ACTIVE {pid}={seen.get(pid)}")
    # listings + contact, commit NOT sent only
    r = call(ps, "POST", f"{B}/edits", json={})
    if r.status_code < 400:
        eid = r.json()["id"]
        put_listings_details(ps, eid)
        r = call(ps, "POST", f"{B}/edits/{eid}:commit",
                 params={"changesNotSentForReview": "true"}, json={})
        log("LISTINGS commit not-sent", r.status_code, r.text[:800] if r.status_code >= 400 else "")
        if r.status_code >= 400:
            call(ps, "DELETE", f"{B}/edits/{eid}")
            log("listings NOT persisted in prepare; send mode persists them in the send edit")
    # Data Safety
    url = ("https://raw.githubusercontent.com/RoidNet-Ai/roidnet-dashboard"
           "/main/apps/data-safety/" + SP.SLUG + ".csv")
    rr = requests.get(url, timeout=60)
    log("DATA_SAFETY csv fetch", rr.status_code, len(rr.content))
    if rr.status_code < 400:
        rows = list(csv.DictReader(io.StringIO(rr.text)))
        types = [x["Response ID (machine readable)"] for x in rows
                 if "PSL_DATA_TYPES" in x["Question ID (machine readable)"]
                 and x["Response value"].strip().lower() == "true"]
        blank = [t for t in types if not any(
            x["Question ID (machine readable)"] ==
            f"PSL_DATA_USAGE_RESPONSES:{t}:PSL_DATA_USAGE_EPHEMERAL"
            and x["Response value"].strip() for x in rows)]
        log("DATA_SAFETY selected", types, "blank_ephemeral", len(blank))
        if blank:
            FAIL.append("data safety blank ephemeral")
        else:
            rows2 = list(csv.DictReader(io.StringIO(rr.text)))
            fields = list(rows2[0].keys()) if rows2 else []
            for typ in types:
                qid = f"PSL_DATA_USAGE_RESPONSES:{typ}:DATA_USAGE_USER_CONTROL"
                cand = [x for x in rows2 if x["Question ID (machine readable)"] == qid]
                if cand and not any((x["Response value"] or "").strip() for x in cand):
                    for x in cand:
                        if x["Response ID (machine readable)"] == "PSL_DATA_USAGE_USER_CONTROL_REQUIRED":
                            x["Response value"] = "true"
            buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=fields); w.writeheader(); w.writerows(rows2)
            r = call(ps, "POST", f"{B}/dataSafety", json={"safetyLabels": buf.getvalue()})
            log("PLAY_DATA_SAFETY_POST", r.status_code, r.text[:600])
            if r.status_code != 204:
                FAIL.append(f"data safety {r.status_code}")
    else:
        FAIL.append("data safety csv fetch")
    rc_verify(create_missing=True)
    readback(ps, "AFTER_PREPARE")

def put_listings_details(ps, eid):
    for loc, t in SP.TEXTS["play"].items():
        r = call(ps, "PUT", f"{B}/edits/{eid}/listings/{loc}", json={
            "language": loc, "title": t["title"],
            "shortDescription": t["short"], "fullDescription": t["full"]})
        log("listing PUT", loc, r.status_code, r.text[:400] if r.status_code >= 400 else "")
        if r.status_code >= 400: FAIL.append(f"listing {loc}")
    r = call(ps, "GET", f"{B}/edits/{eid}/details")
    det = r.json() if r.status_code < 400 else {}
    det.update({"contactEmail": SP.EMAIL, "contactWebsite": SP.SITE,
                "contactPhone": SP.PHONE, "defaultLanguage": "en-US"})
    r = call(ps, "PUT", f"{B}/edits/{eid}/details", json=det)
    log("details PUT", r.status_code, r.text[:400] if r.status_code >= 400 else "")
    if r.status_code >= 400: FAIL.append("details")

def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n": return None
    return struct.unpack(">II", head[16:24])

def upload_images(ps, eid):
    jobs = []
    for loc, lang in (("en-US", "en"), ("ar", "ar")):
        phone = sorted(glob.glob(f"{APP_SRC}/store/screenshots/google-play/{lang}/[0-9][0-9].png"))[:8]
        tablet = sorted(glob.glob(f"{APP_SRC}/store/screenshots/ipad/{lang}/[0-9][0-9].png"))[:8]
        jobs += [
            (loc, "icon", [f"{APP_SRC}/store/icon-512.png"], True),
            (loc, "featureGraphic", [f"{APP_SRC}/store/screenshots/graphics/{lang}/feature.png"], True),
            (loc, "phoneScreenshots", phone, True),
            (loc, "sevenInchScreenshots", tablet, False),
            (loc, "tenInchScreenshots", tablet, False),
        ]
        log("IMAGE_FILES", loc, "phone", len(phone), [os.path.basename(p) for p in phone],
            "tablet", len(tablet))
        if len(phone) != 8:
            FAIL.append(f"phone screenshots {loc} count {len(phone)} != 8")
    for loc, typ, files, required in jobs:
        for f in files:
            log("IMAGE", loc, typ, os.path.basename(f), png_size(f), os.path.getsize(f))
            if not os.path.exists(f):
                if required: FAIL.append(f"missing image {f}")
        r = call(ps, "DELETE", f"{B}/edits/{eid}/listings/{loc}/{typ}")
        log("IMAGE delete", loc, typ, r.status_code)
        n = 0
        for f in files:
            if not os.path.exists(f): continue
            r = call(ps, "POST", f"{U}/edits/{eid}/listings/{loc}/{typ}?uploadType=media",
                     data=open(f, "rb").read(), headers={"Content-Type": "image/png"})
            if r.status_code < 400:
                n += 1
            else:
                log("IMAGE REJECTED", loc, typ, os.path.basename(f), r.status_code, r.text[:500])
                if required: FAIL.append(f"image {loc} {typ} {os.path.basename(f)}")
        log("IMAGE uploaded", loc, typ, f"{n}/{len(files)}")
    return not FAIL

def send(ps):
    r = call(ps, "POST", f"{B}/edits", json={})
    log("SEND edit insert", r.status_code, r.text[:500] if r.status_code >= 400 else "")
    if r.status_code >= 400:
        FAIL.append("send edit"); return
    eid = r.json()["id"]; log("SEND edit id", eid)
    rr = call(ps, "GET", f"{B}/edits/{eid}/bundles")
    codes = [str(b.get("versionCode")) for b in (rr.json().get("bundles") or [])]
    log("SEND bundles", codes)
    if CODE not in codes:
        FAIL.append(f"bundle {CODE} not uploaded; run internal first")
        call(ps, "DELETE", f"{B}/edits/{eid}"); return
    put_listings_details(ps, eid)
    if not upload_images(ps, eid):
        log("SEND aborted before production track; deleting edit")
        call(ps, "DELETE", f"{B}/edits/{eid}"); return
    notes = [{"language": loc, "text": t["notes"]} for loc, t in SP.TEXTS["play"].items()]
    for n in notes: log("RELEASE_NOTE", n["language"], len(n["text"]))
    r = call(ps, "PUT", f"{B}/edits/{eid}/tracks/production", json={
        "track": "production",
        "releases": [{"name": VNAME, "versionCodes": [CODE],
                      "status": "completed", "releaseNotes": notes}]})
    log("TRACK production PUT", r.status_code, r.text[:800] if r.status_code >= 400 else "")
    if r.status_code >= 400:
        FAIL.append("production track"); return
    r = call(ps, "POST", f"{B}/edits/{eid}:validate", json={})
    log("VALIDATE", r.status_code, r.text[:1500] if r.status_code >= 400 else "")
    if r.status_code == 400 and "status draft may be created on draft app" in r.text:
        # First release on a draft app: production release stays draft,
        # the send commit (changesNotSentForReview=false) submits it.
        r = call(ps, "PUT", f"{B}/edits/{eid}/tracks/production", json={
            "track": "production",
            "releases": [{"name": VNAME, "versionCodes": [CODE],
                          "status": "draft", "releaseNotes": notes}]})
        log("TRACK production PUT draft (draft app)", r.status_code,
            r.text[:800] if r.status_code >= 400 else "")
        if r.status_code >= 400:
            FAIL.append("production draft track"); return
        r = call(ps, "POST", f"{B}/edits/{eid}:validate", json={})
        log("VALIDATE draft", r.status_code, r.text[:1500] if r.status_code >= 400 else "")
    if r.status_code >= 400:
        FAIL.append("validate"); return
    r = call(ps, "POST", f"{B}/edits/{eid}:commit",
             params={"changesNotSentForReview": "false"}, json={})
    log("COMMIT SEND changesNotSentForReview=false", r.status_code,
        r.text[:1500] if r.status_code >= 400 else "")
    if r.status_code == 400 and "must not be set" in r.text:
        r = call(ps, "POST", f"{B}/edits/{eid}:commit", json={})
        log("COMMIT SEND plain (auto-send app)", r.status_code,
            r.text[:1500] if r.status_code >= 400 else "")
    if r.status_code >= 400:
        FAIL.append("send commit"); return
    log("SENT_COMMIT_OK edit", eid)
    readback(ps, "AFTER_SEND")
    products_read(ps, "AFTER_SEND")
    rc_verify(create_missing=False)

def main():
    log("PLAY_SEND_MODE", MODE, "package", PKG, "version", VNAME, "code", CODE)
    ps = session()
    if MODE == "audit" or MODE == "verify":
        readback(ps, "AUDIT"); products_read(ps, "AUDIT"); rc_verify()
    elif MODE == "internal":
        internal(ps)
    elif MODE == "prepare":
        prepare(ps)
    elif MODE == "images":
        r = call(ps, "POST", f"{B}/edits", json={}); eid = r.json()["id"]
        put_listings_details(ps, eid); upload_images(ps, eid)
        r = call(ps, "POST", f"{B}/edits/{eid}:commit", params={"changesNotSentForReview": "true"}, json={})
        log("IMAGES commit-not-sent", r.status_code, r.text[:800] if r.status_code >= 400 else "")
        if r.status_code == 400 and "must not be set" in r.text:
            r = call(ps, "POST", f"{B}/edits/{eid}:commit", json={})
            log("IMAGES commit plain (auto-send app)", r.status_code, r.text[:800] if r.status_code >= 400 else "")
        if r.status_code >= 400: call(ps, "DELETE", f"{B}/edits/{eid}"); FAIL.append("images commit")
        readback(ps, "AFTER_IMAGES")
    elif MODE in ("send", "final"):
        send(ps)
    else:
        log("unknown mode"); return 2
    log("PLAY_SEND_DONE", MODE, "FAILURES", FAIL)
    return 1 if FAIL else 0

if __name__ == "__main__":
    sys.exit(main())
