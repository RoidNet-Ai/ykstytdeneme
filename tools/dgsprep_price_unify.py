#!/usr/bin/env python3
"""dgsprep price unification: Apple USD base := Play USD base,
standard equalized regions. Guarded to com.roidnet.dgsprep only.
Modes: audit | apply | verify. Never submits versions. 429 = hard stop."""
import base64, datetime, json, os, sys, time, urllib.error, urllib.parse, urllib.request

PKG = "com.roidnet.dgsprep"
MODE = sys.argv[1] if len(sys.argv) > 1 else "audit"
assert MODE in ("audit", "apply", "verify"), MODE
ASC = "https://api.appstoreconnect.apple.com"
ASC_KEY_ID = os.environ.get("ASC_KEY_ID", "XNCL6YSP92")
ASC_ISSUER = os.environ.get("ASC_ISSUER_ID", "b2ce6a35-e81a-49bf-8d70-71266b8ae739")
OUT = {"mode": MODE, "package": PKG, "play": {}, "apple": {}, "revenuecat": {}, "actions": []}
EXPECTED_PLAY_USD = {"pro_monthly": 4.99, "pro_yearly": 34.99, "pro_yrdisc": 22.99,
                     "pro_lifetime": 69.99, "pro_lifetime_discount": 46.99}

def http(method, url, token=None, body=None):
    h = {}
    if token: h["Authorization"] = "Bearer " + token
    data = None
    if body is not None:
        data = json.dumps(body).encode(); h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            b = r.read()
            return r.status, (json.loads(b) if b else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        if e.code == 429:
            print("THROTTLE 429 HARD STOP", url.split("?")[0], flush=True); raise SystemExit(2)
        try: return e.code, json.loads(raw or "{}")
        except Exception: return e.code, {"raw": raw[:600]}

def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def asc_token():
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    pem = os.environ["ASC_KEY_P8"].strip()
    if "BEGIN" not in pem:
        try: pem = base64.b64decode(pem).decode()
        except Exception: pem = "-----BEGIN PRIVATE KEY-----\n" + pem + "\n-----END PRIVATE KEY-----"
    key = serialization.load_pem_private_key(pem.encode(), None)
    now = int(time.time())
    head = b64u(json.dumps({"alg": "ES256", "kid": ASC_KEY_ID, "typ": "JWT"}).encode())
    pay = b64u(json.dumps({"iss": ASC_ISSUER, "iat": now, "exp": now + 1200, "aud": "appstoreconnect-v1"}).encode())
    der = key.sign(f"{head}.{pay}".encode(), ec.ECDSA(hashes.SHA256()))
    r, s = utils.decode_dss_signature(der)
    return f"{head}.{pay}.{b64u(r.to_bytes(32,'big') + s.to_bytes(32,'big'))}"

def play_token():
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request as GReq
    raw = os.environ.get("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON") or os.environ.get("FIREBASE_SA_JSON")
    creds = service_account.Credentials.from_service_account_info(
        json.loads(raw), scopes=["https://www.googleapis.com/auth/androidpublisher"])
    creds.refresh(GReq()); return creds.token

def val(p): return round(float(p.get("units") or 0) + (p.get("nanos") or 0) / 1e9, 6) if p else None
def key_of(pid):
    p = (pid or "").lower()
    return p[len(PKG)+1:] if p.startswith(PKG+".") else p

# ---------------------------------------------------------------- Play
PLAY = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/" + PKG
def play_read(pt):
    rec = {"products": [], "tracks": []}
    st, edit = http("POST", PLAY + "/edits", pt, {})
    rec["edit_insert"] = st
    if st == 200:
        eid = edit["id"]
        try:
            st, d = http("GET", f"{PLAY}/edits/{eid}/tracks", pt)
            for t in d.get("tracks") or []:
                for rel in t.get("releases") or []:
                    rec["tracks"].append({"track": t.get("track"), "name": rel.get("name"),
                        "status": rel.get("status"), "versionCodes": rel.get("versionCodes"),
                        "userFraction": rel.get("userFraction")})
            st, d = http("GET", f"{PLAY}/edits/{eid}/details", pt)
            rec["details"] = {"defaultLanguage": d.get("defaultLanguage"), "contactEmail": d.get("contactEmail")}
        finally:
            st, _ = http("DELETE", f"{PLAY}/edits/{eid}", pt)
            rec["read_edit_deleted"] = st
    for kind in ("subscriptions", "oneTimeProducts"):
        url = f"{PLAY}/{kind}?pageSize=100"
        while url:
            st, d = http("GET", url, pt)
            if st != 200:
                rec[kind + "_http"] = st; break
            items = d.get(kind) or []
            for it in items:
                pid = it.get("productId"); usd = None; plans = []
                if kind == "subscriptions":
                    for bp in it.get("basePlans") or []:
                        us = next((c for c in bp.get("regionalConfigs") or [] if c.get("regionCode") == "US"), None)
                        offers = []
                        for off in bp.get("offers") or []:
                            oph = []
                            for ph in off.get("phases") or []:
                                ous = next((c for c in ph.get("regionalConfigs") or [] if c.get("regionCode") == "US"), None)
                                oph.append({"price_usd": val((ous or {}).get("price")), "duration": ph.get("duration"),
                                            "recurrenceCount": ph.get("recurrenceCount")})
                            offers.append({"offerId": off.get("offerId"), "state": off.get("state"), "phases": oph})
                        plans.append({"basePlanId": bp.get("basePlanId"), "state": bp.get("state"),
                                      "billingPeriod": (bp.get("autoRenewingBasePlanType") or {}).get("billingPeriod"),
                                      "us_usd": val((us or {}).get("price")),
                                      "regions": len(bp.get("regionalConfigs") or []), "offers": offers})
                        if usd is None: usd = val((us or {}).get("price"))
                else:
                    for po in it.get("purchaseOptions") or []:
                        us = next((c for c in po.get("regionalPricingAndAvailabilityConfigs") or [] if c.get("regionCode") == "US"), None)
                        plans.append({"purchaseOptionId": po.get("purchaseOptionId"), "state": po.get("state"),
                                      "us_usd": val((us or {}).get("price")),
                                      "regions": len(po.get("regionalPricingAndAvailabilityConfigs") or [])})
                        if usd is None: usd = val((us or {}).get("price"))
                rec["products"].append({"id": pid, "kind": "sub" if kind == "subscriptions" else "one_time",
                                        "key": key_of(pid), "usd": usd, "plans": plans})
            tok = d.get("nextPageToken")
            url = f"{PLAY}/{kind}?pageSize=100&pageToken={urllib.parse.quote(tok)}" if tok else None
    return rec

# ---------------------------------------------------------------- Apple
def asc_all(at, path):
    out, inc, url = [], [], ASC + path
    while url:
        st, d = http("GET", url, at)
        if st >= 400: return out, inc, st
        out += d.get("data") or []; inc += d.get("included") or []
        url = (d.get("links") or {}).get("next")
    return out, inc, 200

def terr_of(row, inc):
    t = ((((row.get("relationships") or {}).get("territory") or {}).get("data") or {}).get("id"))
    if t: return t
    ppid = ((((row.get("relationships") or {}).get("subscriptionPricePoint")
              or (row.get("relationships") or {}).get("inAppPurchasePricePoint") or {}).get("data") or {}).get("id"))
    for i in inc:
        if i["id"] == ppid: return (i.get("attributes") or {}).get("territory")
    return None

def apple_sub_state(at, sub):
    sid = sub["id"]; a = sub.get("attributes") or {}
    rows, inc, st = asc_all(at, f"/v1/subscriptions/{sid}/prices?include=subscriptionPricePoint,territory&limit=200")
    points = {i["id"]: i.get("attributes") or {} for i in inc if i.get("type") == "subscriptionPricePoints"}
    today = datetime.date.today().isoformat()
    cur, future = {}, {}
    for row in rows:
        ppid = ((((row.get("relationships") or {}).get("subscriptionPricePoint") or {}).get("data") or {}).get("id"))
        t = terr_of(row, inc)
        if not (t and ppid): continue
        sd = (row.get("attributes") or {}).get("startDate")
        entry = {"row_id": row.get("id"), "ppid": ppid, "price": (points.get(ppid) or {}).get("customerPrice"),
                 "currency": (points.get(ppid) or {}).get("currency"), "startDate": sd,
                 "preserved": (row.get("attributes") or {}).get("preserved")}
        if sd and sd > today:
            if t not in future or sd < (future[t].get("startDate") or "9999"): future[t] = entry
        elif not sd or sd <= today:
            if t not in cur or (sd or "") > (cur[t].get("startDate") or ""): cur[t] = entry
    return {"id": a.get("productId"), "kind": "sub", "key": key_of(a.get("productId") or ""),
            "asc_id": sid, "state": a.get("state"), "period": a.get("subscriptionPeriod"),
            "usd_current": float(cur["USA"]["price"]) if cur.get("USA") else None,
            "usd_future": float(future["USA"]["price"]) if future.get("USA") else None,
            "usd_future_start": (future.get("USA") or {}).get("startDate"),
            "territories_current": len(cur), "territories_future": len(future),
            "tur_current": (cur.get("TUR") or {}).get("price"), "tur_future": (future.get("TUR") or {}).get("price"),
            "tur_future_start": (future.get("TUR") or {}).get("startDate"),
            "future_start_dates": sorted({e.get("startDate") for e in future.values() if e.get("startDate")}),
            "future_missing_territories": sorted(set(cur) - set(future)),
            "_cur": cur, "_future": future}

def apple_iap_state(at, iap):
    iid = iap["id"]; a = iap.get("attributes") or {}
    rec = {"id": a.get("productId"), "kind": "iap", "key": key_of(a.get("productId") or ""),
           "asc_id": iid, "state": a.get("state"), "type": a.get("inAppPurchaseType")}
    st, d = http("GET", f"{ASC}/v2/inAppPurchases/{iid}/iapPriceSchedule?include=manualPrices,baseTerritory", at)
    if st >= 400 or not d.get("data"):
        rec["schedule_http"] = st; rec["usd_current"] = None; return rec
    sched = d["data"]
    rec["base_territory"] = ((((sched.get("relationships") or {}).get("baseTerritory") or {}).get("data") or {}).get("id"))
    for label in ("manualPrices", "automaticPrices"):
        rows, inc, st = asc_all(at, f"/v1/inAppPurchasePriceSchedules/{sched['id']}/{label}?include=inAppPurchasePricePoint,territory&limit=200")
        points = {i["id"]: i.get("attributes") or {} for i in inc if i.get("type") == "inAppPurchasePricePoints"}
        cur = {}
        for row in rows:
            if (row.get("attributes") or {}).get("startDate"): continue
            ppid = ((((row.get("relationships") or {}).get("inAppPurchasePricePoint") or {}).get("data") or {}).get("id"))
            t = terr_of(row, inc)
            if t and ppid: cur[t] = {"ppid": ppid, "price": (points.get(ppid) or {}).get("customerPrice")}
        rec[label + "_rows"] = len(rows)
        rec[label + "_territories"] = len(cur)
        rec[label + "_usa"] = (cur.get("USA") or {}).get("price")
        rec[label + "_tur"] = (cur.get("TUR") or {}).get("price")
        if label == "manualPrices": rec["_manual"] = cur
    usa = rec.get("manualPrices_usa") or rec.get("automaticPrices_usa")
    rec["usd_current"] = float(usa) if usa else None
    rec["usd_future"] = None
    return rec

def apple_read(at):
    st, d = http("GET", ASC + "/v1/apps?filter[bundleId]=" + PKG, at)
    assert st == 200 and d.get("data"), (st, d)
    app = d["data"][0]; aid = app["id"]
    rec = {"app_id": aid, "name": (app.get("attributes") or {}).get("name"),
           "bundleId": (app.get("attributes") or {}).get("bundleId"), "versions": [], "products": []}
    vers, vinc, st = asc_all(at, f"/v1/apps/{aid}/appStoreVersions?limit=50&include=build")
    builds = {i["id"]: i.get("attributes") or {} for i in vinc if i.get("type") == "builds"}
    for v in vers:
        a = v.get("attributes") or {}
        bid = ((((v.get("relationships") or {}).get("build") or {}).get("data") or {}).get("id"))
        rec["versions"].append({"id": v["id"], "versionString": a.get("versionString"),
            "appStoreState": a.get("appStoreState"), "appVersionState": a.get("appVersionState"),
            "releaseType": a.get("releaseType"), "platform": a.get("platform"),
            "createdDate": a.get("createdDate"), "build": (builds.get(bid) or {}).get("version")})
    # availability / territories
    st, d = http("GET", f"{ASC}/v1/apps/{aid}/appAvailabilityV2", at)
    if st < 400 and d.get("data"):
        av_id = d["data"]["id"]
        tas, _, tst = asc_all(at, f"/v2/appAvailabilities/{av_id}/territoryAvailabilities?limit=200")
        if tst >= 400:
            tas, _, tst = asc_all(at, f"/v1/appAvailabilities/{av_id}/territoryAvailabilities?limit=200")
        avail = [i for i in tas if (i.get("attributes") or {}).get("available")]
        rec["availability"] = {"id": av_id, "territory_rows": len(tas), "available_count": len(avail),
            "territories_http": tst,
            "available_in_new_territories": (d["data"].get("attributes") or {}).get("availableInNewTerritories")}
    else:
        rec["availability_probe"] = [["appAvailabilityV2", st]]
    groups, _, st = asc_all(at, f"/v1/apps/{aid}/subscriptionGroups?limit=50")
    for g in groups:
        subs, _, st = asc_all(at, f"/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50")
        for s in subs: rec["products"].append(apple_sub_state(at, s))
    iaps, _, st = asc_all(at, f"/v1/apps/{aid}/inAppPurchasesV2?limit=50")
    for x in iaps: rec["products"].append(apple_iap_state(at, x))
    return rec

# ---------------------------------------------------------------- apply
def apply_apple(at, play_products, apple_products):
    targets = {}
    for p in play_products:
        if p.get("usd") is not None: targets.setdefault(p["key"], p["usd"])
    # Guard: Play must still carry exactly Muhammad-approved USD bases.
    for k, v in EXPECTED_PLAY_USD.items():
        got = targets.get(k)
        assert got is not None and abs(got - v) < 0.001, f"Play {k}={got} != approved {v}; abort, no Apple change"
    targets = dict(EXPECTED_PLAY_USD)
    start = (datetime.date.today() + datetime.timedelta(days=3)).isoformat()
    for prod in apple_products:
        tgt = targets.get(prod["key"])
        act = {"id": prod["id"], "kind": prod["kind"], "key": prod["key"],
               "before_usd_current": prod.get("usd_current"), "before_usd_future": prod.get("usd_future"),
               "target_usd": tgt}
        if tgt is None:
            act["result"] = "no Play counterpart, untouched"; OUT["actions"].append(act); continue
        effective = prod.get("usd_future") if prod.get("usd_future") is not None else prod.get("usd_current")
        if effective is not None and abs(effective - tgt) < 0.001 and prod["kind"] == "iap":
            act["result"] = "already equal"; OUT["actions"].append(act); continue
        if prod["kind"] == "sub":
            sid = prod["asc_id"]
            pts, _, st = asc_all(at, f"/v1/subscriptions/{sid}/pricePoints?filter[territory]=USA&limit=200")
            point = next((x for x in pts if abs(float((x.get("attributes") or {}).get("customerPrice") or -1) - tgt) < 0.001), None)
            if not point:
                act["result"] = f"USA price point {tgt} not found http={st} points={len(pts)}"
                OUT["actions"].append(act); continue
            eq, _, st = asc_all(at, f"/v1/subscriptionPricePoints/{point['id']}/equalizations?limit=200&include=territory")
            target = {"USA": point["id"]}
            for e in eq:
                t = (e.get("attributes") or {}).get("territory") or terr_of(e, [])
                if not t:
                    try:
                        pad = "=" * (-len(e["id"]) % 4)
                        t = json.loads(base64.urlsafe_b64decode(e["id"] + pad)).get("t")
                    except Exception: t = None
                if t: target[t] = e["id"]
            cur, future = prod.get("_cur") or {}, prod.get("_future") or {}
            diffs = [t for t, pp in target.items()
                     if (future.get(t) or {}).get("ppid") != pp and (t in cur or t == "USA")
                     and not (t not in future and (cur.get(t) or {}).get("ppid") == pp)]
            act["equalized_territories"] = len(target); act["diff_territories"] = len(diffs); act["startDate"] = start
            ok, fails = 0, []; deleted = []
            for t in diffs:
                ex = future.get(t)
                if ex and ex.get("row_id") and ex.get("ppid") != target[t]:
                    dst, dd = http("DELETE", f"{ASC}/v1/subscriptionPrices/{ex['row_id']}", at)
                    deleted.append([t, dst, ex.get("startDate"), ex.get("price")])
                    time.sleep(0.3)
                st, d = http("POST", f"{ASC}/v1/subscriptionPrices", at, {"data": {
                    "type": "subscriptionPrices",
                    "attributes": {"preserveCurrentPrice": False, "startDate": start},
                    "relationships": {"subscription": {"data": {"type": "subscriptions", "id": sid}},
                                      "subscriptionPricePoint": {"data": {"type": "subscriptionPricePoints", "id": target[t]}},
                                      "territory": {"data": {"type": "territories", "id": t}}}}})
                if st < 300: ok += 1
                else:
                    fails.append(f"{t} {st} {json.dumps(d)[:450]}")
                    if ok == 0: break  # first-post failure (e.g. state) — do not hammer 175 territories
                time.sleep(0.3)
            act["deleted_future"] = deleted; act["posted_ok"] = ok; act["posted_total"] = len(diffs); act["fails"] = fails[:5]
            act["result"] = "scheduled" if ok == len(diffs) else "partial/failed"
        else:
            if effective is not None and abs(effective - tgt) < 0.001:
                act["result"] = "already equal"; OUT["actions"].append(act); continue
            iid = prod["asc_id"]
            pts, _, st = asc_all(at, f"/v2/inAppPurchases/{iid}/pricePoints?filter[territory]=USA&limit=200")
            point = next((x for x in pts if abs(float((x.get("attributes") or {}).get("customerPrice") or -1) - tgt) < 0.001), None)
            if not point:
                act["result"] = f"USA IAP price point {tgt} not found http={st} points={len(pts)}"
                OUT["actions"].append(act); continue
            st, d = http("POST", f"{ASC}/v1/inAppPurchasePriceSchedules", at, {"data": {
                "type": "inAppPurchasePriceSchedules",
                "relationships": {"inAppPurchase": {"data": {"type": "inAppPurchases", "id": iid}},
                                  "baseTerritory": {"data": {"type": "territories", "id": "USA"}},
                                  "manualPrices": {"data": [{"type": "inAppPurchasePrices", "id": "${newprice}"}]}}},
                "included": [{"type": "inAppPurchasePrices", "id": "${newprice}",
                              "attributes": {"startDate": None},
                              "relationships": {"inAppPurchasePricePoint": {"data": {
                                  "type": "inAppPurchasePricePoints", "id": point["id"]}}}}]})
            act["post_status"] = st
            act["result"] = "schedule posted" if st < 300 else f"failed {json.dumps(d)[:300]}"
        OUT["actions"].append(act)

# ---------------------------------------------------------------- RC
def rc_read():
    key = os.environ.get("REVENUECAT_DEV_KEY", "").strip()
    if not key: return {"error": "no REVENUECAT_DEV_KEY in env"}
    st, d = http("GET", "https://api.revenuecat.com/v2/projects?limit=100", key)
    rec = {"projects_http": st, "projects_count": len(d.get("items") or []), "matches": []}
    rec["scanned_projects"] = 0
    for p in d.get("items") or []:
        name = p.get("name") or ""
        st2, d2 = http("GET", f"https://api.revenuecat.com/v2/projects/{p['id']}/apps?limit=50", key)
        rec["scanned_projects"] += 1
        apps = d2.get("items") or []
        exact = [a for a in apps if (a.get("app_store") or {}).get("bundle_id") == PKG
                 or (a.get("play_store") or {}).get("package_name") == PKG]
        if not exact: continue
        m = {"project_id": p.get("id"), "project_name": name, "apps": [], "products": [],
             "entitlements": [], "offerings": []}
        for a in apps:
            m["apps"].append({"id": a.get("id"), "name": a.get("name"), "type": a.get("type"),
                "bundle_id": (a.get("app_store") or {}).get("bundle_id"),
                "package_name": (a.get("play_store") or {}).get("package_name")})
        for coll in ("products", "entitlements", "offerings"):
            st3, d3 = http("GET", f"https://api.revenuecat.com/v2/projects/{p['id']}/{coll}?limit=100", key)
            items = d3.get("items") or []
            m[coll + "_http"] = st3; m[coll + "_count"] = len(items)
            m[coll] = sorted(str(x.get("id") or x.get("lookup_key") or x.get("display_name")) for x in items)
        rec["matches"].append(m)
    return rec

def strip_private(obj):
    if isinstance(obj, dict): return {k: strip_private(v) for k, v in obj.items() if not k.startswith("_")}
    if isinstance(obj, list): return [strip_private(x) for x in obj]
    return obj

pt = play_token(); OUT["play"] = play_read(pt)
at = asc_token(); OUT["apple"] = apple_read(at)
OUT["revenuecat"] = rc_read()
print("BEFORE play_products", [(p["id"], p["usd"]) for p in OUT["play"]["products"]], flush=True)
print("BEFORE apple_products", [(p["id"], p.get("usd_current"), p.get("usd_future")) for p in OUT["apple"]["products"]], flush=True)
if MODE == "apply":
    apply_apple(at, OUT["play"]["products"], OUT["apple"]["products"])
    time.sleep(2)
    OUT["apple_after"] = apple_read(asc_token())
    OUT["play_after"] = play_read(play_token())
    OUT["revenuecat_after"] = rc_read()
    print("AFTER apple_products", [(p["id"], p.get("usd_current"), p.get("usd_future"), p.get("usd_future_start")) for p in OUT["apple_after"]["products"]], flush=True)
with open("dgsprep-price-unify.json", "w") as f:
    json.dump(strip_private(OUT), f, ensure_ascii=False, indent=1)
print("RESULT_JSON_BEGIN")
print(json.dumps(strip_private(OUT), ensure_ascii=False))
print("RESULT_JSON_END")
print("DONE", MODE)

