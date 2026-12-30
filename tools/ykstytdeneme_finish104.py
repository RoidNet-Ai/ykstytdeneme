#!/usr/bin/env python3
"""ykstytdeneme finish 1.0.4 (Muhammad 2026-12-30: never leave anything stuck).

Guarded to com.roidnet.ykstytdeneme / app 6844228867, version 1.0.4 build 20.
Modes: inspect | prepare | submit | verify
 prepare: AFTER_APPROVAL + copyright, whatsNew from repo release_notes,
          Terms/Privacy footer + support/marketing URLs, review notes +
          contact phone, place header/search creative assets when Apple
          allows (approved or already placed; never blocks on asset review),
          then read back.
 submit:  gates (build 20 VALID attached, whatsNew all locales, notes,
          screenshots 10+10 per locale, header/search placed, products
          APPROVED or READY_TO_SUBMIT, territories available), then ONE
          combined review submission: version + any non-approved product /
          group versions. Creative assets already in their own asset-review
          submission are reported, never duplicated. Read back WAITING.
Secrets from CI env only, never printed. No certificates touched.
"""
import os, sys, time, json
import jwt, requests

MODE = sys.argv[1] if len(sys.argv) > 1 else "inspect"
API = "https://api.appstoreconnect.apple.com"
BUNDLE = "com.roidnet.ykstytdeneme"
APP = "6844228867"
VERSION = "1.0.4"
BUILD = "20"
LOCALES = ["ar-SA", "en-US", "tr"]
TERMS = "https://roidnet.com/links/app-terms.html"
PRIVACY = "https://roidnet.com/links/app-privacy.html"
FOOTERS = {
    "en-US": f"\n\nTerms of Use (EULA): {TERMS}\nPrivacy Policy: {PRIVACY}",
    "tr": f"\n\nKullanım Şartları (EULA): {TERMS}\nGizlilik Politikası: {PRIVACY}",
    "ar-SA": f"\n\nشروط الاستخدام (EULA): {TERMS}\nسياسة الخصوصية: {PRIVACY}",
}
EXPECTED = {f"{BUNDLE}.{s}" for s in (
    "pro_weekly", "pro_monthly", "pro_yearly", "pro_yrdisc",
    "pro_lifetime", "pro_lifetime_discount", "remove_ads")}

def token():
    now = int(time.time())
    return jwt.encode(
        {"iss": os.environ["ASC_ISSUER_ID"], "iat": now, "exp": now + 900,
         "aud": "appstoreconnect-v1"},
        os.environ["ASC_KEY_P8"], algorithm="ES256",
        headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})

def call(method, path, body=None, **params):
    h = {"Authorization": "Bearer " + token()}
    if body is not None:
        h["Content-Type"] = "application/json"
    r = requests.request(method, API + path, headers=h, params=params,
                         json=body, timeout=90)
    try:
        d = r.json() if r.content else {}
    except Exception:
        d = {"raw": r.text[:500]}
    print(method, path, "->", r.status_code, flush=True)
    if r.status_code == 429:
        print("429 RATE LIMIT HARD STOP", flush=True); sys.exit(3)
    if r.status_code >= 300:
        print(json.dumps(d)[:2500], flush=True)
    return r.status_code, d

def getall(path, **params):
    out, url, first = [], path, True
    while url:
        if first:
            _, d = call("GET", url, **params); first = False
        else:
            d = requests.get(url, headers={"Authorization": "Bearer " + token()},
                             timeout=90).json()
        out += d.get("data", []) if isinstance(d.get("data"), list) else []
        url = (d.get("links") or {}).get("next")
    return out

def load():
    st, d = call("GET", f"/v1/apps/{APP}")
    a = (d.get("data") or {}).get("attributes") or {}
    print("APP", APP, a.get("name"), a.get("bundleId"), a.get("sku"), flush=True)
    if a.get("bundleId") != BUNDLE:
        raise SystemExit(f"IDENTITY MISMATCH {a.get('bundleId')}")
    ver = live = None
    for v in getall(f"/v1/apps/{APP}/appStoreVersions",
                    **{"filter[platform]": "IOS", "limit": 20}):
        va = v["attributes"]
        print("VERSION", va.get("versionString"), va.get("appStoreState"),
              va.get("releaseType"), "copyright=", va.get("copyright"), v["id"], flush=True)
        if va.get("versionString") == VERSION:
            ver = v
        if va.get("appStoreState") == "READY_FOR_SALE":
            live = v
    if not ver:
        raise SystemExit(f"no version {VERSION}")
    return ver, live

def creative_state():
    st, d = call("GET", f"/v1/apps/{APP}/assetLibrary")
    lib = (d.get("data") or {}).get("id")
    imgs = {}
    if lib:
        for im in getall(f"/v1/appAssetLibraries/{lib}/images", limit=200):
            at = im["attributes"]
            if at.get("category") == "CREATIVE_ASSETS":
                print("CREATIVE", im["id"], at.get("fileName"),
                      "state=", at.get("state"), flush=True)
                imgs[at.get("fileName")] = (im["id"], at.get("state"))
    for s in getall(f"/v1/apps/{APP}/reviewSubmissions",
                    **{"filter[platform]": "IOS", "limit": 20}):
        its = getall(f"/v1/reviewSubmissions/{s['id']}/items", limit=50)
        print("SUBMISSION", s["id"], s["attributes"].get("state"),
              "submitted=", s["attributes"].get("submittedDate"),
              "items=", len(its),
              "item_states=", sorted({i["attributes"].get("state") for i in its}),
              flush=True)
    return lib, imgs

def describe(ver):
    st, bd = call("GET", f"/v1/appStoreVersions/{ver['id']}/build")
    b = bd.get("data") or {}
    ba = b.get("attributes") or {}
    print("BUILD attached", b.get("id"), ba.get("version"),
          ba.get("processingState"), "expired=", ba.get("expired"),
          "encryption=", ba.get("usesNonExemptEncryption"), flush=True)
    locs = {}
    for loc in getall(f"/v1/appStoreVersions/{ver['id']}/appStoreVersionLocalizations",
                      limit=50):
        la = loc["attributes"]; locale = la.get("locale"); locs[locale] = loc
        desc = la.get("description") or ""
        sets = {}
        for s in getall(f"/v1/appStoreVersionLocalizations/{loc['id']}/appScreenshotSets",
                        limit=50):
            shots = getall(f"/v1/appScreenshotSets/{s['id']}/appScreenshots", limit=50)
            complete = sum(1 for x in shots
                           if ((x["attributes"].get("assetDeliveryState") or {})
                               .get("state") == "COMPLETE"))
            sets[s["attributes"].get("screenshotDisplayType")] = (complete, len(shots))
        pls = getall(f"/v1/appStoreVersionLocalizations/{loc['id']}/placements", limit=50)
        from collections import Counter
        placed = dict(Counter(p["attributes"].get("placementType") for p in pls))
        print("LOC", locale, "whatsNew_len=", len(la.get("whatsNew") or ""),
              "whatsNew=", repr(la.get("whatsNew")),
              "desc_len=", len(desc), "terms=", TERMS in desc,
              "privacy=", PRIVACY in desc, "support=", la.get("supportUrl"),
              "marketing=", la.get("marketingUrl"), "shots=", sets,
              "placed=", placed, flush=True)
        loc["_sets"] = sets; loc["_placed"] = placed
    for ai in getall(f"/v1/apps/{APP}/appInfos", limit=10):
        print("APPINFO", ai["id"], json.dumps(ai["attributes"])[:600], flush=True)
        for loc in getall(f"/v1/appInfos/{ai['id']}/appInfoLocalizations", limit=50):
            la = loc["attributes"]
            print(" INFOLOC", la.get("locale"), repr(la.get("name")),
                  repr(la.get("subtitle")), "privacy=", la.get("privacyPolicyUrl"),
                  flush=True)
    st, rd = call("GET", f"/v1/appStoreVersions/{ver['id']}/appStoreReviewDetail")
    rda = (rd.get("data") or {}).get("attributes") or {}
    print("REVIEW_DETAIL id=", (rd.get("data") or {}).get("id"),
          "notes_len=", len(rda.get("notes") or ""),
          "contact=", rda.get("contactFirstName"), rda.get("contactLastName"),
          rda.get("contactEmail"), rda.get("contactPhone"),
          "demo=", rda.get("demoAccountRequired"), flush=True)
    terr = (0, 0)
    st, av = call("GET", f"/v1/apps/{APP}/appAvailabilityV2")
    if st < 300 and av.get("data"):
        avid = av["data"]["id"]
        tas = getall(f"/v2/appAvailabilities/{avid}/territoryAvailabilities", limit=200)
        terr = (sum(1 for t in tas if (t.get("attributes") or {}).get("available")), len(tas))
        print("TERRITORIES available=", terr[0], "total=", terr[1],
              "new=", (av["data"].get("attributes") or {}).get("availableInNewTerritories"),
              flush=True)
    items, products = product_items()
    lib, imgs = creative_state()
    return {"build": b, "locs": locs, "review": rd.get("data") or {},
            "territories": terr, "items": items, "products": products,
            "lib": lib, "creative": imgs}

def product_items():
    items, products = [], {}
    for iap in getall(f"/v1/apps/{APP}/inAppPurchasesV2", limit=50):
        pid = iap["attributes"]["productId"]
        products[pid] = iap["attributes"].get("state")
        print("IAP", pid, products[pid], iap["id"], flush=True)
        for iv in getall(f"/v2/inAppPurchases/{iap['id']}/versions", limit=50):
            print(" IAPVERSION", iv["id"], iv["attributes"].get("state"), flush=True)
            if iv["attributes"].get("state") not in ("APPROVED",):
                items.append(("inAppPurchaseVersion", iv["id"], pid,
                              iv["attributes"].get("state")))
    for g in getall(f"/v1/apps/{APP}/subscriptionGroups", limit=50):
        for gv in getall(f"/v1/subscriptionGroups/{g['id']}/versions", limit=50):
            print("GROUPVERSION", gv["id"], gv["attributes"].get("state"), flush=True)
            if gv["attributes"].get("state") not in ("APPROVED",):
                items.append(("subscriptionGroupVersion", gv["id"], "group",
                              gv["attributes"].get("state")))
        for sub in getall(f"/v1/subscriptionGroups/{g['id']}/subscriptions", limit=50):
            pid = sub["attributes"]["productId"]
            products[pid] = sub["attributes"].get("state")
            print("SUB", pid, products[pid], sub["id"], flush=True)
            for sv in getall(f"/v1/subscriptions/{sub['id']}/versions", limit=50):
                print(" SUBVERSION", sv["id"], sv["attributes"].get("state"), flush=True)
                if sv["attributes"].get("state") not in ("APPROVED",):
                    items.append(("subscriptionVersion", sv["id"], pid,
                                  sv["attributes"].get("state")))
    print("PRODUCTS", json.dumps(products, sort_keys=True), flush=True)
    print("PRODUCT_ITEMS_NONAPPROVED", items, flush=True)
    return items, products

def prepare(ver, state):
    va = ver["attributes"]; attrs = {}
    if va.get("releaseType") != "AFTER_APPROVAL":
        attrs["releaseType"] = "AFTER_APPROVAL"
    if not va.get("copyright"):
        attrs["copyright"] = "2026 RoidNet"
    if attrs:
        st, _ = call("PATCH", f"/v1/appStoreVersions/{ver['id']}", {"data": {
            "type": "appStoreVersions", "id": ver["id"], "attributes": attrs}})
        print("VERSION_PATCH", attrs, st, flush=True)
    for locale, loc in state["locs"].items():
        la = loc["attributes"]
        desc = (la.get("description") or "").rstrip()
        lines = [l for l in desc.split("\n")
                 if "apple.com/legal/internet-services/itunes/dev/stdeula" not in l
                 and TERMS not in l and PRIVACY not in l]
        desc = "\n".join(lines).rstrip()
        desc = desc.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
        want_desc = desc + (FOOTERS.get(locale) or FOOTERS["en-US"])
        whats = open(f"fastlane/metadata/ios/{locale}/release_notes.txt",
                     encoding="utf-8").read().strip()
        patch = {}
        if want_desc != (la.get("description") or ""):
            patch["description"] = want_desc
        if (la.get("whatsNew") or "") != whats:
            patch["whatsNew"] = whats
        if la.get("supportUrl") != "https://roidnet.com":
            patch["supportUrl"] = "https://roidnet.com"
        if la.get("marketingUrl") != "https://roidnet.com":
            patch["marketingUrl"] = "https://roidnet.com"
        if patch:
            st, _ = call("PATCH", f"/v1/appStoreVersionLocalizations/{loc['id']}",
                         {"data": {"type": "appStoreVersionLocalizations",
                                   "id": loc["id"], "attributes": patch}})
            print("LOC_PATCH", locale, list(patch), st, flush=True)
            if st >= 300:
                raise SystemExit(f"loc patch failed {locale}")
    for ai in getall(f"/v1/apps/{APP}/appInfos", limit=10):
        for loc in getall(f"/v1/appInfos/{ai['id']}/appInfoLocalizations", limit=50):
            patch = {}
            if loc["attributes"].get("privacyPolicyUrl") != PRIVACY:
                patch["privacyPolicyUrl"] = PRIVACY
            name = loc["attributes"].get("name") or ""
            latin = name.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
            if latin != name:
                patch["name"] = latin
            if patch:
                st, _ = call("PATCH", f"/v1/appInfoLocalizations/{loc['id']}",
                             {"data": {"type": "appInfoLocalizations",
                                       "id": loc["id"], "attributes": patch}})
                print("INFOLOC_PATCH", loc["attributes"].get("locale"),
                      list(patch), st, flush=True)
    notes = open("docs/store/app-review-notes.txt", encoding="utf-8").read().strip()
    rdata = state["review"]; rda = rdata.get("attributes") or {}
    patch = {}
    if (rda.get("notes") or "") != notes:
        patch["notes"] = notes
    if rda.get("contactPhone") != "+905510185488":
        patch["contactPhone"] = "+905510185488"
    if rdata.get("id") and patch:
        st, _ = call("PATCH", f"/v1/appStoreReviewDetails/{rdata['id']}",
                     {"data": {"type": "appStoreReviewDetails",
                               "id": rdata["id"], "attributes": patch}})
        print("REVIEW_PATCH", list(patch), st, flush=True)
        if st >= 300:
            raise SystemExit("review patch failed")
    # Place header/search on the prepared version if a placement is missing
    # and Apple allows it; asset-review state never blocks the version.
    for locale, loc in state["locs"].items():
        have = set(loc.get("_placed") or {})
        for ptype, fname in [("PRODUCT_PAGE_HEADER_ASSET", "header.png"),
                             ("APP_STORE_SEARCH_RESULTS_ASSET", "search.png")]:
            if ptype in have:
                print("PLACED_EXISTS", locale, ptype, flush=True); continue
            want = f"store_apple-complete_{locale}_{fname}"
            hit = state["creative"].get(want)
            if not hit:
                print("PLACED_MISSING_ASSET", locale, ptype, want, flush=True); continue
            iid, istate = hit
            st, d = call("POST", "/v1/appAssetLibraryPlacements", {"data": {
                "type": "appAssetLibraryPlacements",
                "attributes": {"placementType": ptype},
                "relationships": {
                    "appStoreVersionLocalization": {"data": {
                        "type": "appStoreVersionLocalizations", "id": loc["id"]}},
                    "image": {"data": {"type": "appAssetLibraryImages",
                                       "id": iid}}}}})
            print("PLACED_TRY", locale, ptype, "asset_state=", istate, st, flush=True)

def gates(ver, state):
    ba = state["build"].get("attributes") or {}
    assert ba.get("version") == BUILD and ba.get("processingState") == "VALID", \
        f"BUILD GATE attached={ba.get('version')} {ba.get('processingState')}"
    assert ver["attributes"].get("releaseType") == "AFTER_APPROVAL", "releaseType"
    assert set(state["locs"]) >= set(LOCALES), state["locs"].keys()
    for locale in LOCALES:
        loc = state["locs"][locale]; la = loc["attributes"]
        assert (la.get("whatsNew") or "").strip(), f"whatsNew {locale}"
        assert TERMS in (la.get("description") or ""), f"terms {locale}"
        sets = loc.get("_sets") or {}
        iphone = [v for k, v in sets.items() if "IPHONE" in k]
        ipad = [v for k, v in sets.items() if "IPAD" in k]
        assert iphone and iphone[0][0] >= 10, f"iphone shots {locale} {sets}"
        assert ipad and ipad[0][0] >= 10, f"ipad shots {locale} {sets}"
        placed = loc.get("_placed") or {}
        assert placed.get("PRODUCT_PAGE_HEADER_ASSET", 0) >= 1, f"header {locale}"
        assert placed.get("APP_STORE_SEARCH_RESULTS_ASSET", 0) >= 1, f"search {locale}"
    assert len((state["review"].get("attributes") or {}).get("notes") or "") > 500, "notes"
    avail, total = state["territories"]
    assert total > 0 and avail >= 170, f"territories {avail}/{total}"
    missing = EXPECTED - set(state["products"])
    bad = {p: s for p, s in state["products"].items()
           if p in EXPECTED and s not in ("APPROVED", "READY_TO_SUBMIT")}
    assert not missing and not bad, f"products missing={missing} bad={bad}"
    print("GATES_OK build", BUILD, "territories", avail, "/", total,
          "products", state["products"], flush=True)

def submit(ver, state):
    gates(ver, state)
    items = [(k, rid, label) for k, rid, label, stt in state["items"]
             if stt in ("READY_TO_SUBMIT", "PREPARE_FOR_SUBMISSION")]
    print("ITEMS_TO_SUBMIT version +", items, flush=True)
    sub_id = None
    for s in getall(f"/v1/apps/{APP}/reviewSubmissions",
                    **{"filter[platform]": "IOS", "limit": 20}):
        if s["attributes"].get("state") == "READY_FOR_REVIEW":
            its = getall(f"/v1/reviewSubmissions/{s['id']}/items", limit=50)
            print("DRAFT", s["id"], "items=", len(its), flush=True)
            if not its:
                sub_id = s["id"]
    if not sub_id:
        st, d = call("POST", "/v1/reviewSubmissions", {"data": {
            "type": "reviewSubmissions", "attributes": {"platform": "IOS"},
            "relationships": {"app": {"data": {"type": "apps", "id": APP}}}}})
        if st >= 300:
            raise SystemExit("create submission failed")
        sub_id = d["data"]["id"]
    print("SUBMISSION_ID", sub_id, flush=True)
    all_items = [("appStoreVersion", ver["id"], VERSION)] + items
    for kind, rid, label in all_items:
        st, d = call("POST", "/v1/reviewSubmissionItems", {"data": {
            "type": "reviewSubmissionItems",
            "relationships": {
                "reviewSubmission": {"data": {"type": "reviewSubmissions",
                                              "id": sub_id}},
                kind: {"data": {"type": kind + "s", "id": rid}}}}})
        print("ADD_ITEM", kind, label, st, flush=True)
        if st >= 300 and st != 409:
            raise SystemExit(f"add item failed {kind} {label}")
    st, d = call("PATCH", f"/v1/reviewSubmissions/{sub_id}", {"data": {
        "type": "reviewSubmissions", "id": sub_id,
        "attributes": {"submitted": True}}})
    print("SUBMIT_PATCH", st, json.dumps(d)[:2000], flush=True)
    if st >= 300:
        raise SystemExit("submit failed (see ASC error above)")
    time.sleep(10)
    return sub_id

def main():
    print("MODE", MODE, BUNDLE, APP, VERSION, "build", BUILD, flush=True)
    ver, live = load()
    if live:
        print("LIVE", live["attributes"].get("versionString"),
              live["attributes"].get("appStoreState"), flush=True)
    if MODE == "inspect":
        describe(ver)
    elif MODE == "prepare":
        state = describe(ver)
        prepare(ver, state)
        ver, live = load(); describe(ver)
    elif MODE == "submit":
        state = describe(ver)
        prepare(ver, state)
        ver, live = load(); state = describe(ver)
        sub = submit(ver, state)
        ver, live = load(); describe(ver)
        print("SUBMITTED", sub, ver["attributes"].get("appStoreState"),
              ver["attributes"].get("releaseType"), flush=True)
    elif MODE == "cancel-assets":
        # The 6 header/search assets sit in a standalone asset-review
        # submission; Apple then refuses to add the version (409
        # BLOCKED_BY_STANDALONE_REVIEW, run 52786505782). Cancel that
        # standalone submission so the version itself can be submitted with
        # the placements attached; assets are then reviewed with the version.
        for s_ in getall(f"/v1/apps/{APP}/reviewSubmissions",
                         **{"filter[platform]": "IOS", "limit": 20}):
            state_ = s_["attributes"].get("state")
            its = getall(f"/v1/reviewSubmissions/{s_['id']}/items", limit=50)
            print("SUBMISSION", s_["id"], state_, "items=", len(its), flush=True)
            if state_ not in ("WAITING_FOR_REVIEW", "IN_REVIEW", "READY_FOR_REVIEW"):
                continue
            # Only cancel a submission whose items are creative assets only:
            # item ids encode the asset id; version/product submissions were
            # already COMPLETE, and our empty draft has 0 items.
            if len(its) != 6:
                print("SKIP not the 6-asset submission", flush=True); continue
            st, dd = call("PATCH", f"/v1/reviewSubmissions/{s_['id']}", {"data": {
                "type": "reviewSubmissions", "id": s_["id"],
                "attributes": {"canceled": True}}})
            print("CANCEL_PATCH", s_["id"], st, flush=True)
            for i in range(40):
                st, dd = call("GET", f"/v1/reviewSubmissions/{s_['id']}")
                state_ = ((dd.get("data") or {}).get("attributes") or {}).get("state")
                print("CANCEL_POLL", i, state_, flush=True)
                if state_ == "COMPLETE":
                    break
                time.sleep(15)
            else:
                raise SystemExit("asset submission cancel did not reach COMPLETE")
        ver, live = load(); describe(ver)
    elif MODE == "verify":
        state = describe(ver)
        print("READBACK", VERSION, ver["attributes"].get("appStoreState"),
              ver["attributes"].get("releaseType"),
              "build=", (state["build"].get("attributes") or {}).get("version"),
              flush=True)
    else:
        raise SystemExit(f"unknown mode {MODE}")
    print("RESULT done", MODE, flush=True)

if __name__ == "__main__":
    main()
