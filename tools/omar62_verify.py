#!/usr/bin/env python3
"""omar2-audit #62 independent verification: Apple territory pair checks,
RevenueCat offering/package linking for savingscircle/sleepsounds."""
import json, os, sys, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
def apple_prices(pkg):
    q = urllib.parse.quote(pkg)
    st, d = http("GET", f"{R.ASC}/v1/apps?filter[bundleId]={q}&limit=5", R.fresh_tok())
    aid = d["data"][0]["id"]
    groups, _, _ = R.asc_all(R.fresh_tok(), f"/v1/apps/{aid}/subscriptionGroups?limit=50")
    out = {}
    for g in groups:
        subs, _, _ = R.asc_all(R.fresh_tok(), f"/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50")
        for s in subs:
            pid = (s.get("attributes") or {}).get("productId")
            rows, inc, _ = R.asc_all(R.fresh_tok(), f"/v1/subscriptions/{s['id']}/prices?include=subscriptionPricePoint,territory&limit=200")
            points = {i["id"]: i.get("attributes") or {} for i in inc if i.get("type") == "subscriptionPricePoints"}
            regs = {}; raw = {}
            for row in rows:
                ppid = (((row.get("relationships") or {}).get("subscriptionPricePoint") or {}).get("data") or {}).get("id")
                terr = R.terr_of(row, inc)
                if terr and ppid:
                    raw.setdefault(terr, []).append(((row.get("attributes") or {}).get("startDate"),
                        float(points.get(ppid, {}).get("customerPrice") or 0)))
            for terr, vals in raw.items():
                vals.sort(key=lambda x: x[0] or "")
                regs[terr] = vals[-1][1]
            multi = {k: v for k, v in raw.items() if len(v) > 1}
            print("APPLE_ROWS", pid, "rows", len(rows), "multi_territories", len(multi),
                  "sample", dict(list(multi.items())[:3]), flush=True)
            out[pid] = regs
            print("APPLE_VERIFY", pid, "USA", regs.get("USA"), "territories", len(regs), flush=True)
    return out
for pkg, pairs in [("com.roidnet.savingscircle.organizer", [("pro_yearly_welcome", "pro_yearly")]),
                   ("com.roidnet.sleepsounds.whitenoise", [("pro_yearly_welcome", "pro_yearly"), ("pro_weekly", "pro_monthly")])]:
    byid = apple_prices(pkg)
    for a, b in pairs:
        ka = next(k for k in byid if k.endswith(a)); kb = next(k for k in byid if k.endswith(b))
        bad = [t for t in byid[ka] if t in byid[kb] and not byid[ka][t] < byid[kb][t]]
        print("APPLE_PAIR_CHECK", ka, "<", kb, "bad_territories", bad, flush=True)
        assert not bad
RC = "https://api.revenuecat.com/v2"; key = os.environ.get("REVENUECAT_DEV_KEY", "").strip()
def rc_all(path):
    rows, url = [], path
    while url:
        st, d = http("GET", RC + url, key)
        if st >= 400: return rows, st
        rows += d.get("items", []); nxt = d.get("next_page")
        url = nxt.replace(RC, "") if nxt else None
    return rows, 200
for proj, name in [("proj8ca8ddb5", "savingscircle"), ("proj5331be61", "sleepsounds")]:
    apps, _ = rc_all(f"/projects/{proj}/apps?limit=100")
    print("RC_APPS", name, [(a.get("type"), a.get("bundle_id"), a.get("package_name")) for a in apps], flush=True)
    prods, _ = rc_all(f"/projects/{proj}/products?limit=100")
    ents, _ = rc_all(f"/projects/{proj}/entitlements?limit=100")
    offs, _ = rc_all(f"/projects/{proj}/offerings?limit=100")
    print("RC_COUNTS", name, "products", len(prods), "entitlements", len(ents), "offerings", len(offs), flush=True)
    for o in offs:
        pkgs, _ = rc_all(f"/projects/{proj}/offerings/{o['id']}/packages?limit=100")
        print("RC_OFFERING", name, o.get("lookup_key"), "current", o.get("is_current"),
              "packages", [p.get("lookup_key") for p in pkgs], flush=True)
print("DONE_OK", R.CALLS)
