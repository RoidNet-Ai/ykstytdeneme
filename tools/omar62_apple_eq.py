#!/usr/bin/env python3
"""omar2-audit #62: Apple per-territory equalized prices for corrected subs.
Initial-price POST changed USA only; post equalized point per territory
(start tomorrow, preserveCurrentPrice=false), then read back future prices
and pair-check welcome<yearly, weekly<monthly in every territory."""
import datetime, json, sys, time, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
TARGETS = {"com.roidnet.savingscircle.organizer": {"com.roidnet.savingscircle.pro_yearly_welcome": 9.99},
           "com.roidnet.sleepsounds.whitenoise": {"com.roidnet.sleepsounds.pro_yearly_welcome": 14.99,
                                                  "com.roidnet.sleepsounds.pro_weekly": 1.99}}
def subs_of(pkg):
    q = urllib.parse.quote(pkg)
    st, d = http("GET", f"{R.ASC}/v1/apps?filter[bundleId]={q}&limit=5", R.fresh_tok())
    aid = d["data"][0]["id"]
    groups, _, _ = R.asc_all(R.fresh_tok(), f"/v1/apps/{aid}/subscriptionGroups?limit=50")
    out = {}
    for g in groups:
        rows, _, _ = R.asc_all(R.fresh_tok(), f"/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50")
        for s in rows: out[(s.get("attributes") or {}).get("productId")] = s["id"]
    return out
def prices(sid):
    rows, inc, _ = R.asc_all(R.fresh_tok(), f"/v1/subscriptions/{sid}/prices?include=subscriptionPricePoint,territory&limit=200")
    points = {i["id"]: i.get("attributes") or {} for i in inc if i.get("type") == "subscriptionPricePoints"}
    cur, fut, curpp = {}, {}, {}
    today = datetime.date.today().isoformat()
    for row in rows:
        ppid = (((row.get("relationships") or {}).get("subscriptionPricePoint") or {}).get("data") or {}).get("id")
        terr = R.terr_of(row, inc); sd = (row.get("attributes") or {}).get("startDate")
        if not (terr and ppid): continue
        val = float(points.get(ppid, {}).get("customerPrice") or 0)
        if sd and sd > today: fut[terr] = val
        elif not sd or sd <= today: cur[terr] = val; curpp[terr] = ppid
    return cur, fut, curpp
start = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
for pkg, targets in TARGETS.items():
    subs = subs_of(pkg)
    for pid, usd in targets.items():
        sid = subs[pid]
        cur, fut, curpp = prices(sid)
        usa_pp = curpp["USA"]
        assert abs(cur["USA"] - usd) < 0.001, (pid, cur["USA"])
        eq, _, st = R.asc_all(R.fresh_tok(), f"/v1/subscriptionPricePoints/{usa_pp}/equalizations?limit=200&include=territory")
        target = {}
        for e in eq:
            terr = (e.get("attributes") or {}).get("territory") or R.terr_of(e, [])
            if terr: target[terr] = (e["id"], float((e.get("attributes") or {}).get("customerPrice") or 0))
        print("EQ", pid, "equalizations", len(target), "current_territories", len(cur), flush=True)
        ok = skip = 0; fails = []
        for terr, (ppid, val) in target.items():
            if terr == "USA" or abs(cur.get(terr, -1) - val) < 0.001 or abs(fut.get(terr, -1) - val) < 0.001:
                skip += 1; continue
            st, d = http("POST", f"{R.ASC}/v1/subscriptionPrices", R.fresh_tok(), {"data": {
                "type": "subscriptionPrices",
                "attributes": {"preserveCurrentPrice": False, "startDate": start},
                "relationships": {"subscription": {"data": {"type": "subscriptions", "id": sid}},
                                  "subscriptionPricePoint": {"data": {"type": "subscriptionPricePoints", "id": ppid}},
                                  "territory": {"data": {"type": "territories", "id": terr}}}}})
            if st < 300: ok += 1
            else: fails.append(f"{terr} {st} {json.dumps(d)[:900]}")
            time.sleep(0.3)
        print("POSTED", pid, ok, "skipped", skip, "fails", fails[:3], "start", start, flush=True)
        print("FAIL_DETAIL", fails[:1], flush=True)
        cur, fut, _ = prices(sid)
        eff = {**cur, **fut}
        print("READBACK", pid, "USA", eff.get("USA"), "TUR", eff.get("TUR"), "future_rows", len(fut), flush=True)
    # pair checks on effective prices
    effs = {}
    for pid, sid in subs.items():
        cur, fut, _ = prices(sid); effs[pid] = {**cur, **fut}
    for a, b in [("pro_yearly_welcome", "pro_yearly"), ("pro_weekly", "pro_monthly")]:
        ka = next((k for k in effs if k.endswith(a)), None); kb = next((k for k in effs if k.endswith(b)), None)
        if ka and kb:
            bad = [t for t in effs[ka] if t in effs[kb] and not effs[ka][t] < effs[kb][t]]
            print("APPLE_PAIR_CHECK", ka, "<", kb, "bad_territories", bad, flush=True)
            assert not bad, (ka, bad[:5])
print("DONE_OK", R.CALLS)
