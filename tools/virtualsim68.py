#!/usr/bin/env python3
"""omar2-audit #68 virtualsim: audit (read-only) or apply Play listing rewrite.
Guarded: exact package + contact email. Apply reads NEW_EN/NEW_AR from
tools/virtualsim68_texts.json, PUTs listings, explicit send, read-back."""
import json, sys, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PKG = "com.roidnet.virtualsim.tempnumber.american"
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
mode = sys.argv[1] if len(sys.argv) > 1 else "audit"
assert mode in ("audit", "apply")
ptok = R.play_token(); assert ptok
def play_listings():
    st, edit = http("POST", f"{PB}/{PKG}/edits", ptok, {}); assert st == 200, edit
    eid = edit["id"]
    st, det = http("GET", f"{PB}/{PKG}/edits/{eid}/details", ptok)
    st2, lst = http("GET", f"{PB}/{PKG}/edits/{eid}/listings", ptok)
    return eid, det, lst.get("listings") or []
eid, det, items = play_listings()
print("DETAILS", json.dumps(det, ensure_ascii=False))
assert det.get("contactEmail") == "info@roidnet.com", det.get("contactEmail")
for it in items:
    print("LISTING", it["language"], "title=", it.get("title"), "short=", it.get("shortDescription"))
    print("FULL_BEGIN", it["language"]); print(it.get("fullDescription") or ""); print("FULL_END", it["language"])
if mode == "audit":
    http("DELETE", f"{PB}/{PKG}/edits/{eid}", ptok)
    st, d = http("GET", f"{PB}/{PKG}/oneTimeProducts?pageSize=50", ptok)
    print("PLAY oneTimeProducts", st)
    for prod in d.get("oneTimeProducts") or []:
        us = None; state = None
        for po in prod.get("purchaseOptions") or []:
            state = po.get("state")
            for cfg in po.get("regionalPricingAndAvailabilityConfigs") or []:
                if cfg.get("regionCode") == "US":
                    pr = cfg.get("price") or {}
                    us = f"{pr.get('currencyCode')} {int(pr.get('units') or 0) + (pr.get('nanos') or 0)/1e9:.2f} {cfg.get('availability')}"
        print("PRODUCT", prod.get("productId"), prod.get("listings"), "state", state, "US", us)
    st, d = http("GET", f"{PB}/{PKG}/subscriptions?pageSize=50", ptok)
    print("PLAY subscriptions", st, json.dumps(d)[:300])
    # Apple
    tok = R.fresh_tok()
    q = urllib.parse.quote(PKG)
    st, d = http("GET", f"{R.ASC}/v1/apps?filter[bundleId]={q}&limit=5", tok)
    print("APPLE_APP", st, json.dumps(d, ensure_ascii=False)[:2000])
    apps = d.get("data") or []
    if apps:
        app = apps[0]
        st, vs = http("GET", f"{R.ASC}/v1/apps/{app['id']}/appStoreVersions?limit=10", tok)
        for v in vs.get("data") or []:
            a = v["attributes"]; print("APPLE_VERSION", v["id"], a.get("versionString"), a.get("appStoreState"), a.get("releaseType"))
            st, loc = http("GET", f"{R.ASC}/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=50", tok)
            for l in loc.get("data") or []:
                la = l["attributes"]
                print("APPLE_LOC", la.get("locale"), "name=", la.get("name"), "subtitle=", la.get("subtitle"))
                print("APPLE_DESC_BEGIN", la.get("locale")); print(la.get("description") or ""); print("APPLE_DESC_END", la.get("locale"))
                print("APPLE_PROMO", la.get("promotionalText"), "KEYWORDS", la.get("keywords"), "SUPPORT", la.get("supportUrl"), "MARKETING", la.get("marketingUrl"))
        st, iaps = http("GET", f"{R.ASC}/v1/apps/{app['id']}/inAppPurchasesV2?limit=50", tok)
        print("APPLE_IAPS", st)
        for x in iaps.get("data") or []:
            print("IAP", x["id"], json.dumps(x["attributes"], ensure_ascii=False))
            st, loc = http("GET", f"{R.ASC}/v1/inAppPurchases/{x['id']}/inAppPurchaseLocalizations?limit=50", tok)
            print("IAP_LOC_COUNT", x["id"], len(loc.get("data") or []))
            for l in loc.get("data") or []:
                print("IAP_LOC", json.dumps(l["attributes"], ensure_ascii=False))
    print("AUDIT_DONE")
else:
    texts = json.loads((Path(__file__).parent / "virtualsim68_texts.json").read_text())
    changed = []
    for it in items:
        lang = it["language"]; new = texts.get(lang) or texts.get(lang[:2])
        assert new, lang
        assert len(new) <= 4000, (lang, len(new))
        if new != (it.get("fullDescription") or ""):
            body = {"language": lang, "title": it.get("title"),
                    "shortDescription": it.get("shortDescription"), "fullDescription": new}
            st, d = http("PUT", f"{PB}/{PKG}/edits/{eid}/listings/{lang}", ptok, body)
            print("PUT", lang, st, len(new)); assert st == 200, d
            changed.append(lang)
    print("CHANGED", changed)
    if not changed:
        http("DELETE", f"{PB}/{PKG}/edits/{eid}", ptok); print("NOCHANGE"); sys.exit(0)
    st, d = http("POST", f"{PB}/{PKG}/edits/{eid}:validate", ptok, {})
    print("VALIDATE", st); assert st == 200, d
    st, d = http("POST", f"{PB}/{PKG}/edits/{eid}:commit?changesNotSentForReview=false", ptok, {})
    print("COMMIT_SEND", st, json.dumps(d)[:500]); assert st == 200, d
    eid2, det2, items2 = play_listings()
    ok = True
    for it in items2:
        full = it.get("fullDescription") or ""
        want = texts.get(it["language"]) or texts.get(it["language"][:2])
        match = full == want
        print("READBACK", it["language"], "len", len(full), "exact", match,
              "priv", "app-privacy" in full, "terms", "app-terms" in full,
              "support", "info@roidnet.com" in full,
              "coin_en", full.lower().count("coin"), "coin_ar", full.count("عمل"))
        ok = ok and match
    http("DELETE", f"{PB}/{PKG}/edits/{eid2}", ptok)
    assert ok, "readback mismatch"
    print("APPLY_DONE_OK")
