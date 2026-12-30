#!/usr/bin/env python3
"""dgsprep Apple products READY_TO_SUBMIT outside waiting version (2026-12-30).
Modes: inspect | attempt | verify (inspect/verify read-only).
Attempt: NEVER withdraws/cancels/edits the WAITING_FOR_REVIEW version.
 1) try adding product versions + group version to the waiting submission
    (first item is the gate; a state error leaves everything untouched);
 2) if Apple blocks that, try a separate products-only submission;
 3) if Apple blocks that too, delete the draft items (empty shell only)
    and verify version still WAITING_FOR_REVIEW / products READY_TO_SUBMIT.
Guarded to com.roidnet.dgsprep / app 6844226780 / version 1.3.0 only.
Secrets from CI env only, never printed."""
import os, sys, time, json
import jwt, requests

MODE = sys.argv[1] if len(sys.argv) > 1 else "inspect"
API = "https://api.appstoreconnect.apple.com"
BUNDLE = "com.roidnet.dgsprep"
APP = "6844226780"
VERSION = "1.3.0"
EXPECTED = {f"{BUNDLE}.{s}" for s in (
    "pro_weekly", "pro_monthly", "pro_yearly", "pro_yrdisc",
    "pro_lifetime", "pro_lifetime_discount")}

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
        print("ASC_ERROR", json.dumps(d)[:2500], flush=True)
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

def load_version():
    st, d = call("GET", f"/v1/apps/{APP}")
    a = (d.get("data") or {}).get("attributes") or {}
    print("APP", APP, a.get("name"), a.get("bundleId"), a.get("sku"))
    if a.get("bundleId") != BUNDLE:
        raise SystemExit(f"IDENTITY MISMATCH {a.get('bundleId')}")
    ver = None
    for v in getall(f"/v1/apps/{APP}/appStoreVersions",
                    **{"filter[platform]": "IOS", "limit": 20}):
        va = v["attributes"]
        print("VERSION", va.get("versionString"), va.get("appStoreState"),
              va.get("releaseType"), v["id"])
        if va.get("versionString") == VERSION:
            ver = v
    if not ver:
        raise SystemExit(f"no version {VERSION}")
    return ver

def product_items():
    items, products = [], {}
    for iap in getall(f"/v1/apps/{APP}/inAppPurchasesV2", **{"limit": 50}):
        pid = iap["attributes"]["productId"]
        products[pid] = iap["attributes"].get("state")
        print("IAP", pid, products[pid], iap["id"])
        for iv in getall(f"/v2/inAppPurchases/{iap['id']}/versions", **{"limit": 50}):
            print(" IAPVERSION", iv["id"], iv["attributes"].get("state"))
            if iv["attributes"].get("state") not in ("APPROVED",):
                items.append(("inAppPurchaseVersion", iv["id"], pid))
    for g in getall(f"/v1/apps/{APP}/subscriptionGroups", **{"limit": 50}):
        print("GROUP", g["id"], g["attributes"].get("referenceName"))
        for gv in getall(f"/v1/subscriptionGroups/{g['id']}/versions", **{"limit": 50}):
            print(" GROUPVERSION", gv["id"], gv["attributes"].get("state"))
            if gv["attributes"].get("state") not in ("APPROVED",):
                items.append(("subscriptionGroupVersion", gv["id"], "group"))
        for sub in getall(f"/v1/subscriptionGroups/{g['id']}/subscriptions", **{"limit": 50}):
            pid = sub["attributes"]["productId"]
            products[pid] = sub["attributes"].get("state")
            print("SUB", pid, products[pid], sub["id"])
            for sv in getall(f"/v1/subscriptions/{sub['id']}/versions", **{"limit": 50}):
                print(" SUBVERSION", sv["id"], sv["attributes"].get("state"))
                if sv["attributes"].get("state") not in ("APPROVED",):
                    items.append(("subscriptionVersion", sv["id"], pid))
    print("PRODUCTS", json.dumps(products, sort_keys=True))
    return items, products

def submissions():
    out = []
    for s in getall(f"/v1/apps/{APP}/reviewSubmissions",
                    **{"filter[platform]": "IOS", "limit": 20}):
        sa = s["attributes"]
        its = getall(f"/v1/reviewSubmissions/{s['id']}/items", **{
            "limit": 50,
            "include": "appStoreVersion,inAppPurchaseVersion,"
                       "subscriptionVersion,subscriptionGroupVersion"})
        rels = []
        for it in its:
            r = it.get("relationships") or {}
            kinds = [k for k, v in r.items()
                     if isinstance(v, dict) and v.get("data")]
            rels.append((it["id"], (it.get("attributes") or {}).get("state"), kinds,
                         [(k, (r[k]["data"] or {}).get("id")) for k in kinds]))
        print("SUBMISSION", s["id"], sa.get("state"),
              "submitted=", sa.get("submittedDate"), "items=", len(its), rels)
        out.append((s, its))
    return out

def describe(ver):
    st, bd = call("GET", f"/v1/appStoreVersions/{ver['id']}/build")
    b = bd.get("data") or {}; ba = b.get("attributes") or {}
    print("BUILD attached", b.get("id"), ba.get("version"),
          ba.get("processingState"), "expired=", ba.get("expired"))
    st, av = call("GET", f"/v1/apps/{APP}/appAvailabilityV2")
    if st < 300 and av.get("data"):
        avid = av["data"]["id"]
        tas = getall(f"/v2/appAvailabilities/{avid}/territoryAvailabilities",
                     **{"limit": 200})
        print("TERRITORIES total=", len(tas), "available=",
              sum(1 for t in tas if (t.get("attributes") or {}).get("available")),
              "new=", (av["data"].get("attributes") or {}).get("availableInNewTerritories"))
    else:
        print("TERRITORIES availability status", st)
    items, products = product_items()
    subs = submissions()
    return b, items, products, subs

def add_item(sub_id, kind, rid, label):
    st, d = call("POST", "/v1/reviewSubmissionItems", {"data": {
        "type": "reviewSubmissionItems",
        "relationships": {
            "reviewSubmission": {"data": {"type": "reviewSubmissions", "id": sub_id}},
            kind: {"data": {"type": kind + "s", "id": rid}}}}})
    print("ADD_ITEM", sub_id, kind, label, st,
          ((d.get("data") or {}).get("id") if st < 300 else ""))
    return st, d

def attempt(ver):
    va = ver["attributes"]
    if va.get("appStoreState") != "WAITING_FOR_REVIEW":
        raise SystemExit(f"GATE version state {va.get('appStoreState')} != WAITING_FOR_REVIEW; no touch")
    if va.get("releaseType") != "AFTER_APPROVAL":
        raise SystemExit(f"GATE releaseType {va.get('releaseType')} != AFTER_APPROVAL; no touch")
    b, items, products, subs = describe(ver)
    missing = EXPECTED - set(products)
    not_ready = {p: s for p, s in products.items()
                 if p in EXPECTED and s != "READY_TO_SUBMIT"}
    print("PRODUCT_GATE missing=", missing, "not_ready=", not_ready, "items=", items)
    if missing or not_ready:
        raise SystemExit("product gate failed; no touch")
    if len(items) != 7:
        raise SystemExit(f"want 7 product/group items, got {len(items)}; no touch")
    waiting = [s for s, its in subs if s["attributes"].get("state") == "WAITING_FOR_REVIEW"]
    print("WAITING_SUBMISSIONS", [s["id"] for s in waiting])
    if len(waiting) != 1:
        raise SystemExit("waiting submission count != 1; no touch")
    wsub = waiting[0]["id"]
    # Route 1: add to the waiting submission itself (first item = gate).
    kind, rid, label = items[0]
    st, d = add_item(wsub, kind, rid, label)
    if st < 300:
        print("ROUTE1 first item added to waiting submission; adding rest")
        for kind, rid, label in items[1:]:
            st, d = add_item(wsub, kind, rid, label)
            if st >= 300 and st != 409:
                print("ROUTE1 PARTIAL failure at", label, st)
                break
        time.sleep(10)
        print("READBACK after route1")
        describe(load_version())
        return
    print("ROUTE1 BLOCKED status", st, "waiting submission untouched by this item")
    # Route 2: separate products-only submission.
    sub_id = None
    for s, its in subs:
        if s["attributes"].get("state") == "READY_FOR_REVIEW" and not its:
            sub_id = s["id"]; print("REUSE empty draft", sub_id)
    if not sub_id:
        st, d = call("POST", "/v1/reviewSubmissions", {"data": {
            "type": "reviewSubmissions",
            "attributes": {"platform": "IOS"},
            "relationships": {"app": {"data": {"type": "apps", "id": APP}}}}})
        print("CREATE_DRAFT", st, (d.get("data") or {}).get("id"))
        if st >= 300:
            print("ROUTE2 BLOCKED at create; readback follows")
            describe(load_version()); return
        sub_id = d["data"]["id"]
    added = []
    for kind, rid, label in items:
        st, d = add_item(sub_id, kind, rid, label)
        if st < 300:
            added.append((d["data"]["id"], label))
        elif st == 409:
            print("ADD 409 (already present?)", label)
        else:
            print("ROUTE2 add failed", label, st); break
    print("DRAFT_ITEMS_ADDED", added)
    st, d = call("PATCH", f"/v1/reviewSubmissions/{sub_id}", {"data": {
        "type": "reviewSubmissions", "id": sub_id,
        "attributes": {"submitted": True}}})
    print("ROUTE2_SUBMIT_PATCH", st, json.dumps(d)[:2000])
    if st >= 300:
        print("ROUTE2 BLOCKED; cleaning draft items, waiting version untouched")
        for item_id, label in added:
            st2, _ = call("DELETE", f"/v1/reviewSubmissionItems/{item_id}")
            print("DELETE_DRAFT_ITEM", label, item_id, st2)
    time.sleep(10)
    print("READBACK after route2")
    describe(load_version())

def main():
    print("MODE", MODE, BUNDLE, APP, VERSION, flush=True)
    ver = load_version()
    if MODE in ("inspect", "verify"):
        describe(ver)
    elif MODE == "attempt":
        attempt(ver)
    else:
        raise SystemExit(f"unknown mode {MODE}")
    print("RESULT done", MODE)

if __name__ == "__main__":
    main()
