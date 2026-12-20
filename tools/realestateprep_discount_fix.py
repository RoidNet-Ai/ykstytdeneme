#!/usr/bin/env python3
"""realestateprep only: replace burned Apple discount ids with clean
pro_yearly_offer / pro_lifetime_offer (Muhammad 2026-12-20).
Modes: audit | apply. No submit/publish/withdraw, no certificates,
Google Play products untouched. Identity guard: com.roidnet.realestateprep.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
import fleet_products_resume as F

MODE = sys.argv[1] if len(sys.argv) > 1 else "audit"
APP = "realestateprep"
PKG = "com.roidnet.realestateprep"
BURNED = [f"{PKG}.pro_yearly_discount", f"{PKG}.pro_lifetime_discount"]
NEW_SUB = f"{PKG}.pro_yearly_offer"
NEW_IAP = f"{PKG}.pro_lifetime_offer"
TARGET_SUB = 24.99
TARGET_IAP = 39.99
NOTE = ("Pro products unlock the full real estate exam question bank "
        "(the first 35% of every section, capped at 100 questions, is "
        "free) and remove all ads. No account is needed. RevenueCat "
        "validates purchases and restore. The offer products "
        "(pro_yearly_offer, pro_lifetime_offer) are the same Pro "
        "entitlement at a lower price, shown once when the first "
        "paywall is closed.")
F.review_note = lambda app: NOTE
F.NAMES["pro_yearly_offer"] = F.NAMES["pro_yearly_discount"]
F.NAMES["pro_lifetime_offer"] = F.NAMES["pro_lifetime_discount"]
log = F.log
REVIEW_NOTES = 'App Review Notes - House Tour: Real Estate Exam (com.roidnet.realestateprep)\n\nPurpose: practice for the US real estate salesperson license exam\n(national portion topics). Audience: exam candidates.\nNo account or login. Everything works offline; questions are bundled.\nEnglish only, like the license exam itself.\nFree tier: 35% of every section is open (211 of 588 questions), with\nlock counts shown. A rewarded video opens 10 more questions in a\nsection. The paywall appears once after onboarding and when locked\ncontent is tapped; closing it shows a discount offer, closing that\nreturns home.\nPaid content: Pro unlocks all 588 questions, unlimited mock exams,\nweak-area drills, and removes all ads.\nProducts (all unlock the same "pro" entitlement):\n- pro_weekly $3.99/week, pro_monthly $8.99/month,\n  pro_yearly $34.99/year, pro_yearly_offer $24.99/year (Apple; Google Play id pro_yearly_discount),\n  pro_lifetime $49.99 one-time, pro_lifetime_offer $39.99 one-time (Apple; Google Play id pro_lifetime_discount).\nExternal services: RevenueCat (purchases), Google AdMob (ads, UMP\nconsent, ATT on iOS), no backend, no user data collected by us.\nRegional differences: none; content is the national portion, state law\nvaries and the app says so in its disclaimer and store description.\nNot affiliated with or endorsed by any state licensing authority,\nstate real estate commission, or exam provider. All 588 questions are\noriginal practice questions, not official exam questions.\n\nDistinctness (Guideline 4.3): this is not a recolored copy of our other\nexam apps. It has its own house-tour concept and flow: the home screen\nis a property listing, the 7 sections are rooms of one house, free\nquestions are open doors, locked questions are locked doors, the\nrewarded video is a golden key, Pro is the key handover, and progress\nis "how close is closing day?". It has its own emerald/gold/ivory\nblueprint artwork, deed cards, arched-door tiles, icon (ivory house,\ngold roof and key on an emerald blueprint grid), feature graphic and\nscreenshots with house-tour headlines. The question bank, explanations\nand cited public sources are specific to real estate licensing topics\n(ownership, contracts and agency, fair housing, valuation and finance,\nreal estate math, RESPA and settlement, title and land description).\n'


def avail_count(asc, kind, oid):
    if kind == "sub":
        st, d = asc.call("GET", f"/v1/subscriptions/{oid}/subscriptionAvailability", quiet=True)
        if not d.get("data"):
            return 0
        rows = asc.all(f"/v1/subscriptionAvailabilities/{d['data']['id']}/availableTerritories?limit=200")
        return len(rows)
    st, d = asc.call("GET", f"/v2/inAppPurchases/{oid}/inAppPurchaseAvailability", quiet=True)
    if not d.get("data"):
        return 0
    rows = asc.all(f"/v1/inAppPurchaseAvailabilities/{d['data']['id']}/availableTerritories?limit=200")
    return len(rows)


def asc_audit(asc, tag):
    info = asc.read_app(PKG)
    if info is None:
        log(tag, "IDENTITY_FAIL")
        return None
    v1 = asc.all(f"/v1/apps/{info['id']}/inAppPurchases?limit=50")
    log(tag, "V1_IAPS", [(x["id"], x["attributes"].get("productId"),
                          x["attributes"].get("state"),
                          x["attributes"].get("inAppPurchaseType")) for x in v1])
    for pid in BURNED + [NEW_SUB, NEW_IAP]:
        where = []
        if pid in info["subs"]:
            e = info["subs"][pid]
            where.append(("sub", e["obj"]["id"], e["obj"]["attributes"].get("state"),
                          e["obj"]["attributes"].get("groupLevel"), e["usa"], e["rows"],
                          len(e["locs"]), avail_count(asc, "sub", e["obj"]["id"]),
                          bool(e["shot"])))
        if pid in info["iaps"]:
            e = info["iaps"][pid]
            where.append(("iap_v2", e["obj"]["id"], e["obj"]["attributes"].get("state"),
                          e["prices"], len(e["locs"]),
                          avail_count(asc, "iap", e["obj"]["id"]), bool(e["shot"])))
        for x in v1:
            if x["attributes"].get("productId") == pid:
                where.append(("iap_v1", x["id"], x["attributes"].get("state")))
        log(tag, "PRODUCT", pid, where if where else "ABSENT")
    versions = asc.all(f"/v1/apps/{info['id']}/appStoreVersions?limit=10")
    for v in versions:
        st, d = asc.call("GET", f"/v1/appStoreVersions/{v['id']}/appStoreReviewDetail", quiet=True)
        notes = ((d.get("data") or {}).get("attributes") or {}).get("notes") or ""
        log(tag, "VERSION", v["id"], v["attributes"].get("versionString"),
            v["attributes"].get("appStoreState"), v["attributes"].get("releaseType"),
            "notesLen", len(notes),
            "burnedYearly", "pro_yearly_discount" in notes,
            "burnedLifetime", "pro_lifetime_discount" in notes,
            "offerYearly", "pro_yearly_offer" in notes,
            "offerLifetime", "pro_lifetime_offer" in notes)
    info["version_objs"] = versions
    return info


def play_audit(tag):
    tok = F.play_token()
    if not tok:
        log(tag, "PLAY_NO_TOKEN")
        return
    play = F.Play(tok, PKG)
    subs, otps = play.read()
    for suf in ("pro_weekly", "pro_monthly", "pro_yearly", "pro_yearly_discount",
                "pro_yearly_offer", "pro_lifetime", "pro_lifetime_discount",
                "pro_lifetime_offer"):
        # us_price uses play_pid; offer ids checked directly below
        if suf.endswith("_offer"):
            log(tag, "PLAY_OFFER_ID_PRESENT", suf, suf in subs or suf in otps,
                f"{PKG}.{suf}" in subs or f"{PKG}.{suf}" in otps)
        else:
            us, bp = play.us_price(subs, otps, suf)
            log(tag, "PLAY_PRICE", suf, F.fmt(us), bp)


def rc_state(tag):
    if not F.RC_KEY:
        log(tag, "RC_NO_KEY")
        return None, None, None
    found = F.rc_discover([PKG])
    if PKG not in found:
        log(tag, "RC_NOT_FOUND")
        return None, None, None
    proj, apps = found[PKG]
    state = F.rc_read(PKG, proj, apps)
    return proj, apps, state


def rc_apply(proj, apps):
    pid = proj["id"]
    by_type = {a["type"]: a for a in apps}
    apple = by_type.get("app_store")
    play = by_type.get("play_store")
    if not apple or not play:
        log("RC_APPLY_MISSING_APP", list(by_type))
        return False
    state = F.rc_read(PKG, proj, apps)
    products = state["products"]
    # 1) remove burned Apple products from every path, then delete RC record
    burned = [p for p in products if p.get("app_id") == apple["id"]
              and "discount" in (p.get("store_identifier") or "")]
    log("RC_BURNED_APPLE", [(p["id"], p.get("store_identifier")) for p in burned])
    for p in burned:
        for key, (ent, _att) in state["entitlements"].items():
            F.rc_call("POST", f"/projects/{pid}/entitlements/{ent['id']}/actions/detach_products",
                      {"product_ids": [p["id"]]})
        for lookup, (off, pkgs) in state["offerings"].items():
            for pk in pkgs:
                attached = F.rc_items(f"/projects/{pid}/packages/{pk['id']}/products?limit=100")
                hit = [x for x in attached
                       if ((x.get("product") or {}).get("id") or x.get("product_id")) == p["id"]]
                if hit:
                    F.rc_call("POST", f"/projects/{pid}/packages/{pk['id']}/actions/detach_products",
                              {"product_ids": [p["id"]]})
        st, _ = F.rc_call("DELETE", f"/projects/{pid}/products/{p['id']}")
        log("RC_DELETE_BURNED", p.get("store_identifier"), st)
    # 2) create/ensure wanted products (Play discount kept, Apple offer new)
    existing = {(p.get("app_id"), p.get("store_identifier")): p for p in products}
    def play_sid(fragment, fallback):
        return next((sid for (aid, sid) in existing
                     if aid == play["id"] and sid and fragment in sid), fallback)
    wanted = [
        (play["id"], play_sid("pro_yearly_discount", "pro_yearly_discount"), "subscription", "Pro Yearly Offer"),
        (play["id"], play_sid("pro_lifetime_discount", "pro_lifetime_discount"), "non_consumable", "Pro Lifetime Offer"),
        (apple["id"], NEW_SUB, "subscription", "Pro Yearly Offer"),
        (apple["id"], NEW_IAP, "non_consumable", "Pro Lifetime Offer"),
    ]
    log("RC_WANTED", wanted)
    ids = {}
    for app_id, sid, typ, name in wanted:
        prod = existing.get((app_id, sid))
        if prod is None:
            st, data = F.rc_call("POST", f"/projects/{pid}/products",
                                 {"store_identifier": sid, "app_id": app_id,
                                  "type": typ, "display_name": name})
            log("RC_CREATE", sid, st, data.get("id"))
            if st >= 400:
                continue
            prod = data
        ids[sid] = prod["id"]
    # 3) entitlement pro
    state = F.rc_read(PKG, proj, apps)
    ent = state["entitlements"].get("pro", (None, None))[0]
    if ent and ids:
        st, _ = F.rc_call("POST", f"/projects/{pid}/entitlements/{ent['id']}/actions/attach_products",
                          {"product_ids": sorted(set(ids.values()))})
        log("RC_ENT_ATTACH", st, len(ids))
    # 4) welcome offering packages
    offerings = state["offerings"]
    lookup = next((k for k in ("welcome", "discount") if k in offerings), "welcome")
    if lookup not in offerings:
        st, data = F.rc_call("POST", f"/projects/{pid}/offerings",
                             {"lookup_key": lookup, "display_name": "Welcome"})
        log("RC_OFFERING_CREATE", lookup, st)
        if st >= 400:
            return False
        offerings[lookup] = (data, [])
    off, pkgs = offerings[lookup]
    # existing package keys in welcome (reuse annual/lifetime keys present)
    pkg_map = {pk.get("lookup_key"): pk for pk in pkgs}
    def key_holding(fragment, fallback):
        for pk in pkgs:
            if any(fragment in (sid or "") for _t, sid in pk.get("_refs", [])):
                return pk.get("lookup_key")
        return fallback
    annual_key = key_holding("pro_yearly_discount", "$rc_annual")
    lifetime_key = key_holding("pro_lifetime_discount", "$rc_lifetime")
    plan = {annual_key: [ids.get(wanted[0][1]), ids.get(NEW_SUB)],
            lifetime_key: [ids.get(wanted[1][1]), ids.get(NEW_IAP)]}
    for key, pids in plan.items():
        pids = [x for x in pids if x]
        pk = pkg_map.get(key)
        if pk is None:
            st, data = F.rc_call("POST", f"/projects/{pid}/offerings/{off['id']}/packages",
                                 {"lookup_key": key,
                                  "display_name": key.replace("$rc_", "").title(),
                                  "position": 1 if key == annual_key else 2})
            log("RC_PACKAGE_CREATE", lookup, key, st)
            if st >= 400:
                continue
            pk = data
        st, _ = F.rc_call("POST", f"/projects/{pid}/packages/{pk['id']}/actions/attach_products",
                          {"products": [{"product_id": i, "eligibility_criteria": "all"}
                                        for i in pids]})
        log("RC_PACKAGE_ATTACH", lookup, key, st, len(pids))
    F.rc_read(PKG, proj, apps)
    return True


def asc_apply(asc, info, territories):
    if info["live"]:
        log("ASC_APPLY_LIVE_VERSION_PRESENT", [v.get("appStoreState") for v in info["versions"]])
        # still create products; prices of new products only, nothing live touched
    if not info["groups"]:
        log("ASC_NO_GROUP")
        return False
    gid = info["groups"][0]["id"]
    # group level: match yearly discount convention level 2 if free, else omit check
    levels = {e["obj"]["attributes"].get("groupLevel"): pid for pid, e in info["subs"].items()}
    log("ASC_GROUP_LEVELS", levels)
    if NEW_SUB not in info["subs"]:
        attrs = {"name": "Pro Yearly Offer", "productId": NEW_SUB,
                 "familySharable": False, "subscriptionPeriod": "ONE_YEAR",
                 "reviewNote": NOTE}
        if 2 not in levels:
            attrs["groupLevel"] = 2
        st, data = asc.call("POST", "/v1/subscriptions", {"data": {
            "type": "subscriptions", "attributes": attrs,
            "relationships": {"group": {"data": {"type": "subscriptionGroups", "id": gid}}}}})
        log("ASC_CREATE_SUB", NEW_SUB, st, json.dumps(data.get("errors") or {})[:500])
    if NEW_IAP not in info["iaps"]:
        st, data = asc.call("POST", "/v2/inAppPurchases", {"data": {
            "type": "inAppPurchases",
            "attributes": {"name": "Pro Lifetime Offer", "productId": NEW_IAP,
                           "inAppPurchaseType": "NON_CONSUMABLE",
                           "familySharable": False, "reviewNote": NOTE},
            "relationships": {"app": {"data": {"type": "apps", "id": info["id"]}}}}})
        log("ASC_CREATE_IAP", NEW_IAP, st, json.dumps(data.get("errors") or {})[:500])
    info = asc.read_app(PKG)
    raw = asc.shot_raw(info)
    log("ASC_SHOT_RAW", len(raw) if raw else None)
    e = info["subs"].get(NEW_SUB)
    if e:
        asc.complete_sub(APP, "pro_yearly_offer", e, TARGET_SUB, territories, raw, False)
    else:
        log("ASC_NEW_SUB_MISSING_AFTER_CREATE")
    e = info["iaps"].get(NEW_IAP)
    if e:
        asc.complete_iap(APP, "pro_lifetime_offer", e, TARGET_IAP, territories, raw, False)
    else:
        log("ASC_NEW_IAP_MISSING_AFTER_CREATE")
    # review notes: replace burned ids with Apple offer ids + Play clarifier
    for v in asc.all(f"/v1/apps/{info['id']}/appStoreVersions?limit=10"):
        st, d = asc.call("GET", f"/v1/appStoreVersions/{v['id']}/appStoreReviewDetail", quiet=True)
        detail = d.get("data")
        if not detail:
            continue
        cur = detail["attributes"]
        notes = cur.get("notes") or ""
        if notes.strip() and "pro_yearly_discount" not in notes.replace("Google Play id pro_yearly_discount", "") and "pro_lifetime_discount" not in notes.replace("Google Play id pro_lifetime_discount", ""):
            log("ASC_REVIEW_NOTES_CLEAN", v["id"], len(notes))
            continue
        new = REVIEW_NOTES if not notes.strip() else notes.replace(
            "pro_yearly_discount", "pro_yearly_offer").replace(
            "pro_lifetime_discount", "pro_lifetime_offer")
        attrs = {k: cur.get(k) for k in ("contactFirstName", "contactLastName",
                                         "contactPhone", "contactEmail",
                                         "demoAccountRequired") if cur.get(k) is not None}
        attrs["notes"] = new
        st, _ = asc.call("PATCH", f"/v1/appStoreReviewDetails/{detail['id']}",
                         {"data": {"type": "appStoreReviewDetails", "id": detail["id"],
                                   "attributes": attrs}})
        log("ASC_REVIEW_NOTES_PATCH", v["id"], st, len(new))
    return True


def main():
    log("REDFIX_MODE", MODE, PKG, NEW_SUB, NEW_IAP)
    asc = F.Asc(F.asc_token())
    territories = [t["id"] for t in asc.all("/v1/territories?limit=200")]
    log("TERRITORIES", len(territories))
    info = asc_audit(asc, "BEFORE")
    play_audit("BEFORE")
    proj, apps, _state = rc_state("BEFORE")
    if MODE == "apply":
        if info is None:
            raise SystemExit("identity fail")
        asc_apply(asc, info, territories)
        if proj:
            rc_apply(proj, apps)
    asc_audit(asc, "AFTER")
    play_audit("AFTER")
    rc_state("AFTER")
    log("REDFIX_DONE", MODE)


if __name__ == "__main__":
    main()
