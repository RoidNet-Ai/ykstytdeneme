#!/usr/bin/env python3
"""ykstytdeneme Apple rejection fix (2026-12-29): 2.1(b) products not
submitted, 2.1 ATT framework linked, 3.1.2(c) Terms EULA link missing.

Modes:
  inspect  read-only full state (version, build, locales, shots, notes,
           products + versions, submissions, availability, app info)
  cancel   cancel the UNRESOLVED_ISSUES submission, wait until COMPLETE
  prepare  metadata: Terms/Privacy footer in every locale description,
           support/marketing/privacy URLs, copyright, AFTER_APPROVAL,
           App Review notes + contact phone; then read back
  submit   ONE combined submission: version + 7 product versions +
           subscription group version; assert build 19 VALID attached and
           every product READY_TO_SUBMIT first; read back after
  verify   read-only independent read-back of submission + items

Guarded to com.roidnet.ykstytdeneme / app 6844228867 only. Secrets from CI
env only, never printed. No certificates touched.
"""
import os, sys, time, json
import jwt, requests

MODE = sys.argv[1] if len(sys.argv) > 1 else "inspect"
API = "https://api.appstoreconnect.apple.com"
BUNDLE = "com.roidnet.ykstytdeneme"
APP = "6844228867"
VERSION = "1.0.3"
BUILD = "19"
TERMS = "https://roidnet.com/links/app-terms.html"
PRIVACY = "https://roidnet.com/links/app-privacy.html"
FOOTERS = {
    "en-US": f"\n\nTerms of Use (EULA): {TERMS}\nPrivacy Policy: {PRIVACY}",
    "tr": f"\n\nKullanım Şartları (EULA): {TERMS}\nGizlilik Politikası: {PRIVACY}",
    "ar-SA": f"\n\nشروط الاستخدام (EULA): {TERMS}\nسياسة الخصوصية: {PRIVACY}",
}
EXPECTED_PRODUCTS = {
    f"{BUNDLE}.{s}" for s in (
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
    if r.status_code >= 300:
        print(json.dumps(d)[:2500], flush=True)
    return r.status_code, d


def getall(path, **params):
    out, url, first = [], path, True
    while url:
        if first:
            _, d = call("GET", url, **params)
            first = False
        else:
            d = requests.get(url, headers={"Authorization": "Bearer " + token()},
                             timeout=90).json()
        out += d.get("data", []) if isinstance(d.get("data"), list) else []
        url = (d.get("links") or {}).get("next")
    return out


def load():
    st, d = call("GET", f"/v1/apps/{APP}")
    app = d.get("data") or {}
    a = app.get("attributes") or {}
    print("APP", APP, a.get("name"), a.get("bundleId"), a.get("sku"))
    if a.get("bundleId") != BUNDLE:
        raise SystemExit(f"IDENTITY MISMATCH {a.get('bundleId')}")
    ver = None
    for v in getall(f"/v1/apps/{APP}/appStoreVersions",
                    **{"filter[platform]": "IOS", "limit": 20}):
        va = v["attributes"]
        print("VERSION", va.get("versionString"), va.get("appStoreState"),
              va.get("releaseType"), "copyright=", va.get("copyright"), v["id"])
        if va.get("versionString") == VERSION:
            ver = v
    if not ver:
        raise SystemExit(f"no version {VERSION}")
    return ver


def describe(ver):
    st, bd = call("GET", f"/v1/appStoreVersions/{ver['id']}/build")
    b = bd.get("data") or {}
    ba = b.get("attributes") or {}
    print("BUILD attached", b.get("id"), ba.get("version"),
          ba.get("processingState"), "expired=", ba.get("expired"),
          "encryption=", ba.get("usesNonExemptEncryption"))
    for loc in getall(f"/v1/appStoreVersions/{ver['id']}/appStoreVersionLocalizations",
                      **{"limit": 50}):
        la = loc["attributes"]
        desc = la.get("description") or ""
        sets = getall(f"/v1/appStoreVersionLocalizations/{loc['id']}/appScreenshotSets",
                      **{"limit": 50})
        summary = []
        for s in sets:
            shots = getall(f"/v1/appScreenshotSets/{s['id']}/appScreenshots",
                           **{"limit": 50})
            complete = sum(1 for x in shots
                           if ((x["attributes"].get("assetDeliveryState") or {})
                               .get("state") == "COMPLETE"))
            summary.append(
                f"{s['attributes'].get('screenshotDisplayType')}:{complete}/{len(shots)}")
        print("LOC", la.get("locale"), "desc_len=", len(desc),
              "terms=", TERMS in desc, "privacy=", PRIVACY in desc,
              "support=", la.get("supportUrl"), "marketing=", la.get("marketingUrl"),
              "shots=", summary)
    for ai in getall(f"/v1/apps/{APP}/appInfos", **{"limit": 10}):
        print("APPINFO", ai["id"], json.dumps(ai["attributes"])[:1200])
        st, cat = call("GET", f"/v1/appInfos/{ai['id']}/primaryCategory")
        print(" CATEGORY", (cat.get("data") or {}).get("id"))
        st, age = call("GET", f"/v1/appInfos/{ai['id']}/ageRatingDeclaration")
        print(" AGE", json.dumps((age.get("data") or {}).get("attributes"))[:800])
        for loc in getall(f"/v1/appInfos/{ai['id']}/appInfoLocalizations",
                          **{"limit": 50}):
            la = loc["attributes"]
            print(" INFOLOC", la.get("locale"), la.get("name"),
                  "privacy=", la.get("privacyPolicyUrl"))
    st, rd = call("GET", f"/v1/appStoreVersions/{ver['id']}/appStoreReviewDetail")
    rda = (rd.get("data") or {}).get("attributes") or {}
    print("REVIEW_DETAIL id=", (rd.get("data") or {}).get("id"),
          "notes_len=", len(rda.get("notes") or ""),
          "contact=", rda.get("contactFirstName"), rda.get("contactLastName"),
          rda.get("contactEmail"), rda.get("contactPhone"),
          "demo=", rda.get("demoAccountRequired"))
    st, av = call("GET", f"/v1/apps/{APP}/appAvailabilityV2")
    if st < 300 and av.get("data"):
        avid = av["data"]["id"]
        tas = getall(f"/v2/appAvailabilities/{avid}/territoryAvailabilities",
                     **{"limit": 200})
        print("TERRITORIES total=", len(tas), "available=",
              sum(1 for t in tas if (t.get("attributes") or {}).get("available")),
              "new=", (av["data"].get("attributes") or {})
              .get("availableInNewTerritories"))
    items, products = product_items()
    for s in getall(f"/v1/apps/{APP}/reviewSubmissions",
                    **{"filter[platform]": "IOS", "limit": 20}):
        sa = s["attributes"]
        its = getall(f"/v1/reviewSubmissions/{s['id']}/items", **{
            "limit": 50,
            "include": "appStoreVersion,inAppPurchaseVersion,"
                       "subscriptionVersion,subscriptionGroupVersion"})
        print("SUBMISSION", s["id"], sa.get("state"),
              "submitted=", sa.get("submittedDate"), "items=", len(its))
    return b, items, products


def product_items():
    items, products = [], {}
    for iap in getall(f"/v1/apps/{APP}/inAppPurchasesV2", **{"limit": 50}):
        pid = iap["attributes"]["productId"]
        products[pid] = iap["attributes"].get("state")
        print("IAP", pid, iap["attributes"].get("state"), iap["id"])
        for iv in getall(f"/v2/inAppPurchases/{iap['id']}/versions",
                         **{"limit": 50}):
            print(" IAPVERSION", iv["id"], iv["attributes"].get("state"))
            if iv["attributes"].get("state") not in ("APPROVED",):
                items.append(("inAppPurchaseVersion", iv["id"], pid))
    for g in getall(f"/v1/apps/{APP}/subscriptionGroups", **{"limit": 50}):
        for gv in getall(f"/v1/subscriptionGroups/{g['id']}/versions",
                         **{"limit": 50}):
            print("GROUPVERSION", gv["id"], gv["attributes"].get("state"))
            if gv["attributes"].get("state") not in ("APPROVED",):
                items.append(("subscriptionGroupVersion", gv["id"], "group"))
        for sub in getall(f"/v1/subscriptionGroups/{g['id']}/subscriptions",
                          **{"limit": 50}):
            pid = sub["attributes"]["productId"]
            products[pid] = sub["attributes"].get("state")
            print("SUB", pid, sub["attributes"].get("state"), sub["id"])
            for sv in getall(f"/v1/subscriptions/{sub['id']}/versions",
                             **{"limit": 50}):
                print(" SUBVERSION", sv["id"], sv["attributes"].get("state"))
                if sv["attributes"].get("state") not in ("APPROVED",):
                    items.append(("subscriptionVersion", sv["id"], pid))
    print("PRODUCTS", json.dumps(products, sort_keys=True))
    return items, products


def cancel():
    for s in getall(f"/v1/apps/{APP}/reviewSubmissions",
                    **{"filter[platform]": "IOS", "limit": 20}):
        state = s["attributes"].get("state")
        print("SUBMISSION", s["id"], state)
        if state != "UNRESOLVED_ISSUES":
            continue
        st, d = call("PATCH", f"/v1/reviewSubmissions/{s['id']}", {"data": {
            "type": "reviewSubmissions", "id": s["id"],
            "attributes": {"canceled": True}}})
        print("CANCEL_PATCH", s["id"], st)
        for i in range(40):
            st, d = call("GET", f"/v1/reviewSubmissions/{s['id']}")
            state = ((d.get("data") or {}).get("attributes") or {}).get("state")
            print("CANCEL_POLL", i, state)
            if state == "COMPLETE":
                break
            time.sleep(15)
        else:
            raise SystemExit("cancel did not reach COMPLETE")


def prepare(ver):
    va = ver["attributes"]
    attrs = {}
    if va.get("releaseType") != "AFTER_APPROVAL":
        attrs["releaseType"] = "AFTER_APPROVAL"
    if not va.get("copyright"):
        attrs["copyright"] = "2026 RoidNet"
    if attrs:
        st, _ = call("PATCH", f"/v1/appStoreVersions/{ver['id']}", {"data": {
            "type": "appStoreVersions", "id": ver["id"], "attributes": attrs}})
        print("VERSION_PATCH", attrs, st)
    for loc in getall(f"/v1/appStoreVersions/{ver['id']}/appStoreVersionLocalizations",
                      **{"limit": 50}):
        la = loc["attributes"]
        locale = la.get("locale")
        desc = (la.get("description") or "").rstrip()
        # Drop any old Apple standard-EULA line; the labeled footer below
        # is the single Terms/Privacy block.
        lines = [l for l in desc.split("\n")
                 if "apple.com/legal/internet-services/itunes/dev/stdeula" not in l
                 and TERMS not in l and PRIVACY not in l]
        desc = "\n".join(lines).rstrip()
        desc = desc.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
        footer = FOOTERS.get(locale) or FOOTERS["en-US"]
        want = desc + footer
        patch = {}
        if want != (la.get("description") or ""):
            patch["description"] = want
        if la.get("supportUrl") != "https://roidnet.com":
            patch["supportUrl"] = "https://roidnet.com"
        if la.get("marketingUrl") != "https://roidnet.com":
            patch["marketingUrl"] = "https://roidnet.com"
        if patch:
            st, _ = call("PATCH",
                         f"/v1/appStoreVersionLocalizations/{loc['id']}",
                         {"data": {"type": "appStoreVersionLocalizations",
                                   "id": loc["id"], "attributes": patch}})
            print("LOC_PATCH", locale, list(patch), st)
    for ai in getall(f"/v1/apps/{APP}/appInfos", **{"limit": 10}):
        for loc in getall(f"/v1/appInfos/{ai['id']}/appInfoLocalizations",
                          **{"limit": 50}):
            if loc["attributes"].get("privacyPolicyUrl") != PRIVACY:
                st, _ = call("PATCH", f"/v1/appInfoLocalizations/{loc['id']}",
                             {"data": {"type": "appInfoLocalizations",
                                       "id": loc["id"],
                                       "attributes": {"privacyPolicyUrl": PRIVACY}}})
                print("INFOLOC_PATCH", loc["attributes"].get("locale"), st)
    notes = open("docs/store/app-review-notes.txt", encoding="utf-8").read().strip()
    st, rd = call("GET", f"/v1/appStoreVersions/{ver['id']}/appStoreReviewDetail")
    rdata = rd.get("data") or {}
    rda = rdata.get("attributes") or {}
    patch = {}
    if (rda.get("notes") or "") != notes:
        patch["notes"] = notes
    if rda.get("contactPhone") != "+905510185488":
        patch["contactPhone"] = "+905510185488"
    if rdata.get("id") and patch:
        st, _ = call("PATCH", f"/v1/appStoreReviewDetails/{rdata['id']}",
                     {"data": {"type": "appStoreReviewDetails",
                               "id": rdata["id"], "attributes": patch}})
        print("REVIEW_PATCH", list(patch), st)


def submit(ver):
    b, items, products = describe(ver)
    ba = b.get("attributes") or {}
    if ba.get("version") != BUILD or ba.get("processingState") != "VALID":
        raise SystemExit(f"BUILD GATE attached={ba.get('version')} "
                         f"{ba.get('processingState')}, want {BUILD} VALID")
    missing = EXPECTED_PRODUCTS - set(products)
    not_ready = {p: s for p, s in products.items()
                 if p in EXPECTED_PRODUCTS and s != "READY_TO_SUBMIT"}
    print("PRODUCT_GATE missing=", missing, "not_ready=", not_ready)
    if missing or not_ready:
        raise SystemExit("product gate failed")
    all_items = [("appStoreVersion", ver["id"], VERSION)] + items
    print("ITEMS_TO_SUBMIT", all_items)
    if len(all_items) != 9:  # version + 7 products + group
        raise SystemExit(f"want 9 items, got {len(all_items)}")
    # Reuse an empty READY_FOR_REVIEW draft if one exists, else create.
    sub_id = None
    for s in getall(f"/v1/apps/{APP}/reviewSubmissions",
                    **{"filter[platform]": "IOS", "limit": 20}):
        if s["attributes"].get("state") == "READY_FOR_REVIEW":
            its = getall(f"/v1/reviewSubmissions/{s['id']}/items",
                         **{"limit": 50})
            print("DRAFT", s["id"], "items=", len(its))
            if not its:
                sub_id = s["id"]
    if not sub_id:
        st, d = call("POST", "/v1/reviewSubmissions", {"data": {
            "type": "reviewSubmissions",
            "attributes": {"platform": "IOS"},
            "relationships": {"app": {"data": {"type": "apps", "id": APP}}}}})
        if st >= 300:
            raise SystemExit("create submission failed")
        sub_id = d["data"]["id"]
    print("SUBMISSION_ID", sub_id)
    for kind, rid, label in all_items:
        st, d = call("POST", "/v1/reviewSubmissionItems", {"data": {
            "type": "reviewSubmissionItems",
            "relationships": {
                "reviewSubmission": {"data": {"type": "reviewSubmissions",
                                              "id": sub_id}},
                kind: {"data": {"type": kind + "s", "id": rid}}}}})
        print("ADD_ITEM", kind, label, st)
        if st >= 300 and st != 409:
            raise SystemExit(f"add item failed {kind} {label}")
    st, d = call("PATCH", f"/v1/reviewSubmissions/{sub_id}", {"data": {
        "type": "reviewSubmissions", "id": sub_id,
        "attributes": {"submitted": True}}})
    print("SUBMIT_PATCH", st, json.dumps(d)[:2000])
    if st >= 300:
        raise SystemExit("submit failed (see ASC error above)")
    time.sleep(10)
    verify(ver)


def verify(ver):
    b, items, products = describe(ver)
    st, d = call("GET", f"/v1/appStoreVersions/{ver['id']}")
    va = (d.get("data") or {}).get("attributes") or {}
    print("READBACK_VERSION", va.get("versionString"), va.get("appStoreState"),
          va.get("releaseType"))


def main():
    print("MODE", MODE, BUNDLE, APP, VERSION, "build", BUILD, flush=True)
    ver = load()
    if MODE == "inspect" or MODE == "verify":
        describe(ver)
    elif MODE == "cancel":
        cancel()
        ver = load()
        describe(ver)
    elif MODE == "prepare":
        prepare(ver)
        ver = load()
        describe(ver)
    elif MODE == "submit":
        submit(ver)
    else:
        raise SystemExit(f"unknown mode {MODE}")
    print("RESULT done", MODE)


if __name__ == "__main__":
    main()
