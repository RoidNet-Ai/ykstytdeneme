#!/usr/bin/env python3
"""Unify regional prices on stores' standard conversion (Muhammad 2026-12-30).

Worked com.roidnet.* apps only (.github/factory_apps.json), external/client
excluded before any touch. USD base price of every product is preserved
exactly; only regional prices are reset:
- Google Play: pricing:convertRegionPrices from the current US price,
  applied to existing regions only (availability untouched), batchUpdate.
- Apple subscriptions: re-post the current USA price point (no territory)
  so Apple re-equalizes all available territories to its standard prices.
- Apple IAPs: new price schedule, baseTerritory USA, manual price = current
  USA price point only, so Apple equalizes the rest.
Modes: audit (read-only diff vs standard), apply (write + read-back),
verify (read-only, same as audit). On HTTP 429 a provider is stopped for
the rest of the run (hard stop, no retry). Secrets from CI env, never printed.
"""
import argparse, base64, copy, datetime, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

EXCLUDE = {"com.roidnet.ai.math.solver.tutor.camera.exercise","com.roidnet.currency.syria.usd",
 "com.roidnet.godoctory","com.roidnet.hemma.challenge","com.roidnet.mental.math.battle",
 "com.roidnet.percentagediscount.calculator","com.roidnet.virtualsim.tempnumber.american",
 "com.roidnet.wassel.delivery.order","com.roidnet.wassel.delivery.order.admin"}
ASC_KEY_ID = os.environ.get("ASC_KEY_ID", "XNCL6YSP92")
ASC_ISSUER = os.environ.get("ASC_ISSUER_ID", "b2ce6a35-e81a-49bf-8d70-71266b8ae739")
STOPPED = set(); CALLS = {}

def http(method, url, token=None, body=None):
    host = urllib.parse.urlparse(url).netloc
    if host in STOPPED: return 429, {"stopped": True}
    CALLS[host] = CALLS.get(host, 0) + 1
    h = {"Content-Type": "application/json"}
    if token: h["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                 method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            b = r.read().decode("utf-8", "replace")
            return r.status, (json.loads(b) if b else {})
    except urllib.error.HTTPError as e:
        if e.code == 429:
            STOPPED.add(host); print(f"THROTTLE 429 {host}: provider stopped", flush=True)
        raw = e.read().decode("utf-8", "replace")
        try: return e.code, json.loads(raw)
        except Exception: return e.code, {"raw": raw[:400]}
    except Exception as e:
        return 0, {"error": type(e).__name__}

def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
_TOK = [None, 0]
def fresh_tok():
    if not _TOK[0] or time.time() > _TOK[1] - 120:
        _TOK[0] = asc_token(); _TOK[1] = time.time() + 1200
    return _TOK[0]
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
    raw = ""
    for n in ("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON", "FIREBASE_SA_JSON", "PLAY_SA_JSON"):
        if os.environ.get(n, "").strip(): raw = os.environ[n]; break
    if not raw: return None
    creds = service_account.Credentials.from_service_account_info(
        json.loads(raw), scopes=["https://www.googleapis.com/auth/androidpublisher"])
    creds.refresh(GReq()); return creds.token

def val(p): return round(float(p.get("units") or 0) + (p.get("nanos") or 0) / 1e9, 6) if p else None
def money(usd):
    u = int(usd); n = int(round((usd - u) * 1e9))
    if n >= 1000000000: u, n = u + 1, n - 1000000000
    m = {"currencyCode": "USD", "units": str(u)}
    if n: m["nanos"] = n
    return m
def same_price(a, b):
    return a and b and a.get("currencyCode") == b.get("currencyCode") and abs(val(a) - val(b)) < 0.000001

# ---------------------------------------------------------------- Play
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
CONV = {}
def convert(ptok, pkg, usd):
    if usd in CONV: return CONV[usd]
    st, d = http("POST", f"{PB}/{pkg}/pricing:convertRegionPrices", ptok, {"price": money(usd)})
    if st != 200: return None
    CONV[usd] = d; return d

def play_list(ptok, pkg, kind):
    out, url = [], f"{PB}/{pkg}/{kind}?pageSize=100"
    while url:
        st, d = http("GET", url, ptok)
        if st == 404: return [], 404
        if st != 200: return out, st
        out += d.get("subscriptions" if kind == "subscriptions" else "oneTimeProducts") or []
        tok = d.get("nextPageToken")
        url = f"{PB}/{pkg}/{kind}?pageSize=100&pageToken={urllib.parse.quote(tok)}" if tok else None
    return out, 200

def play_app(ptok, slug, pkg, apply):
    rec = {"slug": slug, "package": pkg, "products": [], "changed": 0, "diff_regions": 0, "failures": []}
    subs, s1 = play_list(ptok, pkg, "subscriptions")
    otps, s2 = play_list(ptok, pkg, "oneTimeProducts")
    rec["http"] = [s1, s2]
    if s1 == 404 and s2 == 404: rec["status"] = "no_record"; return rec
    if 429 in (s1, s2): rec["status"] = "throttled"; return rec
    sub_reqs, otp_reqs = [], []
    for sub in subs:
        pid = sub.get("productId"); nd = copy.deepcopy(sub); diffs = 0; usd = None; try_before = try_after = None; conv_rv = None
        for bp in nd.get("basePlans") or []:
            cfgs = bp.get("regionalConfigs") or []
            us = next((c for c in cfgs if c.get("regionCode") == "US"), None)
            if not us or not us.get("price"): continue
            usd = val(us["price"]); conv = convert(ptok, pkg, usd)
            if not conv: rec["failures"].append(f"convert {pid} {usd}"); continue
            conv_rv = conv.get("regionVersion") or conv_rv
            converted = conv.get("convertedRegionPrices") or {}
            for cfg in cfgs:
                rc = cfg["regionCode"]
                if rc == "TR": try_before = val(cfg.get("price"))
                target = money(usd) if rc == "US" else (converted.get(rc) or {}).get("price")
                if target and not same_price(cfg.get("price"), target):
                    diffs += 1
                    if rc == "TR": try_after = val(target)
                    cfg["price"] = target
                elif rc == "TR": try_after = try_before
            other = conv.get("convertedOtherRegionsPrice") or {}
            if bp.get("otherRegionsConfig") is not None:
                for k in ("usdPrice", "eurPrice"):
                    if other.get(k) and not same_price(bp["otherRegionsConfig"].get(k), other[k]):
                        diffs += 1; bp["otherRegionsConfig"][k] = other[k]
            bp.pop("state", None)
        rec["products"].append({"id": pid, "kind": "sub", "usd": usd, "diff_regions": diffs,
                                "try_before": try_before, "try_standard": try_after})
        rec["diff_regions"] += diffs
        if apply and diffs:
            rv = conv_rv or sub.get("regionsVersion")
            sub_reqs.append({"subscription": nd, "updateMask": "basePlans",
                             "regionsVersion": rv, "latencyTolerance": "PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT"})
    for p in otps:
        pid = p.get("productId"); nd = copy.deepcopy(p); diffs = 0; usd = None; try_before = try_after = None
        for po in nd.get("purchaseOptions") or []:
            cfgs = po.get("regionalPricingAndAvailabilityConfigs") or []
            us = next((c for c in cfgs if c.get("regionCode") == "US"), None)
            if not us or not us.get("price"): continue
            usd = val(us["price"]); conv = convert(ptok, pkg, usd)
            if not conv: rec["failures"].append(f"convert {pid} {usd}"); continue
            converted = conv.get("convertedRegionPrices") or {}
            for cfg in cfgs:
                rc = cfg["regionCode"]
                if rc == "TR": try_before = val(cfg.get("price"))
                target = money(usd) if rc == "US" else (converted.get(rc) or {}).get("price")
                if target and not same_price(cfg.get("price"), target):
                    diffs += 1
                    if rc == "TR": try_after = val(target)
                    cfg["price"] = target
                elif rc == "TR": try_after = try_before
            other = conv.get("convertedOtherRegionsPrice") or {}
            if po.get("newRegionsConfig") is not None:
                for k in ("usdPrice", "eurPrice"):
                    if other.get(k) and not same_price(po["newRegionsConfig"].get(k), other[k]):
                        diffs += 1; po["newRegionsConfig"][k] = other[k]
            po.pop("state", None)
        rec["products"].append({"id": pid, "kind": "one_time", "usd": usd, "diff_regions": diffs,
                                "try_before": try_before, "try_standard": try_after})
        rec["diff_regions"] += diffs
        if apply and diffs:
            otp_reqs.append({"oneTimeProduct": nd, "updateMask": "purchaseOptions",
                             "regionsVersion": p.get("regionsVersion"), "allowMissing": False,
                             "latencyTolerance": "PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT"})
    if apply and sub_reqs:
        for i in range(0, len(sub_reqs), 20):
            st, d = http("POST", f"{PB}/{pkg}/subscriptions:batchUpdate", ptok, {"requests": sub_reqs[i:i+20]})
            rec.setdefault("batch", []).append(["subs", st, len(sub_reqs[i:i+20])])
            if st == 200: rec["changed"] += len(sub_reqs[i:i+20])
            else: rec["failures"].append(f"subs batch {st} {json.dumps(d)[:300]}")
    if apply and otp_reqs:
        for i in range(0, len(otp_reqs), 20):
            st, d = http("POST", f"{PB}/{pkg}/oneTimeProducts:batchUpdate", ptok, {"requests": otp_reqs[i:i+20]})
            rec.setdefault("batch", []).append(["otp", st, len(otp_reqs[i:i+20])])
            if st == 200: rec["changed"] += len(otp_reqs[i:i+20])
            else: rec["failures"].append(f"otp batch {st} {json.dumps(d)[:300]}")
    if apply and rec["changed"]:
        rb = play_app(ptok, slug, pkg, False)
        rec["readback_diff_regions"] = rb["diff_regions"]
        rec["readback_products"] = rb["products"]
    rec["status"] = "ok"
    return rec

# ---------------------------------------------------------------- Apple
ASC = "https://api.appstoreconnect.apple.com"
def asc_all(tok, path):
    out, inc, url = [], [], ASC + path
    while url:
        st, d = http("GET", url, tok)
        if st >= 400 or not isinstance(d, dict): return out, inc, st
        out += d.get("data") or []; inc += d.get("included") or []
        url = (d.get("links") or {}).get("next")
    return out, inc, 200

def terr_of(row, inc):
    rel = row.get("relationships") or {}
    t = ((rel.get("territory") or {}).get("data") or {}).get("id")
    if t: return t
    ppid = ((rel.get("subscriptionPricePoint") or rel.get("inAppPurchasePricePoint") or {}).get("data") or {}).get("id")
    for i in inc:
        if i["id"] == ppid: return (i.get("attributes") or {}).get("territory")
    return None

def apple_sub(tok, sub, apply):
    tok = fresh_tok()
    sid, pid = sub["id"], (sub.get("attributes") or {}).get("productId")
    rec = {"id": pid, "kind": "sub", "asc_id": sid, "state": (sub.get("attributes") or {}).get("state")}
    rows, inc, st = asc_all(tok, f"/v1/subscriptions/{sid}/prices?include=subscriptionPricePoint,territory&limit=200")
    if st >= 400: rec["failure"] = f"prices {st}"; return rec
    points = {i["id"]: i.get("attributes") or {} for i in inc if i.get("type") == "subscriptionPricePoints"}
    cur = {}; future = {}
    today = datetime.date.today().isoformat()
    for row in rows:
        ppid = (((row.get("relationships") or {}).get("subscriptionPricePoint") or {}).get("data") or {}).get("id")
        t = terr_of(row, inc)
        if not (t and ppid): continue
        sd = (row.get("attributes") or {}).get("startDate")
        if sd and sd > today: future[t] = ppid
        elif not sd or sd <= today: cur[t] = ppid
    rec["price_rows"] = len(rows); rec["territories"] = len(cur)
    usa_ppid = cur.get("USA")
    if not usa_ppid:
        rec["failure"] = "no USA price"; return rec
    rec["usd"] = float(points.get(usa_ppid, {}).get("customerPrice") or 0) or None
    eq, _, st = asc_all(tok, f"/v1/subscriptionPricePoints/{usa_ppid}/equalizations?limit=200&include=territory")
    if st >= 400: rec["failure"] = f"equalizations {st}"; return rec
    target = {"USA": usa_ppid}
    eq_attrs = {}
    for e in eq:
        t = (e.get("attributes") or {}).get("territory") or terr_of(e, [])
        if not t:
            try:
                pad = "=" * (-len(e["id"]) % 4)
                t = json.loads(base64.urlsafe_b64decode(e["id"] + pad)).get("t")
            except Exception: t = None
        if t: target[t] = e["id"]; eq_attrs[t] = e.get("attributes") or {}
    diffs = [t for t, pp in target.items() if t in cur and cur[t] != pp and future.get(t) != pp]
    rec["scheduled_standard"] = sum(1 for t, pp in target.items() if t in cur and cur[t] != pp and future.get(t) == pp)
    rec["diff_territories"] = len(diffs)
    rec["try_before"] = (points.get(cur.get("TUR"), {}) or {}).get("customerPrice")
    rec["try_standard"] = (eq_attrs.get("TUR") or {}).get("customerPrice") or rec["try_before"]
    if apply and diffs:
        # Post equalized point per differing territory only (approved subs
        # reject initial-price recreation; per-territory is fleet-proven).
        ok = 0; fails = []
        for t in diffs:
            start = (datetime.date.today() + datetime.timedelta(days=3)).isoformat()
            st, d = http("POST", f"{ASC}/v1/subscriptionPrices", tok, {"data": {
                "type": "subscriptionPrices", "attributes": {"preserveCurrentPrice": False, "startDate": start},
                "relationships": {"subscription": {"data": {"type": "subscriptions", "id": sid}},
                                  "subscriptionPricePoint": {"data": {"type": "subscriptionPricePoints", "id": target[t]}},
                                  "territory": {"data": {"type": "territories", "id": t}}}}})
            if st < 300: ok += 1
            else: fails.append(f"{t} {st} {json.dumps(d)[:200]}")
            if "api.appstoreconnect.apple.com" in STOPPED: break
            time.sleep(0.35)
        rec["post_ok"] = ok; rec["post_total"] = len(diffs)
        if fails: rec["failure"] = "; ".join(fails[:3])
        if ok:
            rec["changed"] = True
            time.sleep(1)
            rb = apple_sub(tok, sub, False)
            rec["readback_diff_territories"] = rb.get("diff_territories")
            rec["readback_try"] = rb.get("try_before")
    return rec

def apple_iap(tok, iap, apply):
    tok = fresh_tok()
    iid, pid = iap["id"], (iap.get("attributes") or {}).get("productId")
    rec = {"id": pid, "kind": "iap", "asc_id": iid, "state": (iap.get("attributes") or {}).get("state")}
    st, d = http("GET", f"{ASC}/v2/inAppPurchases/{iid}/iapPriceSchedule?include=manualPrices,baseTerritory", tok)
    if st >= 400 or not d.get("data"):
        rec["failure"] = f"schedule {st}"; return rec
    sched = d["data"]; inc = d.get("included") or []
    base_t = (((sched.get("relationships") or {}).get("baseTerritory") or {}).get("data") or {}).get("id")
    manual_ids = [x["id"] for x in (((sched.get("relationships") or {}).get("manualPrices") or {}).get("data") or [])]
    rows, rinc, st = asc_all(tok, f"/v1/inAppPurchasePriceSchedules/{sched['id']}/manualPrices?include=inAppPurchasePricePoint,territory&limit=200")
    if st >= 400: rec["failure"] = f"manualPrices {st}"; return rec
    points = {i["id"]: i.get("attributes") or {} for i in rinc if i.get("type") == "inAppPurchasePricePoints"}
    cur = {}
    for row in rows:
        if (row.get("attributes") or {}).get("startDate"): continue
        ppid = (((row.get("relationships") or {}).get("inAppPurchasePricePoint") or {}).get("data") or {}).get("id")
        t = terr_of(row, rinc)
        if t and ppid: cur[t] = ppid
    rec["manual_rows"] = len(rows); rec["base_territory"] = base_t
    usa_ppid = cur.get("USA")
    if not usa_ppid:
        rec["failure"] = f"no USA manual price base={base_t} manual_rows={len(rows)} territories={sorted(cur)[:10]} points={[(points.get(v) or {}).get('customerPrice') for v in list(cur.values())[:5]]}"
        # Automatic prices may carry the standard equalization already:
        arows, ainc, ast = asc_all(tok, f"/v1/inAppPurchasePriceSchedules/{sched['id']}/automaticPrices?include=inAppPurchasePricePoint,territory&limit=200")
        rec["automatic_status"] = ast; rec["automatic_rows"] = len(arows)
        apoints = {i["id"]: i.get("attributes") or {} for i in ainc if i.get("type") == "inAppPurchasePricePoints"}
        for row in arows:
            ppid = (((row.get("relationships") or {}).get("inAppPurchasePricePoint") or {}).get("data") or {}).get("id")
            t = terr_of(row, ainc)
            if t in ("USA", "TUR"):
                rec[f"automatic_{t.lower()}"] = (apoints.get(ppid) or {}).get("customerPrice")
        rec["failure"] += f" automatic_status={rec.get('automatic_status')} automatic_rows={rec.get('automatic_rows')} auto_usa={rec.get('automatic_usa')} auto_tur={rec.get('automatic_tur')}"
        rec["usd"] = float(rec["automatic_usa"]) if rec.get("automatic_usa") else None
        rec["diff_territories"] = 1
        if apply and rec.get("automatic_usa"):
            pts, _, pst = asc_all(tok, f"/v2/inAppPurchases/{iid}/pricePoints?filter[territory]=USA&limit=200")
            point = next((x for x in pts if str((x.get("attributes") or {}).get("customerPrice")) in (str(rec["automatic_usa"]), f"{float(rec['automatic_usa']):.2f}")), None)
            if not point:
                rec["failure"] += f" usa point not found pst={pst}"; return rec
            st, d = http("POST", f"{ASC}/v1/inAppPurchasePriceSchedules", tok, {"data": {
                "type": "inAppPurchasePriceSchedules",
                "relationships": {"inAppPurchase": {"data": {"type": "inAppPurchases", "id": iid}},
                                  "baseTerritory": {"data": {"type": "territories", "id": "USA"}},
                                  "manualPrices": {"data": [{"type": "inAppPurchasePrices", "id": "${newprice}"}]}}},
                "included": [{"type": "inAppPurchasePrices", "id": "${newprice}",
                              "attributes": {"startDate": None},
                              "relationships": {"inAppPurchasePricePoint": {"data": {
                                  "type": "inAppPurchasePricePoints", "id": point["id"]}}}}]})
            rec["post_status"] = st
            if st >= 300:
                rec["failure"] += f" post {st} {json.dumps(d)[:300]}"
            else:
                rec["changed"] = True; rec.pop("failure", None)
                time.sleep(1)
                rb = apple_iap(tok, iap, False)
                rec["readback_diff_territories"] = rb.get("diff_territories")
                rec["readback_manual_rows"] = rb.get("manual_rows")
        return rec
    rec["usd"] = float(points.get(usa_ppid, {}).get("customerPrice") or 0) or None
    rec["try_before"] = (points.get(cur.get("TUR"), {}) or {}).get("customerPrice")
    # Standard = base USA + only USA manual price (Apple equalizes rest).
    # Extra manual rows mean custom regional prices exist.
    rec["diff_territories"] = max(0, len(cur) - 1) + (0 if base_t == "USA" else 1)
    if apply and rec["diff_territories"]:
        st, d = http("POST", f"{ASC}/v1/inAppPurchasePriceSchedules", tok, {"data": {
            "type": "inAppPurchasePriceSchedules",
            "relationships": {"inAppPurchase": {"data": {"type": "inAppPurchases", "id": iid}},
                              "baseTerritory": {"data": {"type": "territories", "id": "USA"}},
                              "manualPrices": {"data": [{"type": "inAppPurchasePrices", "id": "${newprice}"}]}}},
            "included": [{"type": "inAppPurchasePrices", "id": "${newprice}",
                          "attributes": {"startDate": None},
                          "relationships": {"inAppPurchasePricePoint": {"data": {
                              "type": "inAppPurchasePricePoints", "id": usa_ppid}}}}]})
        rec["post_status"] = st
        if st >= 300:
            rec["failure"] = f"post {st} {json.dumps(d)[:300]}"
        else:
            rec["changed"] = True
            time.sleep(1)
            rb = apple_iap(tok, iap, False)
            rec["readback_diff_territories"] = rb.get("diff_territories")
            rec["readback_manual_rows"] = rb.get("manual_rows")
    return rec

def apple_app(tok, slug, pkg, app_rec, apply):
    tok = fresh_tok()
    rec = {"slug": slug, "package": pkg, "products": [], "changed": 0, "diff_territories": 0, "failures": []}
    if not app_rec: rec["status"] = "no_record"; return rec
    aid = app_rec["id"]; rec["app_id"] = aid
    groups, _, st = asc_all(tok, f"/v1/apps/{aid}/subscriptionGroups?limit=50")
    if st >= 400: rec["status"] = f"groups {st}"; return rec
    for g in groups:
        subs, _, st = asc_all(tok, f"/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50")
        for s in subs:
            r = apple_sub(tok, s, apply); rec["products"].append(r)
            rec["diff_territories"] += r.get("diff_territories") or 0
            if r.get("changed"): rec["changed"] += 1
            if r.get("failure"): rec["failures"].append(f"{r['id']}: {r['failure']}")
            if "api.appstoreconnect.apple.com" in STOPPED: rec["status"] = "throttled"; return rec
    iaps, _, st = asc_all(tok, f"/v1/apps/{aid}/inAppPurchasesV2?limit=50")
    for x in iaps:
        r = apple_iap(tok, x, apply); rec["products"].append(r)
        rec["diff_territories"] += r.get("diff_territories") or 0
        if r.get("changed"): rec["changed"] += 1
        if r.get("failure"): rec["failures"].append(f"{r['id']}: {r['failure']}")
        if "api.appstoreconnect.apple.com" in STOPPED: rec["status"] = "throttled"; return rec
    rec["status"] = "ok"; return rec

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["audit", "apply", "verify"], required=True)
    ap.add_argument("--slugs", default="")
    ap.add_argument("--store", choices=["both", "play", "apple"], default="both")
    args = ap.parse_args(); apply = args.mode == "apply"
    data = json.loads(Path(".github/factory_apps.json").read_text())
    apps = [(s, p) for s, p in data.get("apps", []) if p.startswith("com.roidnet.") and p not in EXCLUDE]
    if args.slugs.strip():
        want = {x.strip() for x in args.slugs.split(",") if x.strip()}
        apps = [(s, p) for s, p in apps if s in want]
    print("MODE", args.mode, "store", args.store, "apps", len(apps), flush=True)
    out = {"mode": args.mode, "store": args.store, "apps": len(apps), "play": [], "apple": []}
    if args.store in ("both", "play"):
        ptok = play_token()
        for slug, pkg in apps:
            if "androidpublisher.googleapis.com" in STOPPED: break
            r = play_app(ptok, slug, pkg, apply); out["play"].append(r)
            print(f"PLAY {slug} {r.get('status')} products={len(r['products'])} diff={r['diff_regions']} changed={r['changed']} rb_diff={r.get('readback_diff_regions')} fails={len(r['failures'])}", flush=True)
    if args.store in ("both", "apple"):
        tok = asc_token()
        recs, _, st = asc_all(tok, "/v1/apps?limit=200&fields[apps]=bundleId,name")
        by_bundle = {(a.get("attributes") or {}).get("bundleId"): a for a in recs}
        print("APPLE apps listed", len(by_bundle), st, flush=True)
        for slug, pkg in apps:
            if "api.appstoreconnect.apple.com" in STOPPED: break
            r = apple_app(tok, slug, pkg, by_bundle.get(pkg), apply); out["apple"].append(r)
            print(f"APPLE {slug} {r.get('status')} products={len(r['products'])} diff={r['diff_territories']} changed={r['changed']} fails={len(r['failures'])}", flush=True)
    def summ(rows, diffkey):
        return {"apps": len(rows), "with_products": sum(1 for r in rows if r["products"]),
                "products": sum(len(r["products"]) for r in rows),
                "products_with_diff": sum(1 for r in rows for p in r["products"] if (p.get(diffkey) or 0) > 0),
                "diff_total": sum(r.get(diffkey) or 0 for r in rows),
                "changed": sum(r.get("changed") or 0 for r in rows),
                "failures": sum(len(r.get("failures") or []) for r in rows),
                "no_record": sum(1 for r in rows if r.get("status") == "no_record")}
    out["summary"] = {"play": summ(out["play"], "diff_regions"), "apple": summ(out["apple"], "diff_territories"),
                      "calls": CALLS, "stopped": sorted(STOPPED)}
    Path("regional-prices-report.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    lines = ["# Regional prices standard " + args.mode, "", json.dumps(out["summary"], indent=1), "", "## Failures"]
    for store in ("play", "apple"):
        for r in out[store]:
            for f in r.get("failures") or []: lines.append(f"- {store} {r['slug']}: {f}")
    lines += ["", "## Products with diff (before)"]
    for store, dk in (("play", "diff_regions"), ("apple", "diff_territories")):
        for r in out[store]:
            for p in r["products"]:
                if (p.get(dk) or 0) > 0:
                    lines.append(f"- {store} {r['slug']} {p['id']} usd={p.get('usd')} diff={p[dk]} try={p.get('try_before')}->{p.get('try_standard')} changed={p.get('changed')} rb_diff={p.get('readback_diff_regions', p.get('readback_diff_territories'))}")
    Path("regional-prices-report.md").write_text("\n".join(lines))
    print("\n".join(lines[:40]))
    print("SUMMARY", json.dumps(out["summary"]))

if __name__ == "__main__": main()
