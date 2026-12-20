#!/usr/bin/env python3
"""nclexrn only: replace burned Apple discount ids with clean offer ids.

Muhammad 2026-12-20: fix it. Burned V1-only CREATED records
com.roidnet.nclexrn.pro_yearly_discount / .pro_lifetime_discount cannot
be deleted (403) or recreated (409). New Apple-only products:
com.roidnet.nclexrn.pro_yearly_offer (subscription, existing group,
USD 39.99) and com.roidnet.nclexrn.pro_lifetime_offer (non-consumable,
USD 59.99). Play keeps its discount ids untouched. RevenueCat: new
Apple products into entitlement pro + welcome offering; burned Apple
products detached everywhere and deleted from RevenueCat only.
No submit/publish/withdraw, no certificates, no price changes to
existing products. Modes: audit | apply. 429 hard-stops via fleet http.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
import fleet_products_resume as F

MODE = sys.argv[1] if len(sys.argv) > 1 else "audit"
APPLY = MODE == "apply"
APP = "nclexrn"
PKG = "com.roidnet.nclexrn"
OLD = ["pro_yearly_discount", "pro_lifetime_discount"]
NEW = ["pro_yearly_offer", "pro_lifetime_offer"]
TARGETS = {"pro_yearly_offer": 39.99, "pro_lifetime_offer": 59.99}

# Reuse fleet completion with the new suffixes.
for _new, _old in (("pro_yearly_offer", "pro_yearly_discount"),
                   ("pro_lifetime_offer", "pro_lifetime_discount")):
    _names = dict(F.NAMES[_old])
    _names["en-GB"] = _names["en-US"]  # app locales: en-GB + ar-SA
    F.NAMES[_new] = _names
NOTE = ("Pro products unlock the full NCLEX-RN question bank (the first "
        "35% of every section, capped at 100 questions, is free) and "
        "remove all ads. No account is needed. RevenueCat validates "
        "purchases and restore. The offer products "
        "(com.roidnet.nclexrn.pro_yearly_offer, "
        "com.roidnet.nclexrn.pro_lifetime_offer) are the same Pro "
        "entitlement at a lower price, shown once when the first "
        "paywall is closed.")
F.review_note = lambda app: NOTE



FULL_NOTES = """Purpose: NCLEX-RN exam preparation. Original practice questions (728 per language: 664 single-answer + 64 Next-Gen select-all-that-apply) with a rationale for every option, a 25-question timed mock, mistakes review and per-topic readiness. Audience: nursing students and graduates preparing for the NCLEX-RN licensure exam, in English and Arabic.

Distinctness (Guideline 4.3): this is not a reskin of our other exam apps. It has its own clinical patient-rounds identity (white/teal/coral, ECG motif, heart/stethoscope icon, Room 1-5 patient cards, Next-Gen case-study chart), its own original 728-question NCLEX-RN bank with a rationale for every option in English and Arabic, and Arabic help as a core feature. The bank size is stated honestly (728 per language, in the listing); there is no CAT engine and no pass guarantee.

Access: no account or login. Onboarding (3 pages, skippable), then one paywall; closing it shows a one-time discount offer; closing that opens the app. 35% of every topic is free (252 questions) with visible free and locked counts. A rewarded video unlocks 10 more questions in a topic. Paid content stays locked if billing is unavailable (fail-closed).

In-app purchases (all unlock the same Pro access: every question, full mocks, no ads): com.roidnet.nclexrn.pro_weekly (USD 2.99/week), com.roidnet.nclexrn.pro_monthly (USD 7.99/month), com.roidnet.nclexrn.pro_yearly (USD 54.99/year) auto-renewing subscriptions in one group; com.roidnet.nclexrn.pro_lifetime (USD 79.99) non-consumable; discount variants com.roidnet.nclexrn.pro_yearly_offer (USD 39.99/year subscription, same group) and com.roidnet.nclexrn.pro_lifetime_offer (USD 59.99 non-consumable) shown once after the first paywall is closed. Restore purchase is on the paywall.

External services: RevenueCat (subscriptions), Google AdMob with UMP consent and App Tracking Transparency (personalized ads only with consent; otherwise non-personalized). No backend, no user accounts, no health data collected; progress is stored on device only.

Regulated material: independent study aid. Not affiliated with or endorsed by NCSBN; NCLEX is a registered trademark of NCSBN. Questions are original, checked against official sources (NCSBN 2026 test plan, CDC, NIH, MedlinePlus), and are not clinical advice or a substitute for official study material. The mock score is an app-defined study target, not a prediction of the real result. No regional differences."""

def avail_count(asc, kind, oid):
    if kind == "sub":
        st, d = asc.call("GET", f"/v1/subscriptions/{oid}"
                         "/subscriptionAvailability", quiet=True)
        if not d.get("data"):
            return 0
        rows = asc.all(f"/v1/subscriptionAvailabilities/{d['data']['id']}"
                       "/availableTerritories?limit=200")
        return len(rows)
    st, d = asc.call("GET", f"/v2/inAppPurchases/{oid}"
                     "/inAppPurchaseAvailability", quiet=True)
    if not d.get("data"):
        return 0
    rows = asc.all(f"/v1/inAppPurchaseAvailabilities/{d['data']['id']}"
                   "/availableTerritories?limit=200")
    return len(rows)


def probe(asc, info):
    v1 = asc.all(f"/v1/apps/{info['id']}/inAppPurchases?limit=50")
    F.log("V1_IAPS", [(x["id"], x["attributes"].get("productId"),
                       x["attributes"].get("state"),
                       x["attributes"].get("inAppPurchaseType"))
                      for x in v1])
    for suf in OLD + NEW:
        pid = f"{PKG}.{suf}"
        F.log("RECORD", suf, "sub", pid in info["subs"],
              "iapV2", pid in info["iaps"],
              "iapV1", [x["attributes"].get("state") for x in v1
                        if x["attributes"].get("productId") == pid])
    for pid, e in sorted(info["subs"].items()):
        a = e["obj"]["attributes"]
        F.log("SUB_DETAIL", pid, "group", e["group"],
              "groupLevel", a.get("groupLevel"),
              "period", a.get("subscriptionPeriod"),
              "state", a.get("state"), "usa", e["usa"],
              "rows", e["rows"], "locs", len(e["locs"]),
              "availTerr", avail_count(asc, "sub", e["obj"]["id"])
              if suf_is_offer(pid) else "-",
              "shot", bool(e["shot"]))
    for pid, e in sorted(info["iaps"].items()):
        a = e["obj"]["attributes"]
        F.log("IAP_DETAIL", pid, "state", a.get("state"),
              "type", a.get("inAppPurchaseType"), "prices", e["prices"],
              "locs", len(e["locs"]),
              "availTerr", avail_count(asc, "iap", e["obj"]["id"])
              if suf_is_offer(pid) else "-",
              "shot", bool(e["shot"]))
    # version + review notes + locales
    vers = asc.all(f"/v1/apps/{info['id']}/appStoreVersions?limit=10")
    for v in vers:
        a = v["attributes"]
        locs = asc.all(f"/v1/appStoreVersions/{v['id']}"
                       "/appStoreVersionLocalizations?limit=50")
        F.log("VERSION", v["id"], a.get("versionString"),
              a.get("appStoreState"), a.get("releaseType"),
              "locales", [l["attributes"].get("locale") for l in locs])
        st, d = asc.call("GET", f"/v1/appStoreVersions/{v['id']}"
                         "/appStoreReviewDetail", quiet=True)
        det = d.get("data") or {}
        notes = (det.get("attributes") or {}).get("notes") or ""
        F.log("REVIEW_NOTES", v["id"], "len", len(notes),
              "oldYearly", f"{PKG}.pro_yearly_discount" in notes,
              "oldLifetime", f"{PKG}.pro_lifetime_discount" in notes,
              "plainOld", "pro_yearly_discount" in notes,
              "newYearly", "pro_yearly_offer" in notes,
              "newLifetime", "pro_lifetime_offer" in notes)
        F.log("REVIEW_NOTES_TEXT", notes[:1500])
    return v1


def suf_is_offer(pid):
    return pid.endswith("_offer")


def fix_review_notes(asc, info):
    vers = asc.all(f"/v1/apps/{info['id']}/appStoreVersions?limit=10")
    for v in vers:
        st, d = asc.call("GET", f"/v1/appStoreVersions/{v['id']}"
                         "/appStoreReviewDetail", quiet=True)
        det = d.get("data")
        if not det:
            F.log("REVIEW_DETAIL_NONE", v["id"])
            continue
        cur = det["attributes"]
        notes = cur.get("notes") or ""
        new = (notes
               .replace(f"{PKG}.pro_yearly_discount",
                        f"{PKG}.pro_yearly_offer")
               .replace(f"{PKG}.pro_lifetime_discount",
                        f"{PKG}.pro_lifetime_offer")
               .replace("pro_yearly_discount / pro_lifetime_discount",
                        "pro_yearly_offer / pro_lifetime_offer")
               .replace("pro_yearly_discount", "pro_yearly_offer")
               .replace("pro_lifetime_discount", "pro_lifetime_offer"))
        if not notes.strip():
            new = FULL_NOTES
        if new == notes:
            F.log("REVIEW_NOTES_CLEAN", v["id"], "len", len(notes))
            continue
        attrs = {k: cur.get(k) for k in
                 ("contactFirstName", "contactLastName", "contactPhone",
                  "contactEmail", "demoAccountRequired")
                 if cur.get(k) is not None}
        attrs["notes"] = new
        st, _ = asc.call("PATCH", f"/v1/appStoreReviewDetails/{det['id']}",
                         {"data": {"type": "appStoreReviewDetails",
                                   "id": det["id"], "attributes": attrs}})
        F.log("REVIEW_NOTES_PATCH", v["id"], st, "len", len(new))


def rc_fix(proj, apps, state):
    pid = proj["id"]
    by_type = {a["type"]: a for a in apps
               if a.get("type") in ("play_store", "app_store")}
    apple = by_type.get("app_store")
    play = by_type.get("play_store")
    if not apple:
        F.log("RC_NO_APPLE_APP")
        return
    have = {(p.get("app_id"), p.get("store_identifier")): p
            for p in state["products"]}
    # 1) create new Apple products in RC
    wanted = [(f"{PKG}.pro_yearly_offer", "subscription",
               "Pro Yearly Offer"),
              (f"{PKG}.pro_lifetime_offer", "non_consumable",
               "Pro Lifetime Offer")]
    new_ids = {}
    for sid, rtype, name in wanted:
        prod = have.get((apple["id"], sid))
        if prod is None:
            st, data = F.rc_call("POST", f"/projects/{pid}/products",
                                 {"store_identifier": sid,
                                  "app_id": apple["id"], "type": rtype,
                                  "display_name": name})
            F.log("RC_CREATE", sid, rtype, st, data.get("id"))
            if st < 400:
                prod = data
                have[(apple["id"], sid)] = prod
        if prod:
            new_ids[sid] = prod["id"]
    # Play discount product ids (keep, untouched)
    play_ids = {}
    if play:
        for sid in ("pro_yearly_discount",
                    "pro_yearly_discount:yearly-discount",
                    f"{PKG}.pro_yearly_discount",
                    "pro_lifetime_discount",
                    f"{PKG}.pro_lifetime_discount"):
            p = have.get((play["id"], sid))
            if p:
                play_ids[sid] = p["id"]
                F.log("RC_PLAY_DISCOUNT_KEEP", sid, p["id"], p.get("type"))
    # 2) entitlement attach new
    ent = state["entitlements"].get("pro")
    if ent and new_ids:
        st, _ = F.rc_call(
            "POST",
            f"/projects/{pid}/entitlements/{ent[0]['id']}"
            "/actions/attach_products",
            {"product_ids": sorted(new_ids.values())})
        F.log("RC_ENT_ATTACH_NEW", st)
    # 3) detach burned FIRST (RC package rejects a second product
    # from the same app), then detach + delete burned Apple RC products (apple app only)
    for suf in OLD:
        sid = f"{PKG}.{suf}"
        prod = have.get((apple["id"], sid))
        if not prod:
            F.log("RC_BURNED_ABSENT", sid)
            continue
        if ent:
            st, _ = F.rc_call(
                "POST",
                f"/projects/{pid}/entitlements/{ent[0]['id']}"
                "/actions/detach_products",
                {"product_ids": [prod["id"]]})
            F.log("RC_BURNED_ENT_DETACH", sid, st)
        for okey, (off, pkgs) in offerings.items():
            for pk in pkgs:
                attached = F.rc_items(
                    f"/projects/{pid}/packages/{pk['id']}/products?limit=100")
                hit = [x for x in attached
                       if ((x.get("product") or {}).get("id")
                           or x.get("product_id")) == prod["id"]]
                if hit:
                    st, _ = F.rc_call(
                        "POST",
                        f"/projects/{pid}/packages/{pk['id']}"
                        "/actions/detach_products",
                        {"product_ids": [prod["id"]]})
                    F.log("RC_BURNED_PKG_DETACH", sid, okey,
                          pk.get("lookup_key"), st)
        st, _ = F.rc_call("DELETE", f"/projects/{pid}/products/{prod['id']}")
        F.log("RC_BURNED_DELETE", sid, prod["id"], st)

    # 4) welcome offering packages attach new (+ play counterparts)
    offerings = state["offerings"]
    welcome = None
    for key in ("welcome", "discount"):
        if key in offerings:
            welcome = offerings[key]
            F.log("RC_WELCOME_OFFERING", key)
            break
    if welcome is None:
        st, data = F.rc_call("POST", f"/projects/{pid}/offerings",
                             {"lookup_key": "welcome",
                              "display_name": "Welcome"})
        F.log("RC_WELCOME_CREATE", st)
        if st < 400:
            welcome = (data, [])
    if welcome:
        off, pkgs = welcome
        pkg_map = {pk.get("lookup_key"): pk for pk in pkgs}
        # yearly package: reuse key holding play yearly discount, else annual
        yearly_key = "$rc_annual"
        lifetime_key = "$rc_lifetime"
        for pk in pkgs:
            refs = [sid for _t, sid in pk.get("_refs", [])]
            if any("yearly" in (r or "") for r in refs):
                yearly_key = pk.get("lookup_key")
            if any("lifetime" in (r or "") for r in refs):
                lifetime_key = pk.get("lookup_key")
        F.log("RC_PACKAGE_KEYS", yearly_key, lifetime_key)
        plan = {yearly_key: [new_ids.get(f"{PKG}.pro_yearly_offer")]
                + [v for k, v in play_ids.items() if "yearly" in k],
                lifetime_key: [new_ids.get(f"{PKG}.pro_lifetime_offer")]
                + [v for k, v in play_ids.items() if "lifetime" in k]}
        for key, ids in plan.items():
            ids = [i for i in ids if i]
            if not ids:
                continue
            pk = pkg_map.get(key)
            if pk is None:
                st, data = F.rc_call(
                    "POST", f"/projects/{pid}/offerings/{off['id']}/packages",
                    {"lookup_key": key,
                     "display_name": key.replace("$rc_", "").title(),
                     "position": 1})
                F.log("RC_PACKAGE_CREATE", key, st)
                if st >= 400:
                    continue
                pk = data
            st, _ = F.rc_call(
                "POST", f"/projects/{pid}/packages/{pk['id']}"
                "/actions/attach_products",
                {"products": [{"product_id": i,
                               "eligibility_criteria": "all"}
                              for i in ids]})
            F.log("RC_PACKAGE_ATTACH", key, st, len(ids))


def main():
    F.log("MODE", MODE, "pkg", PKG)
    F.log("SECRETS_PRESENT", {n: bool(os.environ.get(n, "").strip())
                              for n in ("ASC_KEY_P8", "REVENUECAT_DEV_KEY",
                                        "FIREBASE_SA_JSON",
                                        "GOOGLE_PLAY_SERVICE_ACCOUNT_JSON")})
    # Play read-only
    ptoken = F.play_token()
    if ptoken:
        play = F.Play(ptoken, PKG)
        subs, otps = play.read()
        for suf in OLD + NEW:
            us, bp = play.us_price(subs, otps, suf)
            F.log("PLAY_PRICE", suf, F.fmt(us), bp)
        F.log("PLAY_PRODUCTION_LIVE", play.production_live())
    asc = F.Asc(F.asc_token())
    territories = [t["id"] for t in asc.all("/v1/territories?limit=200")]
    F.log("ASC_TERRITORIES", len(territories))
    info = asc.read_app(PKG)
    if info is None:
        F.log("IDENTITY_FAIL")
        return
    F.log("ASC_LIVE", info["live"])
    probe(asc, info)
    # RevenueCat read
    rc = None
    if F.RC_KEY:
        rc_map = F.rc_discover([PKG])
        if PKG in rc_map:
            proj, apps = rc_map[PKG]
            state = F.rc_read(PKG, proj, apps)
            rc = (proj, apps, state)
    if not APPLY:
        F.log("AUDIT_DONE")
        return
    if info["live"]:
        F.log("APPLY_SKIP_LIVE")
        return
    # --- create Apple offer products ---
    gid = info["groups"][0]["id"] if info["groups"] else None
    # group level of existing yearly, default 1
    level = 1
    e = info["subs"].get(f"{PKG}.pro_yearly")
    if e:
        level = e["obj"]["attributes"].get("groupLevel") or 1
    F.log("GROUP", gid, "yearly_level", level)
    pid = f"{PKG}.pro_yearly_offer"
    if pid not in info["subs"]:
        if not gid:
            F.log("NO_GROUP_ABORT")
            return
        st, data = asc.call("POST", "/v1/subscriptions", {"data": {
            "type": "subscriptions",
            "attributes": {"name": "Pro Yearly Offer", "productId": pid,
                           "familySharable": False,
                           "subscriptionPeriod": "ONE_YEAR",
                           "reviewNote": NOTE, "groupLevel": level},
            "relationships": {"group": {"data": {
                "type": "subscriptionGroups", "id": gid}}}}})
        F.log("CREATE_SUB", pid, st, json.dumps(data)[:400])
    pid = f"{PKG}.pro_lifetime_offer"
    if pid not in info["iaps"]:
        st, data = asc.call("POST", "/v2/inAppPurchases", {"data": {
            "type": "inAppPurchases",
            "attributes": {"name": "Pro Lifetime Offer", "productId": pid,
                           "inAppPurchaseType": "NON_CONSUMABLE",
                           "familySharable": False, "reviewNote": NOTE},
            "relationships": {"app": {"data": {"type": "apps",
                                               "id": info["id"]}}}}})
        F.log("CREATE_IAP", pid, st, json.dumps(data)[:400])
    # complete both (fresh read; run twice for version/loc settling)
    for attempt in (1, 2):
        info = asc.read_app(PKG)
        raw = asc.shot_raw(info)
        F.log("SHOT_RAW", bool(raw), len(raw or b""))
        e = info["subs"].get(f"{PKG}.pro_yearly_offer")
        if e:
            asc.complete_sub(APP, "pro_yearly_offer", e,
                             TARGETS["pro_yearly_offer"], territories,
                             raw, False)
        else:
            F.log("OFFER_SUB_MISSING_AFTER_CREATE")
        e = info["iaps"].get(f"{PKG}.pro_lifetime_offer")
        if e:
            asc.complete_iap(APP, "pro_lifetime_offer", e,
                             TARGETS["pro_lifetime_offer"], territories,
                             raw, False)
        else:
            F.log("OFFER_IAP_MISSING_AFTER_CREATE")
        F.log("COMPLETE_ATTEMPT_DONE", attempt)
    fix_review_notes(asc, info)
    # RevenueCat
    if rc:
        proj, apps, state = rc
        state = F.rc_read(PKG, proj, apps)
        rc_fix(proj, apps, state)
    # --- verify read-back ---
    info = asc.read_app(PKG)
    probe(asc, info)
    ok = True
    e = info["subs"].get(f"{PKG}.pro_yearly_offer")
    if e:
        terr = avail_count(asc, "sub", e["obj"]["id"])
        good = (e["obj"]["attributes"].get("state") == "READY_TO_SUBMIT"
                and e["usa"] is not None
                and abs(float(e["usa"]) - 39.99) < 0.005
                and len(e["locs"]) >= 3 and terr >= 175
                and bool(e["shot"])
                and bool(e["obj"]["attributes"].get("reviewNote")))
        F.log("VERIFY", "pro_yearly_offer",
              e["obj"]["attributes"].get("state"), "usa", e["usa"],
              "rows", e["rows"], "locs",
              [l["attributes"].get("locale") for l in e["locs"]],
              "availTerr", terr, "shot", bool(e["shot"]), "ok", good)
        ok = ok and good
    else:
        ok = False
    e = info["iaps"].get(f"{PKG}.pro_lifetime_offer")
    if e:
        terr = avail_count(asc, "iap", e["obj"]["id"])
        usa = next((p for t, p in e["prices"] if t == "USA"), None)
        good = (e["obj"]["attributes"].get("state") == "READY_TO_SUBMIT"
                and usa is not None and abs(float(usa) - 59.99) < 0.005
                and len(e["locs"]) >= 3 and terr >= 175
                and bool(e["shot"])
                and bool(e["obj"]["attributes"].get("reviewNote")))
        F.log("VERIFY", "pro_lifetime_offer",
              e["obj"]["attributes"].get("state"), "usa", usa,
              "locs", [l["attributes"].get("locale") for l in e["locs"]],
              "availTerr", terr, "shot", bool(e["shot"]), "ok", good)
        ok = ok and good
    else:
        ok = False
    if rc:
        proj, apps, _ = rc
        state = F.rc_read(PKG, proj, apps)
        apple_id = next((a["id"] for a in apps
                         if a.get("type") == "app_store"), None)
        sids = {(p.get("app_id"), p.get("store_identifier"))
                for p in state["products"]}
        for suf in NEW:
            F.log("VERIFY_RC_NEW", suf,
                  (apple_id, f"{PKG}.{suf}") in sids)
            ok = ok and (apple_id, f"{PKG}.{suf}") in sids
        for suf in OLD:
            gone = (apple_id, f"{PKG}.{suf}") not in sids
            F.log("VERIFY_RC_BURNED_GONE", suf, gone)
            ok = ok and gone
        for okey, (off, pkgs) in state["offerings"].items():
            if okey not in ("welcome", "discount"):
                continue
            refs = [sid for pk in pkgs for _t, sid in pk.get("_refs", [])]
            for suf in NEW:
                present = f"{PKG}.{suf}" in refs
                F.log("VERIFY_RC_WELCOME", suf, present)
                ok = ok and present
            for suf in OLD:
                absent = f"{PKG}.{suf}" not in refs
                F.log("VERIFY_RC_WELCOME_BURNED_ABSENT", suf, absent)
                ok = ok and absent
    F.log("VERIFY_RESULT", ok)


if __name__ == "__main__":
    main()
