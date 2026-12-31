#!/usr/bin/env python3
"""omar2-audit #62 live verification (read-only). Play listings links for the
41 readable scanned packages (percentage.discount.calculator untouched),
toddlerspeech 2022 / pinkwallpaper ** contexts, Play+Apple+RevenueCat
products for savingscircle/sleepsounds, Apple description links."""
import json, os, re, sys, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
PRIV = "https://roidnet.com/links/app-privacy.html"
TERMS = "https://roidnet.com/links/app-terms.html"
PKGS = """Istanbul.Travel.Smart.Guide Size.Comparison agecalculator.hijri agecalculatorbydob
ai.math.solver.tutor.camera.exercise anxietytoolkit arabic.english.ai.translator
arabic.turkish.ai.translator asvabprep awscloudpractitioner carswallpapers cdlprep
collage.arabic currency.syria.usd dua.hajjumrah ehliyetsinav ekpssprep freelancecontracts
hemma.challenge home.cleaning.rotation kpssales luxury.hearts.wallpapers mental.math.battle
nusuk.hajj.omra pelvicfloortrainer percentagediscount.calculator photo.pdf.scan pinkwallpaper
rose.flower.wallpapers savingscircle.organizer secretcodes.deviceinfo securityplusprep
sleepsounds.whitenoise smallbusinessdeductions toddlerspeech travel.packinglist turkishforarabic
virtualsim.tempnumber.american walkingplan wallpapers.backgrounds.offline
wallpapers.letters.backgrounds""".split()
PKGS = ["com.roidnet." + p for p in PKGS]
PRICE_PKGS = ["com.roidnet.savingscircle.organizer", "com.roidnet.sleepsounds.whitenoise"]
out = {"play": {}, "apple": {}, "rc": {}}
ptok = R.play_token()
assert ptok, "no play token"
for pkg in PKGS:
    rec = {}
    st, edit = http("POST", f"{PB}/{pkg}/edits", ptok, {})
    rec["edit_http"] = st
    if st != 200:
        rec["error"] = json.dumps(edit)[:300]; out["play"][pkg] = rec; print(pkg, "EDIT_FAIL", st); continue
    eid = edit["id"]
    st, det = http("GET", f"{PB}/{pkg}/edits/{eid}/details", ptok)
    rec["contact_email"] = (det.get("contactEmail") if st == 200 else f"http{st}")
    st, lst = http("GET", f"{PB}/{pkg}/edits/{eid}/listings", ptok)
    locs = {}
    for it in (lst.get("listings") or []):
        full = it.get("fullDescription") or ""
        locs[it["language"]] = {"len": len(full), "priv": PRIV in full, "terms": TERMS in full,
                                "any_priv_url": "privacy" in full.lower(), "title": it.get("title")}
        if pkg.endswith("toddlerspeech") and "2022" in full:
            i = full.find("2022"); locs[it["language"]]["ctx2022"] = full[max(0,i-160):i+160]
        if pkg.endswith("pinkwallpaper") and "**" in full:
            locs[it["language"]]["stars"] = [full[max(0,m.start()-60):m.start()+60] for m in re.finditer(r"\*\*", full)][:6]
    rec["locales"] = locs
    http("DELETE", f"{PB}/{pkg}/edits/{eid}", ptok)
    out["play"][pkg] = rec
    miss = [l for l, v in locs.items() if not (v["priv"] and v["terms"])]
    print(pkg, rec["contact_email"], "locales", len(locs), "missing_links", miss, flush=True)
# Play products for price apps
for pkg in PRICE_PKGS:
    subs, s1 = R.play_list(ptok, pkg, "subscriptions")
    otps, s2 = R.play_list(ptok, pkg, "oneTimeProducts")
    rows = []
    for sub in subs:
        for bp in sub.get("basePlans") or []:
            regs = {c["regionCode"]: R.val(c["price"]) for c in bp.get("regionalConfigs") or [] if c.get("price")}
            rows.append({"id": sub.get("productId"), "plan": bp.get("basePlanId"), "state": bp.get("state"),
                         "period": (bp.get("autoRenewingBasePlanType") or {}).get("billingPeriodDuration"),
                         "usd": regs.get("US"), "n_regions": len(regs),
                         "offers": [o.get("offerId") for o in bp.get("offers") or []]})
    for p in otps:
        for po in p.get("purchaseOptions") or []:
            regs = {c["regionCode"]: R.val(c["price"]) for c in po.get("regionalPricingAndAvailabilityConfigs") or [] if c.get("price")}
            rows.append({"id": p.get("productId"), "plan": po.get("purchaseOptionId"), "state": po.get("state"),
                         "usd": regs.get("US"), "n_regions": len(regs)})
    out["play"][pkg]["products"] = rows; out["play"][pkg]["products_http"] = [s1, s2]
    print("PRODUCTS", pkg, json.dumps(rows), flush=True)
# Apple
for pkg in PKGS:
    q = urllib.parse.quote(pkg)
    st, d = http("GET", f"{R.ASC}/v1/apps?filter[bundleId]={q}&limit=5", R.fresh_tok())
    apps = d.get("data") or []
    if st != 200 or not apps:
        out["apple"][pkg] = {"http": st, "found": bool(apps)}; continue
    app = apps[0]; rec = {"id": app["id"], "name": (app.get("attributes") or {}).get("name")}
    st, vs = http("GET", f"{R.ASC}/v1/apps/{app['id']}/appStoreVersions?limit=10", R.fresh_tok())
    vers = vs.get("data") or []
    pick = next((v for v in vers if (v.get("attributes") or {}).get("appStoreState") == "READY_FOR_SALE"), vers[0] if vers else None)
    if pick:
        rec["version"] = (pick.get("attributes") or {}).get("versionString")
        rec["state"] = (pick.get("attributes") or {}).get("appStoreState")
        st, loc = http("GET", f"{R.ASC}/v1/appStoreVersions/{pick['id']}/appStoreVersionLocalizations?limit=50", R.fresh_tok())
        rec["locales"] = {}
        for l in loc.get("data") or []:
            a = l.get("attributes") or {}; desc = a.get("description") or ""
            rec["locales"][a.get("locale")] = {"len": len(desc), "priv": PRIV in desc, "terms": TERMS in desc}
    if pkg in PRICE_PKGS:
        groups, _, gst = R.asc_all(R.fresh_tok(), f"/v1/apps/{app['id']}/subscriptionGroups?limit=50")
        prods = []
        for g in groups:
            subs, _, _ = R.asc_all(R.fresh_tok(), f"/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50")
            for s in subs:
                a = s.get("attributes") or {}
                rows, inc, _ = R.asc_all(R.fresh_tok(), f"/v1/subscriptions/{s['id']}/prices?include=subscriptionPricePoint,territory&limit=200")
                points = {i["id"]: i.get("attributes") or {} for i in inc if i.get("type") == "subscriptionPricePoints"}
                usa = None; nterr = set()
                for row in rows:
                    t = R.terr_of(row, inc)
                    ppid = (((row.get("relationships") or {}).get("subscriptionPricePoint") or {}).get("data") or {}).get("id")
                    if t: nterr.add(t)
                    if t == "USA" and ppid: usa = (points.get(ppid) or {}).get("customerPrice")
                prods.append({"id": a.get("productId"), "state": a.get("state"), "period": a.get("subscriptionPeriod"),
                              "usd": usa, "n_territories": len(nterr), "asc_id": s["id"]})
        st, iaps = http("GET", f"{R.ASC}/v1/apps/{app['id']}/inAppPurchasesV2?limit=50", R.fresh_tok())
        for x in iaps.get("data") or []:
            a = x.get("attributes") or {}
            prods.append({"id": a.get("productId"), "state": a.get("state"), "kind": "iap", "asc_id": x["id"]})
        rec["products"] = prods
        print("APPLE_PRODUCTS", pkg, json.dumps(prods), flush=True)
    out["apple"][pkg] = rec
    miss = [l for l, v in (rec.get("locales") or {}).items() if not (v["priv"] and v["terms"])]
    print("APPLE", pkg, rec.get("version"), rec.get("state"), "missing_links", miss, flush=True)
# RevenueCat
RC = "https://api.revenuecat.com/v2"; key = os.environ.get("REVENUECAT_DEV_KEY", "").strip()
def rc_all(path):
    rows, url = [], path
    while url:
        st, d = http("GET", RC + url, key)
        if st >= 400: return rows, st
        rows += d.get("items", [])
        nxt = d.get("next_page"); url = nxt.replace(RC, "") if nxt else None
    return rows, 200
projects, pst = rc_all("/projects?limit=100")
print("RC projects", len(projects), pst, flush=True)
for pr in projects:
    apps, _ = rc_all(f"/projects/{pr['id']}/apps?limit=100")
    hit = [a for a in apps if (a.get("bundle_id") in PRICE_PKGS or a.get("package_name") in PRICE_PKGS)]
    if not hit: continue
    prods, _ = rc_all(f"/projects/{pr['id']}/products?limit=100")
    offs, _ = rc_all(f"/projects/{pr['id']}/offerings?limit=100")
    out["rc"][pr["id"]] = {"name": pr.get("name"),
        "apps": [{"id": a["id"], "type": a.get("type"), "bundle_id": a.get("bundle_id"), "package_name": a.get("package_name")} for a in hit],
        "products": [{"id": p["id"], "store_identifier": p.get("store_identifier"), "app_id": p.get("app_id"),
                      "display_name": p.get("display_name")} for p in prods],
        "offerings": [{"id": o["id"], "lookup_key": o.get("lookup_key"), "is_current": o.get("is_current")} for o in offs]}
    print("RC_HIT", pr["id"], pr.get("name"), json.dumps(out["rc"][pr["id"]])[:3000], flush=True)
Path("omar62-audit.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
print("DONE_OK calls", R.CALLS)
