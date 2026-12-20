#!/usr/bin/env python3
"""Delete old empty Apple discount records for 5 exam apps, then create
correct discount products with same identifiers. Muhammad decision
2026-12-20 19:33 Istanbul: delete the five empty records only.

Modes: probe | delete | create | verify. Optional single app arg.
Guards: exact com.roidnet.{asvabprep,ielts,nclexrn,realestateprep,
satprep}; app not live; version PREPARE_FOR_SUBMISSION; deletion only
exact discount productIds in CREATED/MISSING_METADATA with no prices
and no localizations. Keep list = every other product, untouched.
No submit/publish/withdraw, no certificates, no new identifiers.
"""
import json
import os
import sys
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
import fleet_products_resume as F

MODE = sys.argv[1] if len(sys.argv) > 1 else "probe"
ONLY = sys.argv[2] if len(sys.argv) > 2 else None
APPS5 = ["asvabprep", "ielts", "nclexrn", "realestateprep", "satprep"]
DISCOUNT = ["pro_yearly_discount", "pro_lifetime_discount"]
EMPTY_STATES = {"CREATED", "MISSING_METADATA", "DEVELOPER_ACTION_NEEDED"}


def err(data):
    return json.dumps(data)[:600] if data else ""


def code_ids(app):
    tok = os.environ.get("GH_TOKEN", "").strip()
    if not tok:
        F.log("CODE_SEARCH_NO_TOKEN", app)
        return
    for suf in DISCOUNT:
        q = urllib.parse.quote(f"repo:RoidNet-Ai/{app} {suf}")
        req = urllib.request.Request(
            f"https://api.github.com/search/code?q={q}&per_page=3",
            headers={"Authorization": f"Bearer {tok}",
                     "Accept": "application/vnd.github+json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.loads(r.read())
            F.log("CODE_ID", app, suf, "total", d.get("total_count"),
                  [i["path"] for i in d.get("items", [])])
        except Exception as e:  # noqa: BLE001
            F.log("CODE_ID_FAIL", app, suf, type(e).__name__, str(e)[:200])


def probe(asc, app):
    pkg = f"com.roidnet.{app}"
    info = asc.read_app(pkg)
    if info is None:
        F.log("IDENTITY_FAIL", pkg)
        return None
    v1 = asc.all(f"/v1/apps/{info['id']}/inAppPurchases?limit=50")
    F.log("V1_IAPS", pkg, [(x["id"], x["attributes"].get("productId"),
                            x["attributes"].get("state"),
                            x["attributes"].get("inAppPurchaseType"))
                           for x in v1])
    F.log("V2_IAPS", pkg, [(e["obj"]["id"], pid,
                            e["obj"]["attributes"].get("state"))
                           for pid, e in info["iaps"].items()])
    F.log("SUBS", pkg, [(e["obj"]["id"], pid,
                         e["obj"]["attributes"].get("state"))
                        for pid, e in info["subs"].items()])
    records = []
    for suf in DISCOUNT:
        pid = f"{pkg}.{suf}"
        for x in v1:
            if x["attributes"].get("productId") == pid:
                locs = asc.all(f"/v1/inAppPurchases/{x['id']}"
                               "/inAppPurchaseLocalizations?limit=50")
                st, pr = asc.call("GET", f"/v1/inAppPurchases/{x['id']}"
                                  "/pricePoints?filter[territory]=USA"
                                  "&limit=5", quiet=True)
                records.append({"kind": "iap_v1", "suf": suf, "id": x["id"],
                                "state": x["attributes"].get("state"),
                                "locs": len(locs), "price_probe": st})
        e = info["iaps"].get(pid)
        if e:
            records.append({"kind": "iap_v2", "suf": suf,
                            "id": e["obj"]["id"],
                            "state": e["obj"]["attributes"].get("state"),
                            "locs": len(e["locs"]),
                            "prices": e["prices"]})
        e = info["subs"].get(pid)
        if e:
            records.append({"kind": "sub", "suf": suf,
                            "id": e["obj"]["id"],
                            "state": e["obj"]["attributes"].get("state"),
                            "locs": len(e["locs"]), "usa": e["usa"],
                            "rows": e["rows"]})
    F.log("DISCOUNT_RECORDS", pkg, json.dumps(records))
    keep = sorted(list(info["subs"]) + list(info["iaps"]))
    F.log("KEEP_LIST", pkg, keep)
    return {"info": info, "v1": v1, "records": records, "keep": keep}


def deletable(r):
    if r["state"] not in EMPTY_STATES:
        return False, f"state={r['state']}"
    if r.get("locs"):
        return False, f"locs={r['locs']}"
    if r.get("prices"):
        return False, f"prices={r['prices']}"
    if r.get("usa") or r.get("rows"):
        return False, f"usa={r.get('usa')} rows={r.get('rows')}"
    return True, "empty"


def do_delete(asc, app, p):
    pkg = f"com.roidnet.{app}"
    info = p["info"]
    if info["live"]:
        F.log("DELETE_SKIP_LIVE", pkg)
        return False
    states = [v.get("appStoreState") for v in info["versions"]]
    if states and any(s != "PREPARE_FOR_SUBMISSION" for s in states):
        F.log("DELETE_SKIP_VERSION_STATE", pkg, states)
        return False
    ok = True
    for r in p["records"]:
        can, why = deletable(r)
        F.log("DELETE_CANDIDATE", pkg, r["suf"], r["kind"], r["id"],
              r["state"], "deletable", can, why)
        if not can:
            ok = False
            continue
        routes = []
        if r["kind"] == "sub":
            routes = [f"/v1/subscriptions/{r['id']}"]
        else:
            routes = [f"/v2/inAppPurchases/{r['id']}",
                      f"/v1/inAppPurchases/{r['id']}"]
        done = False
        for route in routes:
            st, data = asc.call("DELETE", route)
            F.log("DELETE_TRY", pkg, r["suf"], route, st, err(data))
            if st < 400:
                done = True
                break
        if not done:
            ok = False
    return ok


def do_create(asc, app, territories):
    pkg = f"com.roidnet.{app}"
    cfg = F.APPS[app]
    p = probe(asc, app)
    if p is None:
        return False
    info = p["info"]
    if info["live"]:
        F.log("CREATE_SKIP_LIVE", pkg)
        return False
    # yearly discount subscription
    pid = f"{pkg}.pro_yearly_discount"
    if pid not in info["subs"]:
        if any(r["suf"] == "pro_yearly_discount" for r in p["records"]):
            F.log("CREATE_BLOCKED_RECORD_REMAINS", pkg, pid)
            return False
        if not info["groups"]:
            F.log("CREATE_NO_GROUP", pkg)
            return False
        gid = info["groups"][0]["id"]
        st, data = asc.call("POST", "/v1/subscriptions", {"data": {
            "type": "subscriptions",
            "attributes": {"name": "Pro Yearly Offer", "productId": pid,
                           "familySharable": False,
                           "subscriptionPeriod": "ONE_YEAR",
                           "reviewNote": F.review_note(app),
                           "groupLevel": 2},
            "relationships": {"group": {"data": {
                "type": "subscriptionGroups", "id": gid}}}}})
        F.log("CREATE_SUB", pkg, pid, st, err(data))
        if st >= 400:
            return False
    # lifetime discount iap
    pid = f"{pkg}.pro_lifetime_discount"
    if pid not in info["iaps"]:
        if any(r["suf"] == "pro_lifetime_discount" for r in p["records"]):
            F.log("CREATE_BLOCKED_RECORD_REMAINS", pkg, pid)
            return False
        st, data = asc.call("POST", "/v2/inAppPurchases", {"data": {
            "type": "inAppPurchases",
            "attributes": {"name": "Pro Lifetime Offer", "productId": pid,
                           "inAppPurchaseType": "NON_CONSUMABLE",
                           "familySharable": False,
                           "reviewNote": F.review_note(app)},
            "relationships": {"app": {"data": {"type": "apps",
                                               "id": info["id"]}}}}})
        F.log("CREATE_IAP", pkg, pid, st, err(data))
        if st >= 400:
            return False
    # complete both, fresh read
    info = asc.read_app(pkg)
    raw = asc.shot_raw(info)
    e = info["subs"].get(f"{pkg}.pro_yearly_discount")
    if e:
        asc.complete_sub(app, "pro_yearly_discount", e,
                         cfg["targets"]["pro_yearly_discount"],
                         territories, raw, False)
    e = info["iaps"].get(f"{pkg}.pro_lifetime_discount")
    if e:
        asc.complete_iap(app, "pro_lifetime_discount", e,
                         cfg["targets"]["pro_lifetime_discount"],
                         territories, raw, False)
    return True


def verify(asc, app):
    pkg = f"com.roidnet.{app}"
    p = probe(asc, app)
    if p is None:
        return False
    info = p["info"]
    ok = True
    for suf in DISCOUNT:
        pid = f"{pkg}.{suf}"
        e = info["subs"].get(pid) or info["iaps"].get(pid)
        if not e:
            F.log("VERIFY_MISSING", pkg, suf)
            ok = False
            continue
        usa = e.get("usa")
        if usa is None and e.get("prices"):
            usa = next((x for t, x in e["prices"] if t == "USA"), None)
        target = F.APPS[app]["targets"][suf]
        good = (e["obj"]["attributes"].get("state") == "READY_TO_SUBMIT"
                and usa is not None and abs(float(usa) - target) < 0.005
                and len(e["locs"]) >= 1 and e["avail"] and e["shot"])
        F.log("VERIFY", pkg, suf, "state",
              e["obj"]["attributes"].get("state"), "usa", usa,
              "target", target, "locs", len(e["locs"]),
              "avail", e["avail"], "shot", bool(e["shot"]), "ok", good)
        ok = ok and good
    F.log("VERIFY_RESULT", pkg, ok)
    return ok


def main():
    apps = [a for a in APPS5 if not ONLY or a == ONLY]
    F.log("MODE", MODE, "apps", apps)
    asc = F.Asc(F.asc_token())
    territories = [t["id"] for t in asc.all("/v1/territories?limit=200")]
    # Play + RC context (read-only)
    ptoken = F.play_token()
    rc_map = F.rc_discover([f"com.roidnet.{a}" for a in apps]) \
        if F.RC_KEY else {}
    results = {}
    for app in apps:
        pkg = f"com.roidnet.{app}"
        F.log("=== APP", app, pkg)
        code_ids(app)
        if ptoken:
            play = F.Play(ptoken, pkg)
            subs, otps = play.read()
            for suf in DISCOUNT:
                us, _bp = play.us_price(subs, otps, suf)
                F.log("PLAY_DISCOUNT", pkg, suf, "us", F.fmt(us),
                      "target", F.APPS[app]["targets"][suf])
        if pkg in rc_map:
            proj, rc_apps = rc_map[pkg]
            F.rc_read(pkg, proj, rc_apps)
        if MODE == "probe":
            p = probe(asc, app)
            results[app] = bool(p)
        elif MODE == "delete":
            p = probe(asc, app)
            results[app] = do_delete(asc, app, p) if p else False
            probe(asc, app)  # read-back
        elif MODE == "create":
            results[app] = do_create(asc, app, territories)
            verify(asc, app)
        elif MODE == "verify":
            results[app] = verify(asc, app)
        else:
            F.log("UNKNOWN_MODE", MODE)
            return
    F.log("RESULTS", MODE, results)


if __name__ == "__main__":
    main()
