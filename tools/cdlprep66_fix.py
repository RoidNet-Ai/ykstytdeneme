#!/usr/bin/env python3
"""omar2-audit #66 cdlprep: welcome lifetime 34.99 -> 44.99 (yearly 39.99 + 5,
sister exam pattern), Play+Apple standard conversion/equalization, links
verify/add-missing only, RevenueCat link read-back. No submission/release/
availability change. Modes: audit, apply, verify."""
import copy, json, os, sys, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = R.PB
PKG = "com.roidnet.cdlprep"
PID = "com.roidnet.cdlprep.pro_lifetime_welcome"
TARGET = 44.99
PRIV = "https://roidnet.com/links/app-privacy.html"
TERMS = "https://roidnet.com/links/app-terms.html"
MODE = sys.argv[1]; assert MODE in ("audit", "apply", "verify")
APPLY = MODE == "apply"
SISTERS = ["asvabprep", "ielts", "nclexrn", "realestateprep", "satprep", "pmpprep"]

ptok = R.play_token(); assert ptok

def play_prices(pkg):
    subs, _ = R.play_list(ptok, pkg, "subscriptions")
    otps, _ = R.play_list(ptok, pkg, "oneTimeProducts")
    out = {}
    for s in subs:
        for bp in s.get("basePlans") or []:
            regs = {c["regionCode"]: R.val(c["price"]) for c in bp.get("regionalConfigs") or [] if c.get("price")}
            out[s["productId"]] = (bp.get("state"), regs)
    for p in otps:
        for po in p.get("purchaseOptions") or []:
            regs = {c["regionCode"]: R.val(c["price"]) for c in po.get("regionalPricingAndAvailabilityConfigs") or [] if c.get("price")}
            out[p["productId"]] = (po.get("state"), regs)
    return out

# identity + sisters (read-only)
st, edit = http("POST", f"{PB}/{PKG}/edits", ptok, {}); assert st == 200, edit
eid = edit["id"]
st, det = http("GET", f"{PB}/{PKG}/edits/{eid}/details", ptok)
print("PLAY_IDENTITY", det.get("contactEmail"), det.get("contactWebsite"), det.get("defaultLanguage"), flush=True)
assert det.get("contactEmail") == "info@roidnet.com"
st, lst = http("GET", f"{PB}/{PKG}/edits/{eid}/listings", ptok)
listings = lst.get("listings") or []
for it in listings:
    full = it.get("fullDescription") or ""
    print("PLAY_LINK_BEFORE", it["language"], "priv", PRIV in full, "terms", TERMS in full, "len", len(full), flush=True)

for sis in SISTERS:
    pr = play_prices(f"com.roidnet.{sis}")
    row = {}
    for suf in ("pro_yearly", "pro_lifetime", "pro_lifetime_discount", "pro_lifetime_welcome"):
        hit = next(((k, v) for k, v in pr.items() if k.endswith("." + suf)), None)
        if hit: row[suf] = (hit[1][0], hit[1][1].get("US"))
    print("SISTER_PLAY", sis, row, flush=True)

before = play_prices(PKG)
for pid, (state, regs) in sorted(before.items()):
    print("PLAY_BEFORE", pid, state, "US", regs.get("US"), "TR", regs.get("TR"), "regions", len(regs), flush=True)
yearly_us = before["com.roidnet.cdlprep.pro_yearly"][1].get("US")
welcome_us = before[PID][1].get("US")
print("PLAY_PAIR_BEFORE yearly", yearly_us, "welcome", welcome_us, flush=True)

# ---- Play links fix (missing only) ----
def link_lines(lang, full):
    ar = lang.startswith("ar"); es = lang.startswith("es")
    add = []
    if PRIV not in full:
        add.append(("سياسة الخصوصية: " if ar else "Política de privacidad: " if es else "Privacy Policy: ") + PRIV)
    if TERMS not in full:
        add.append(("الشروط والأحكام: " if ar else "Términos de uso: " if es else "Terms of Use: ") + TERMS)
    return full.rstrip() + "\n\n" + "\n".join(add) if add else full

changed = []
for it in listings:
    full = it.get("fullDescription") or ""
    new = link_lines(it["language"], full)
    if new == full: continue
    assert len(new) <= 4000, (it["language"], len(new))
    print("PLAY_LINK_FIX", it["language"], len(full), "->", len(new), flush=True)
    if APPLY:
        body = {"language": it["language"], "title": it.get("title"),
                "shortDescription": it.get("shortDescription"), "fullDescription": new}
        st, d = http("PUT", f"{PB}/{PKG}/edits/{eid}/listings/{it['language']}", ptok, body)
        print("PLAY_PUT", it["language"], st, flush=True); assert st == 200, d
        changed.append(it["language"])
if APPLY and changed:
    st, d = http("POST", f"{PB}/{PKG}/edits/{eid}:validate", ptok, {})
    print("PLAY_VALIDATE", st, flush=True); assert st == 200, d
    st, d = http("POST", f"{PB}/{PKG}/edits/{eid}:commit?changesNotSentForReview=false", ptok, {})
    print("PLAY_COMMIT_SEND", st, changed, flush=True); assert st == 200, d
else:
    http("DELETE", f"{PB}/{PKG}/edits/{eid}", ptok)
    print("PLAY_LINK_CHANGED", changed, flush=True)

# ---- Play price fix (OTP, existing regions only) ----
if APPLY and abs((welcome_us or 0) - TARGET) > 0.001:
    otps, _ = R.play_list(ptok, PKG, "oneTimeProducts")
    prod = next(p for p in otps if p["productId"] == PID)
    nd = copy.deepcopy(prod)
    conv = R.convert(ptok, PKG, TARGET); assert conv
    converted = conv.get("convertedRegionPrices") or {}
    for po in nd.get("purchaseOptions") or []:
        for cfg in po.get("regionalPricingAndAvailabilityConfigs") or []:
            rc = cfg["regionCode"]
            cfg["price"] = R.money(TARGET) if rc == "US" else (converted.get(rc) or {}).get("price") or cfg.get("price")
        other = conv.get("convertedOtherRegionsPrice") or {}
        if po.get("newRegionsConfig") is not None:
            for k in ("usdPrice", "eurPrice"):
                if other.get(k): po["newRegionsConfig"][k] = other[k]
        po.pop("state", None)
    req = {"oneTimeProduct": nd, "updateMask": "purchaseOptions",
           "regionsVersion": conv.get("regionVersion") or prod.get("regionsVersion"),
           "allowMissing": False,
           "latencyTolerance": "PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT"}
    st, d = http("POST", f"{PB}/{PKG}/oneTimeProducts:batchUpdate", ptok, {"requests": [req]})
    print("PLAY_OTP_BATCH", st, json.dumps(d)[:300] if st != 200 else "", flush=True)
    assert st == 200, d

# ---- Apple ----
q = urllib.parse.quote(PKG)
st, d = http("GET", f"{R.ASC}/v1/apps?filter[bundleId]={q}&limit=5", R.fresh_tok())
apps = d.get("data") or []; assert apps, (st, d)
aid = apps[0]["id"]
print("ASC_APP", aid, (apps[0].get("attributes") or {}).get("name"), (apps[0].get("attributes") or {}).get("bundleId"), flush=True)
st, vs = http("GET", f"{R.ASC}/v1/apps/{aid}/appStoreVersions?limit=10", R.fresh_tok())
vers = [(v["id"], (v.get("attributes") or {}).get("versionString"),
         (v.get("attributes") or {}).get("appStoreState"),
         (v.get("attributes") or {}).get("releaseType")) for v in vs.get("data") or []]
print("ASC_VERSIONS", vers, flush=True)
EDITABLE = {"PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED", "METADATA_REJECTED", "WAITING_FOR_REVIEW", "INVALID_BINARY"}
target_v = next((v for v in vers if v[2] in EDITABLE), None)
if target_v:
    st, loc = http("GET", f"{R.ASC}/v1/appStoreVersions/{target_v[0]}/appStoreVersionLocalizations?limit=50", R.fresh_tok())
    for l in loc.get("data") or []:
        a = l.get("attributes") or {}; desc = a.get("description") or ""
        print("ASC_LINK_BEFORE", a.get("locale"), "priv", PRIV in desc, "terms", TERMS in desc, "len", len(desc), flush=True)
        new = link_lines(a.get("locale") or "", desc)
        if new != desc and APPLY:
            st, d = http("PATCH", f"{R.ASC}/v1/appStoreVersionLocalizations/{l['id']}", R.fresh_tok(),
                         {"data": {"type": "appStoreVersionLocalizations", "id": l["id"],
                                   "attributes": {"description": new}}})
            print("ASC_PATCH", a.get("locale"), st, json.dumps(d)[:250] if st >= 300 else "", flush=True)
            assert st < 300, d

iaps, _, _ = R.asc_all(R.fresh_tok(), f"/v1/apps/{aid}/inAppPurchasesV2?limit=50")
for x in iaps:
    a = x.get("attributes") or {}
    print("ASC_IAP", a.get("productId"), x["id"], a.get("state"), a.get("inAppPurchaseType"), flush=True)
groups, _, _ = R.asc_all(R.fresh_tok(), f"/v1/apps/{aid}/subscriptionGroups?limit=50")
for g in groups:
    subs, _, _ = R.asc_all(R.fresh_tok(), f"/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50")
    print("ASC_SUB_GROUP", g["id"], [(s.get("attributes") or {}).get("productId") for s in subs], flush=True)

def apple_iap_us(iid):
    st, d = http("GET", f"{R.ASC}/v2/inAppPurchases/{iid}/iapPriceSchedule?include=manualPrices,baseTerritory", R.fresh_tok())
    if st >= 400 or not d.get("data"): return None, st, None
    sched = d["data"]
    base_t = (((sched.get("relationships") or {}).get("baseTerritory") or {}).get("data") or {}).get("id")
    rows, rinc, st = R.asc_all(R.fresh_tok(), f"/v1/inAppPurchasePriceSchedules/{sched['id']}/manualPrices?include=inAppPurchasePricePoint,territory&limit=200")
    points = {i["id"]: i.get("attributes") or {} for i in rinc if i.get("type") == "inAppPurchasePricePoints"}
    usa = None; manual = []
    for row in rows:
        if (row.get("attributes") or {}).get("startDate"): continue
        ppid = (((row.get("relationships") or {}).get("inAppPurchasePricePoint") or {}).get("data") or {}).get("id")
        t = R.terr_of(row, rinc)
        manual.append((t, (points.get(ppid) or {}).get("customerPrice")))
        if t == "USA": usa = float((points.get(ppid) or {}).get("customerPrice") or 0)
    return usa, 200, (base_t, manual)

welcome_iap = next(x for x in iaps if (x.get("attributes") or {}).get("productId") == PID)
usa_before, st, sched_info = apple_iap_us(welcome_iap["id"])
print("ASC_WELCOME_US_BEFORE", usa_before, "schedule", sched_info, flush=True)

if APPLY and abs((usa_before or 0) - TARGET) > 0.001:
    pts, _, pst = R.asc_all(R.fresh_tok(), f"/v2/inAppPurchases/{welcome_iap['id']}/pricePoints?filter[territory]=USA&limit=200")
    point = next((x for x in pts if abs(float((x.get("attributes") or {}).get("customerPrice") or 0) - TARGET) < 0.001), None)
    assert point, (pst, len(pts))
    st, d = http("POST", f"{R.ASC}/v1/inAppPurchasePriceSchedules", R.fresh_tok(), {"data": {
        "type": "inAppPurchasePriceSchedules",
        "relationships": {"inAppPurchase": {"data": {"type": "inAppPurchases", "id": welcome_iap["id"]}},
                          "baseTerritory": {"data": {"type": "territories", "id": "USA"}},
                          "manualPrices": {"data": [{"type": "inAppPurchasePrices", "id": "${newprice}"}]}}},
        "included": [{"type": "inAppPurchasePrices", "id": "${newprice}",
                      "attributes": {"startDate": None},
                      "relationships": {"inAppPurchasePricePoint": {"data": {
                          "type": "inAppPurchasePricePoints", "id": point["id"]}}}}]})
    print("ASC_PRICE_SCHEDULE_POST", st, json.dumps(d)[:300] if st >= 300 else "", flush=True)
    assert st < 300, d

# ---- RevenueCat read-back ----
RC = "https://api.revenuecat.com/v2"; key = os.environ.get("REVENUECAT_DEV_KEY", "").strip()
def rc_all(path):
    rows, url = [], path
    while url:
        st, d = http("GET", RC + url, key)
        if st >= 400: return rows, st
        rows += d.get("items", []); nxt = d.get("next_page")
        url = nxt.replace(RC, "") if nxt else None
    return rows, 200
pid_rc = "proj46023a32"
rc_apps, _ = rc_all(f"/projects/{pid_rc}/apps?limit=100")
for a in rc_apps:
    det = a.get("app_store") or a.get("play_store") or {}
    print("RC_APP", a["id"], a.get("type"), det.get("bundle_id") or det.get("package_name"), flush=True)
prods, _ = rc_all(f"/projects/{pid_rc}/products?limit=100")
for p in prods:
    print("RC_PRODUCT", p.get("app_id"), p.get("store_identifier"), p.get("state"), flush=True)
ents, _ = rc_all(f"/projects/{pid_rc}/entitlements?limit=100")
for e in ents:
    attached, _ = rc_all(f"/projects/{pid_rc}/entitlements/{e['id']}/products?limit=100")
    print("RC_ENTITLEMENT", e.get("lookup_key"), [(p.get("app_id"), p.get("store_identifier")) for p in attached], flush=True)
offs, _ = rc_all(f"/projects/{pid_rc}/offerings?limit=100")
for o in offs:
    pkgs, _ = rc_all(f"/projects/{pid_rc}/offerings/{o['id']}/packages?limit=100")
    for pk in pkgs:
        attached, _ = rc_all(f"/projects/{pid_rc}/packages/{pk['id']}/products?limit=100")
        refs = []
        for p in attached:
            inner = p.get("product") or p
            refs.append((inner.get("app_id"), inner.get("store_identifier") or p.get("product_id")))
        print("RC_PACKAGE", o.get("lookup_key"), pk.get("lookup_key"), refs, flush=True)

# ---- Independent read-back ----
after = play_prices(PKG)
for pid, (state, regs) in sorted(after.items()):
    print("PLAY_AFTER", pid, state, "US", regs.get("US"), "TR", regs.get("TR"), "regions", len(regs), flush=True)
w = after[PID][1]; y = after["com.roidnet.cdlprep.pro_yearly"][1]
bad = [r for r in w if r in y and not w[r] > y[r]]
print("PLAY_PAIR_AFTER welcome>yearly bad_regions", bad, "common", len([r for r in w if r in y]), flush=True)
st, edit = http("POST", f"{PB}/{PKG}/edits", ptok, {}); eid2 = edit["id"]
st, lst = http("GET", f"{PB}/{PKG}/edits/{eid2}/listings", ptok)
for it in lst.get("listings") or []:
    full = it.get("fullDescription") or ""
    print("PLAY_LINK_AFTER", it["language"], "priv", PRIV in full, "terms", TERMS in full, flush=True)
http("DELETE", f"{PB}/{PKG}/edits/{eid2}", ptok)
usa_after, st, sched_after = apple_iap_us(welcome_iap["id"])
print("ASC_WELCOME_US_AFTER", usa_after, "schedule", sched_after, flush=True)
if target_v:
    st, loc = http("GET", f"{R.ASC}/v1/appStoreVersions/{target_v[0]}/appStoreVersionLocalizations?limit=50", R.fresh_tok())
    for l in loc.get("data") or []:
        a = l.get("attributes") or {}; desc = a.get("description") or ""
        print("ASC_LINK_AFTER", a.get("locale"), "priv", PRIV in desc, "terms", TERMS in desc, flush=True)
st, vs = http("GET", f"{R.ASC}/v1/apps/{aid}/appStoreVersions?limit=10", R.fresh_tok())
print("ASC_VERSIONS_AFTER", [(v["id"], (v.get("attributes") or {}).get("versionString"),
      (v.get("attributes") or {}).get("appStoreState"), (v.get("attributes") or {}).get("releaseType")) for v in vs.get("data") or []], flush=True)
if MODE in ("apply", "verify"):
    assert abs((after[PID][1].get("US") or 0) - TARGET) < 0.001, after[PID]
    assert abs((usa_after or 0) - TARGET) < 0.001, usa_after
    assert not bad, bad
print("DONE_OK", MODE, flush=True)
