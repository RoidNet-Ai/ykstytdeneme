#!/usr/bin/env python3
"""omar2-audit #69/#70/#71 + #68 recheck: live audit only (read-only).
Play listings for gov-source apps, pinkwallpaper, travel.packinglist,
virtualsim; Play products for pink/travel; Apple versions/localizations
for pink/travel; RevenueCat projects matching travel/pink packages."""
import json, os, re, sys, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ptok = R.play_token(); assert ptok

GOV = {
 "com.roidnet.nclexrn": ["ncsbn.org"],
 "com.roidnet.pmpprep": ["pmi.org"],
 "com.roidnet.satprep": ["collegeboard.org"],
 "com.roidnet.securityplusprep": ["comptia.org"],
 "com.roidnet.awscloudpractitioner": ["aws.amazon.com"],
 "com.roidnet.asvabprep": ["officialasvab.com"],
 "com.roidnet.ielts": ["ielts.org"],
 "com.roidnet.citizenshiptest": ["uscis.gov"],
 "com.roidnet.ehliyetsinav": ["meb.gov.tr", "osym.gov.tr"],
 "com.roidnet.mileagetracker": ["irs.gov", "gov.uk", "ato.gov.au", "canada.ca", "bundesfinanzministerium.de", "gib.gov.tr"],
 "com.roidnet.smallbusinessdeductions": ["irs.gov"],
 "com.roidnet.toddlerspeech": ["cdc.gov"],
 "com.roidnet.migrainediary": ["nice.org.uk"],
 "com.roidnet.pelvicfloortrainer": ["nice.org.uk"],
}
DIS = re.compile(r"(not affiliated|does not represent|no affiliation|غير تابع|لا يمثل|ليس تابع|bağlı değil|temsil etmez|no está afiliad|nicht verbunden|keine Verbindung|hindi kaanib|walang kaugnayan|संबद्ध नहीं|không liên kết|没有关联|无关联|与.*无关)", re.I)
FULL = {"com.roidnet.pinkwallpaper", "com.roidnet.travel.packinglist",
        "com.roidnet.virtualsim.tempnumber.american"}

def listings(pkg):
    import time
    for attempt in range(6):
        st, edit = http("POST", f"{PB}/{pkg}/edits", ptok, {})
        if st == 200:
            break
        print("EDIT_RETRY", pkg, st, attempt, flush=True)
        time.sleep(10)
    assert st == 200, (pkg, edit)
    eid = edit["id"]
    st, det = http("GET", f"{PB}/{pkg}/edits/{eid}/details", ptok)
    st, lst = http("GET", f"{PB}/{pkg}/edits/{eid}/listings", ptok)
    return eid, det, lst.get("listings") or []

for pkg in list(GOV) + ["com.roidnet.pinkwallpaper", "com.roidnet.travel.packinglist",
                        "com.roidnet.virtualsim.tempnumber.american"]:
    eid, det, items = listings(pkg)
    print("PKG", pkg, "email", det.get("contactEmail"), "locales", [x["language"] for x in items], flush=True)
    for it in items:
        full = it.get("fullDescription") or ""
        low = full.lower()
        src = {d: (d in low) for d in GOV.get(pkg, [])}
        print(" LOC", it["language"], "len", len(full), "src", src, "disclaimer", bool(DIS.search(full)),
              "sub_en", low.count("subscription"), "sub_ar", full.count("اشتراك"),
              "pro", len(re.findall(r"\bpro\b", low)), "plus", len(re.findall(r"\bplus\b", low)),
              "coin", low.count("coin"), "priv", "app-privacy" in full, "terms", "app-terms" in full, flush=True)
        if pkg in FULL:
            print("FULL_BEGIN", pkg, it["language"]); print(full); print("FULL_END", pkg, it["language"], flush=True)
    http("DELETE", f"{PB}/{pkg}/edits/{eid}", ptok)

def us_price(prod):
    out = []
    for po in prod.get("purchaseOptions") or []:
        for cfg in po.get("regionalPricingAndAvailabilityConfigs") or []:
            if cfg.get("regionCode") == "US":
                pr = cfg.get("price") or {}
                out.append((po.get("purchaseOptionId"), po.get("state"),
                            f"{pr.get('currencyCode')} {int(pr.get('units') or 0) + (pr.get('nanos') or 0)/1e9:.2f}",
                            cfg.get("availability")))
    return out

for pkg in ["com.roidnet.pinkwallpaper", "com.roidnet.travel.packinglist"]:
    st, d = http("GET", f"{PB}/{pkg}/subscriptions?pageSize=50", ptok)
    print("PLAY_SUBS", pkg, st, flush=True)
    for prod in d.get("subscriptions") or []:
        plans = []
        for bp in prod.get("basePlans") or []:
            us = None
            for cfg in bp.get("regionalConfigs") or []:
                if cfg.get("regionCode") == "US":
                    pr = cfg.get("price") or {}
                    us = f"{pr.get('currencyCode')} {int(pr.get('units') or 0) + (pr.get('nanos') or 0)/1e9:.2f}"
            plans.append((bp.get("basePlanId"), bp.get("state"), us))
        print(" SUB", prod.get("productId"), prod.get("listings"), plans, flush=True)
    st, d = http("GET", f"{PB}/{pkg}/oneTimeProducts?pageSize=50", ptok)
    print("PLAY_OTP", pkg, st, flush=True)
    for prod in d.get("oneTimeProducts") or []:
        print(" OTP", prod.get("productId"), prod.get("listings"), us_price(prod), flush=True)

tok = R.fresh_tok()
for pkg in ["com.roidnet.pinkwallpaper", "com.roidnet.travel.packinglist"]:
    q = urllib.parse.quote(pkg)
    st, d = http("GET", f"{R.ASC}/v1/apps?filter[bundleId]={q}&limit=5", tok)
    apps = d.get("data") or []
    print("APPLE_APP", pkg, st, [a["id"] for a in apps], flush=True)
    if not apps:
        continue
    app = apps[0]
    st, vs = http("GET", f"{R.ASC}/v1/apps/{app['id']}/appStoreVersions?limit=10", tok)
    for v in vs.get("data") or []:
        a = v["attributes"]
        print(" APPLE_VERSION", v["id"], a.get("versionString"), a.get("appStoreState"), a.get("releaseType"), flush=True)
        st, loc = http("GET", f"{R.ASC}/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=50", tok)
        for l in loc.get("data") or []:
            la = l["attributes"]; desc = la.get("description") or ""
            print("  APPLE_LOC", la.get("locale"), "len", len(desc),
                  "sub", desc.lower().count("subscription"), "sub_ar", desc.count("اشتراك"),
                  "plus", len(re.findall(r"\bplus\b", desc.lower())),
                  "priv", "app-privacy" in desc, "terms", "app-terms" in desc, flush=True)
    st, iaps = http("GET", f"{R.ASC}/v1/apps/{app['id']}/inAppPurchasesV2?limit=50", tok)
    print(" APPLE_IAPS", st, flush=True)
    for x in iaps.get("data") or []:
        a = x["attributes"]
        print("  IAP", a.get("productId"), a.get("inAppPurchaseType"), a.get("state"), a.get("name"), flush=True)
    st, groups = http("GET", f"{R.ASC}/v1/apps/{app['id']}/subscriptionGroups?limit=10", tok)
    print(" APPLE_SUB_GROUPS", st, flush=True)
    for g in groups.get("data") or []:
        st, subs = http("GET", f"{R.ASC}/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50", tok)
        for x in subs.get("data") or []:
            a = x["attributes"]
            print("  ASUB", a.get("productId"), a.get("state"), a.get("name"), a.get("subscriptionPeriod"), flush=True)

# RevenueCat: find projects whose apps match the two packages
rc = os.environ.get("REVENUECAT_DEV_KEY", "").strip()
if rc:
    import urllib.request, urllib.error
    def rc_get(path):
        req = urllib.request.Request("https://api.revenuecat.com" + path,
                                     headers={"Authorization": "Bearer " + rc, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, json.loads(r.read().decode() or "{}")
        except urllib.error.HTTPError as e:
            return e.code, {"error": e.read().decode("utf-8", "replace")[:300]}
    st, d = rc_get("/v2/projects?limit=100")
    print("RC_PROJECTS", st, len(d.get("items") or []), flush=True)
    for p in d.get("items") or []:
        name = (p.get("name") or "").lower()
        if any(k in name for k in ("packing", "travel", "pink")):
            print("RC_PROJECT", p["id"], p.get("name"), flush=True)
            st, apps = rc_get(f"/v2/projects/{p['id']}/apps?limit=50")
            for a in apps.get("items") or []:
                print(" RC_APP", a.get("id"), a.get("type"), a.get("package_name") or a.get("bundle_id"), flush=True)
            st, prods = rc_get(f"/v2/projects/{p['id']}/products?limit=100")
            for x in prods.get("items") or []:
                print(" RC_PRODUCT", x.get("store_identifier"), x.get("app_id"), flush=True)
            st, offs = rc_get(f"/v2/projects/{p['id']}/offerings?limit=50")
            for o in offs.get("items") or []:
                st, pkgs = rc_get(f"/v2/projects/{p['id']}/offerings/{o['id']}/packages?limit=50")
                print(" RC_OFFERING", o.get("lookup_key"), o.get("is_current"),
                      [(x.get("lookup_key")) for x in pkgs.get("items") or []], flush=True)
print("AUDIT_DONE")
