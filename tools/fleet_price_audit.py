#!/usr/bin/env python3
"""Fleet product price audit (Muhammad 2026-12-30: check product prices).
Worked com.roidnet.* apps only (.github/factory_apps.json), external excluded
(same EXCLUDE set as regional_prices_standard.py). READ-ONLY.
Checks: Play vs Apple USD base per product, missing/inactive products,
discount cheaper than base in USD and in every region/territory,
remove-ads vs monthly/lifetime logic, RevenueCat project/product/
entitlement/offering linking. Regional standard-conversion diff is covered
by regional_prices_standard.yml audit (separate). 429 = hard stop provider.
Secrets from CI env, never printed."""
import base64, datetime, json, os, re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R

EXCLUDE = R.EXCLUDE
STOPPED = R.STOPPED
http = R.http

def norm(pid, pkg):
    p = (pid or "").split(":")[0]  # RevenueCat Play id: product:basePlan
    if p.startswith(pkg + "."): p = p[len(pkg) + 1:]
    elif p.startswith("com.roidnet."):
        for tok in (".pro_", ".premium_", ".remove_ads", ".disable_ads"):
            i = p.find(tok)
            if i >= 0: p = p[i + 1:]; break
    for pre in ("discount.", "offer.", "nq."):
        if p.startswith(pre): p = p[len(pre):]
    p = p.replace("_yr_welcome", "_yearly_welcome").replace("_discount_offer", "_discount")
    if p.endswith("_offer"): p = p[:-6] + "_discount"
    p = {"pro_yrdisc": "pro_yearly_discount", "pro_lifetime_pack": "pro_lifetime",
         "access_90day_nr": "access_90day", "premium_monthly": "pro_monthly",
         "premium_yearly": "pro_yearly", "roidnet.wallpaper.monthly": "pro_monthly",
         "roidnet.wallpaper.yearly": "pro_yearly"}.get(p, p)
    return p

# ---------------- Play raw ----------------
def play_raw(ptok, pkg):
    subs, s1 = R.play_list(ptok, pkg, "subscriptions")
    otps, s2 = R.play_list(ptok, pkg, "oneTimeProducts")
    out = []
    for sub in subs:
        for bp in sub.get("basePlans") or []:
            regs = {}
            for c in bp.get("regionalConfigs") or []:
                if c.get("price"):
                    regs[c["regionCode"]] = [c["price"].get("currencyCode"), R.val(c["price"])]
            out.append({"id": sub.get("productId"), "kind": "sub",
                        "plan": bp.get("basePlanId"), "state": bp.get("state"),
                        "period": (bp.get("autoRenewingBasePlanType") or {}).get("billingPeriodDuration")
                                  or (bp.get("prepaidBasePlanType") or {}).get("billingPeriodDuration"),
                        "usd": (regs.get("US") or [None, None])[1], "regions": regs})
    for p in otps:
        for po in p.get("purchaseOptions") or []:
            regs = {}
            for c in po.get("regionalPricingAndAvailabilityConfigs") or []:
                if c.get("price"):
                    regs[c["regionCode"]] = [c["price"].get("currencyCode"), R.val(c["price"])]
            out.append({"id": p.get("productId"), "kind": "one_time",
                        "plan": po.get("purchaseOptionId"), "state": po.get("state"),
                        "period": None,
                        "usd": (regs.get("US") or [None, None])[1], "regions": regs})
    return out, [s1, s2]

# ---------------- Apple raw ----------------
def apple_sub_raw(tok, sub):
    sid = sub["id"]; at = sub.get("attributes") or {}
    rows, inc, st = R.asc_all(R.fresh_tok(), f"/v1/subscriptions/{sid}/prices?include=subscriptionPricePoint,territory&limit=200")
    points = {i["id"]: i.get("attributes") or {} for i in inc if i.get("type") == "subscriptionPricePoints"}
    today = datetime.date.today().isoformat(); cur = {}
    for row in rows:
        ppid = (((row.get("relationships") or {}).get("subscriptionPricePoint") or {}).get("data") or {}).get("id")
        t = R.terr_of(row, inc); sd = (row.get("attributes") or {}).get("startDate") or ""
        if t and ppid and sd <= today and (t not in cur or sd >= cur[t][0]):
            cur[t] = (sd, ppid)
    regs = {}
    for t, (sd, ppid) in cur.items():
        cp = (points.get(ppid) or {}).get("customerPrice")
        if cp is not None: regs[t] = [None, float(cp)]
    return {"id": at.get("productId"), "kind": "sub", "state": at.get("state"),
            "period": at.get("subscriptionPeriod"),
            "usd": (regs.get("USA") or [None, None])[1], "regions": regs, "http": st}

def apple_iap_raw(tok, iap):
    iid = iap["id"]; at = iap.get("attributes") or {}
    st, d = http("GET", f"{R.ASC}/v2/inAppPurchases/{iid}/iapPriceSchedule?include=baseTerritory", R.fresh_tok())
    regs = {}
    if st < 400 and d.get("data"):
        sched = d["data"]
        for rel in ("automaticPrices", "manualPrices"):
            rows, inc, rst = R.asc_all(R.fresh_tok(), f"/v1/inAppPurchasePriceSchedules/{sched['id']}/{rel}?include=inAppPurchasePricePoint,territory&limit=200")
            points = {i["id"]: i.get("attributes") or {} for i in inc if i.get("type") == "inAppPurchasePricePoints"}
            for row in rows:
                if (row.get("attributes") or {}).get("startDate"): continue
                ppid = (((row.get("relationships") or {}).get("inAppPurchasePricePoint") or {}).get("data") or {}).get("id")
                t = R.terr_of(row, inc); cp = (points.get(ppid) or {}).get("customerPrice")
                if t and cp is not None: regs[t] = [None, float(cp)]
    return {"id": at.get("productId"), "kind": "iap", "state": at.get("state"),
            "period": None, "usd": (regs.get("USA") or [None, None])[1],
            "regions": regs, "http": st}

def apple_raw(tok, pkg, app_rec):
    if not app_rec: return [], "no_record"
    aid = app_rec["id"]; out = []
    groups, _, st = R.asc_all(R.fresh_tok(), f"/v1/apps/{aid}/subscriptionGroups?limit=50")
    if st >= 400: return out, f"groups {st}"
    for g in groups:
        subs, _, st = R.asc_all(R.fresh_tok(), f"/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50")
        for s in subs:
            out.append(apple_sub_raw(tok, s))
            if "api.appstoreconnect.apple.com" in STOPPED: return out, "throttled"
    iaps, _, st = R.asc_all(R.fresh_tok(), f"/v1/apps/{aid}/inAppPurchasesV2?limit=50")
    for x in iaps:
        out.append(apple_iap_raw(tok, x))
        if "api.appstoreconnect.apple.com" in STOPPED: return out, "throttled"
    return out, "ok"

# ---------------- RevenueCat ----------------
RC_BASE = "https://api.revenuecat.com/v2"
RC_KEY = os.environ.get("REVENUECAT_DEV_KEY", "").strip()
def rc_all(path):
    out, url = [], path
    while url:
        st, data = http("GET", RC_BASE + url, RC_KEY)
        if st >= 400: return out, st
        out += data.get("items", [])
        nxt = data.get("next_page")
        url = nxt.replace(RC_BASE, "") if nxt else None
    return out, 200

def rc_fleet(pkgs):
    """package -> {project, apps:{type:id}, products:[...], ent_attached:set(ids),
    pkg_attached:set(ids), entitlements, offerings}"""
    if not RC_KEY: return {}, "no_key"
    projects, st = rc_all("/projects?limit=100")
    if st >= 400: return {}, f"projects {st}"
    by_pkg = {}
    for p in projects:
        apps, _ = rc_all(f"/projects/{p['id']}/apps?limit=100")
        matched = {}
        for a in apps:
            det = a.get("app_store") or a.get("play_store") or {}
            ident = det.get("bundle_id") or det.get("package_name")
            if ident in pkgs:
                matched.setdefault(ident, {})[a.get("type")] = a["id"]
        for ident, types in matched.items():
            by_pkg.setdefault(ident, []).append({"project": p["id"], "name": p.get("name"), "apps": types})
    for ident, entries in by_pkg.items():
        for e in entries:
            pid = e["project"]
            prods, _ = rc_all(f"/projects/{pid}/products?limit=100")
            e["products"] = [{"id": x["id"], "app_id": x.get("app_id"),
                              "store_identifier": x.get("store_identifier"),
                              "type": x.get("type"), "state": x.get("state")} for x in prods]
            ents, _ = rc_all(f"/projects/{pid}/entitlements?limit=100")
            e["entitlements"] = []
            for en in ents:
                att, _ = rc_all(f"/projects/{pid}/entitlements/{en['id']}/products?limit=100")
                e["entitlements"].append({"lookup_key": en.get("lookup_key"), "id": en["id"],
                                          "product_ids": [x["id"] for x in att]})
            offs, _ = rc_all(f"/projects/{pid}/offerings?limit=100")
            e["offerings"] = []
            for o in offs:
                pkgs2, _ = rc_all(f"/projects/{pid}/offerings/{o['id']}/packages?limit=100")
                op = {"lookup_key": o.get("lookup_key"), "is_current": o.get("is_current"), "packages": []}
                for pk in pkgs2:
                    att, _ = rc_all(f"/projects/{pid}/packages/{pk['id']}/products?limit=100")
                    ids = []
                    for x in att:
                        inner = x.get("product") or x
                        ids.append(inner.get("id") or x.get("product_id"))
                    op["packages"].append({"lookup_key": pk.get("lookup_key"), "product_ids": ids})
                e["offerings"].append(op)
    return by_pkg, f"projects {len(projects)}"

# ---------------- analysis ----------------
def base_of(nid):
    for suf in ("_discount", "_offer", "_welcome", "_disc", "_promo", ".discount"):
        if nid.endswith(suf): return nid[:-len(suf)]
    if nid.endswith("yrdisc"): return nid[:-6] + "yearly"
    if nid.endswith("_yrdisc"): return nid[:-7] + "_yearly"
    return None

def is_discount(nid):
    return any(k in nid for k in ("discount", "offer", "welcome", "yrdisc", "promo"))

def main():
    data = json.loads(Path(".github/factory_apps.json").read_text())
    apps = [(s, p) for s, p in data.get("apps", []) if p.startswith("com.roidnet.") and p not in EXCLUDE]
    print("APPS", len(apps), "excluded", sorted(EXCLUDE), flush=True)
    ptok = R.play_token()
    tok = R.asc_token()
    recs, _, st = R.asc_all(tok, "/v1/apps?limit=200&fields[apps]=bundleId,name")
    by_bundle = {(a.get("attributes") or {}).get("bundleId"): a for a in recs}
    print("APPLE apps listed", len(by_bundle), st, flush=True)
    result = {"apps": {}, "issues": []}
    def issue(kind, slug, detail):
        result["issues"].append({"kind": kind, "app": slug, "detail": detail})
    for slug, pkg in apps:
        play, ph = ([], "throttled") if "androidpublisher.googleapis.com" in STOPPED else play_raw(ptok, pkg)
        apple, ah = ([], "throttled") if "api.appstoreconnect.apple.com" in STOPPED else apple_raw(tok, pkg, by_bundle.get(pkg))
        for r in play + apple: r["nid"] = norm(r["id"], pkg)
        slim = lambda rows: [{k: r.get(k) for k in ("id", "nid", "kind", "plan", "state", "period", "usd")} | {"regions_n": len(r["regions"])} for r in rows]
        result["apps"][slug] = {"package": pkg, "play_http": ph, "apple_status": ah,
                                "play": slim(play), "apple": slim(apple)}
        print(f"APP {slug} play={len(play)} apple={len(apple)} ph={ph} ah={ah}", flush=True)
        # USD mismatch / missing (best USD per nid; multiple plans noted)
        def best(rows):
            m = {}
            for r in rows:
                if r["usd"] is not None and (r["nid"] not in m or r["usd"] < m[r["nid"]]["usd"]): m[r["nid"]] = r
            return m
        pm, am = best(play), best(apple)
        for nid in sorted(set(pm) | set(am)):
            if nid in pm and nid in am:
                if abs(pm[nid]["usd"] - am[nid]["usd"]) > 0.001:
                    issue("usd_mismatch", slug, f"{nid} play={pm[nid]['usd']} apple={am[nid]['usd']}")
            elif play and apple:
                issue("missing_one_store", slug, f"{nid} only={'play' if nid in pm else 'apple'} usd={(pm.get(nid) or am.get(nid))['usd']}")
        for store, rows in (("play", play), ("apple", apple)):
            m = best(rows)
            # discount logic USD + regions
            for nid, r in m.items():
                if not is_discount(nid): continue
                b = base_of(nid)
                if not b or b not in m:
                    issue("discount_no_base", slug, f"{store} {nid} usd={r['usd']} base={b}")
                    continue
                br = m[b]
                if r["usd"] >= br["usd"] - 0.001:
                    issue("discount_not_cheaper_usd", slug, f"{store} {nid}={r['usd']} base {b}={br['usd']}")
                viol = []
                for reg, (cur, val) in r["regions"].items():
                    bv = br["regions"].get(reg)
                    if bv and (store == "apple" or bv[0] == cur) and val >= bv[1] - 1e-9:
                        viol.append(f"{reg}:{val}>={bv[1]}")
                if viol:
                    issue("discount_not_cheaper_regions", slug,
                          f"{store} {nid} vs {b} viol={len(viol)}/{len(r['regions'])} e.g. {','.join(viol[:5])}")
            # remove-ads logic
            ra = next((r for nid, r in m.items() if "remove_ads" in nid or "disable_ads" in nid or nid == "removeads"), None)
            mo = next((r for nid, r in m.items() if nid.endswith("monthly") and not is_discount(nid)), None)
            lt = next((r for nid, r in m.items() if nid.endswith("lifetime") and not is_discount(nid)), None)
            if ra and mo and ra["usd"] <= mo["usd"] + 0.001:
                issue("remove_ads_le_monthly", slug, f"{store} remove_ads={ra['usd']} monthly={mo['usd']}")
            if ra and lt and ra["usd"] >= lt["usd"] - 0.001:
                issue("remove_ads_ge_lifetime", slug, f"{store} remove_ads={ra['usd']} lifetime={lt['usd']}")
            # inactive states
            for r in rows:
                s = str(r.get("state") or "")
                if s and s not in ("ACTIVE", "APPROVED", "READY_TO_SUBMIT", "WAITING_FOR_REVIEW",
                                   "IN_REVIEW", "PENDING_DEVELOPER_RELEASE", "PREPARE_FOR_SUBMISSION"):
                    issue("product_state", slug, f"{store} {r['nid']} state={s} usd={r['usd']}")
    # RevenueCat
    pkgs = {p for _, p in apps}
    rc, rc_status = rc_fleet(pkgs)
    result["rc_status"] = rc_status
    print("RC", rc_status, "matched_pkgs", len(rc), flush=True)
    for slug, pkg in apps:
        a = result["apps"][slug]
        store_nids = {r["nid"] for r in a["play"] + a["apple"]}
        entries = rc.get(pkg) or []
        a["rc"] = [{"project": e["project"], "name": e["name"], "apps": e["apps"],
                    "products": e["products"], "entitlements": e["entitlements"],
                    "offerings": e["offerings"]} for e in entries]
        if store_nids and not entries:
            issue("rc_no_project", slug, f"store_products={sorted(store_nids)}")
            continue
        if len(entries) > 1:
            issue("rc_duplicate_projects", slug, f"{[(e['project'], e['name']) for e in entries]}")
        for e in entries:
            app_type = {v: k for k, v in e["apps"].items()}
            ent_ids = {pid for en in e["entitlements"] for pid in en["product_ids"]}
            pkg_ids = {pid for o in e["offerings"] for pk in o["packages"] for pid in pk["product_ids"]}
            rc_nids = {}
            for pr in e["products"]:
                if pr["app_id"] not in app_type: continue
                nid = norm(pr["store_identifier"], pkg)
                rc_nids.setdefault(nid, []).append(pr)
                if nid not in store_nids:
                    issue("rc_product_not_in_stores", slug, f"{e['project']} {app_type[pr['app_id']]} {pr['store_identifier']} state={pr['state']}")
                if pr["id"] not in ent_ids:
                    issue("rc_product_no_entitlement", slug, f"{e['project']} {app_type[pr['app_id']]} {nid}")
                if pr["id"] not in pkg_ids:
                    issue("rc_product_no_offering_package", slug, f"{e['project']} {app_type[pr['app_id']]} {nid}")
            for nid in sorted(store_nids):
                # store side present?
                in_play = any(r["nid"] == nid for r in a["play"])
                in_apple = any(r["nid"] == nid for r in a["apple"])
                have = {app_type[pr["app_id"]] for pr in rc_nids.get(nid, [])}
                if in_play and "play_store" in e["apps"] and "play_store" not in have:
                    issue("rc_missing_product", slug, f"{e['project']} play_store {nid}")
                if in_apple and "app_store" in e["apps"] and "app_store" not in have:
                    issue("rc_missing_product", slug, f"{e['project']} app_store {nid}")
            if a["play"] and "play_store" not in e["apps"]:
                issue("rc_missing_app", slug, f"{e['project']} play_store app missing")
            if a["apple"] and "app_store" not in e["apps"]:
                issue("rc_missing_app", slug, f"{e['project']} app_store app missing")
    result["calls"] = R.CALLS; result["stopped"] = sorted(STOPPED)
    from collections import Counter
    result["issue_counts"] = dict(Counter(i["kind"] for i in result["issues"]))
    result["summary"] = {
        "apps": len(apps),
        "apps_with_play_products": sum(1 for a in result["apps"].values() if a["play"]),
        "apps_with_apple_products": sum(1 for a in result["apps"].values() if a["apple"]),
        "play_products": sum(len(a["play"]) for a in result["apps"].values()),
        "apple_products": sum(len(a["apple"]) for a in result["apps"].values()),
        "rc_matched_pkgs": len(rc), "issues": len(result["issues"])}
    Path("fleet-price-audit.json").write_text(json.dumps(result, ensure_ascii=False, indent=1))
    lines = ["# Fleet price audit (read-only)", "", json.dumps(result["summary"], indent=1),
             json.dumps(result["issue_counts"], indent=1), f"rc_status={rc_status} calls={R.CALLS} stopped={sorted(STOPPED)}", ""]
    cur = None
    for i in sorted(result["issues"], key=lambda x: (x["kind"], x["app"])):
        if i["kind"] != cur: cur = i["kind"]; lines += [f"## {cur} ({result['issue_counts'][cur]})"]
        lines.append(f"- {i['app']}: {i['detail']}")
    Path("fleet-price-audit.md").write_text("\n".join(lines))
    print("\n".join(lines))
    print("SUMMARY", json.dumps(result["summary"]), json.dumps(result["issue_counts"]))

if __name__ == "__main__":
    main()
