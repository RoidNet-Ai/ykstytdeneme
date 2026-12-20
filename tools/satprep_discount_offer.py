#!/usr/bin/env python3
"""satprep Apple discount fix (Muhammad 2026-12-20: fix the problem).

The Apple discount identifiers com.roidnet.satprep.pro_yearly_discount
and com.roidnet.satprep.pro_lifetime_discount are burned: V1-only
CREATED empty records that cannot be deleted (403) or recreated with
the same identifier (409). This tool creates clean Apple-only offer
products instead, at the same discount prices, and removes the burned
identifiers from every RevenueCat path. Google Play keeps its own
discount identifiers untouched.

Modes: audit (read-only) | apply (idempotent) | verify (read-only).
Guards: exact com.roidnet.satprep identity on Apple/Play/RevenueCat
before any write. No submit/publish/withdraw, no certificates, no
price changes to existing products, secrets from CI env only.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
import fleet_products_resume as F

MODE = sys.argv[1] if len(sys.argv) > 1 else "audit"
APPLY = MODE == "apply"
APP = "satprep"
PKG = "com.roidnet.satprep"
BURNED = [f"{PKG}.pro_yearly_discount", f"{PKG}.pro_lifetime_discount"]
NEW_SUB = ("pro_yearly_offer", 17.99)
NEW_IAP = ("pro_lifetime_offer", 24.99)
WANT_LOCALES = {"en-US", "ar-SA", "es-MX"}

# Product localizations in every app language (en/ar/es). Existing
# satprep Apple products use es-MX for Spanish, so match them.
F.NAMES["pro_yearly_offer"] = {
    "en-US": ("Pro Yearly Offer",
              "All questions open, no ads. Renews yearly."),
    "ar-SA": ("Pro سنوي - عرض",
              "كل الأسئلة مفتوحة وبلا إعلانات. يتجدد سنويًا."),
    "es-MX": ("Pro anual oferta",
              "Todas las preguntas abiertas, sin anuncios."),
}
F.NAMES["pro_lifetime_offer"] = {
    "en-US": ("Pro Lifetime Offer",
              "All questions open, no ads, forever."),
    "ar-SA": ("Pro مدى الحياة - عرض",
              "كل الأسئلة مفتوحة وبلا إعلانات مدى الحياة."),
    "es-MX": ("Pro de por vida oferta",
              "Todas las preguntas abiertas, sin anuncios."),
}


def offer_review_note(app):
    return ("Pro products unlock the full SAT question bank (565 "
            "questions and 120 word cards; the first 35% of every "
            "section is free) and remove all ads. No account is "
            "needed. RevenueCat validates purchases and restore. "
            "The offer products (pro_yearly_offer, "
            "pro_lifetime_offer) are the same Pro entitlement at a "
            "lower price, shown once when the first paywall is "
            "closed; closing the offer goes to the home map.")


F.review_note = offer_review_note
NOTE = offer_review_note(APP)

FULL_NOTES = """App Review Notes - SAT Prep: Score Quest (com.roidnet.satprep)

Purpose and audience: independent SAT study app for students. Short
math drills by skill (algebra, advanced math, problem solving and data,
geometry), vocabulary flip cards, a timed two-stage practice module
with an estimated score band, and a study-date plan. All questions,
solutions, definitions and sentences are original content written for
this app.

Non-affiliation: this app is not affiliated with or endorsed by the
College Board, uses no College Board logo, and states this in
onboarding, the paywall, settings, the home map and the listing. SAT
is a trademark of the College Board. The score band is labeled an
estimate from the short practice set, not an official prediction.

Distinctness: SAT Prep: Score Quest has its own identity, not a reskin
of another exam app. The home screen is a winding campus quest map of
skill stations in a violet-and-yellow student-notebook style with
sticker cards; the icon is an original graduation cap and pencil on
notebook paper, and the store screenshots show this map, the worked
solutions and the vocabulary cards. The content is specific to this
app: 565 original SAT-style questions (Reading 100, Writing 100,
Math 365) with step-by-step solutions, 120 original vocabulary cards,
and a timed two-stage practice module with an estimated score band.
No official test questions are used.

Access: no account or login. On first launch: 3 onboarding pages,
then one paywall (close it to see the student offer, close that to
reach the home map). Free tier: 35% of every section is open
(35/100 reading, 35/100 writing, 35/100 algebra, 28/82 advanced,
31/91 data, 32/92 geometry, 42/120 word cards), every worked
solution is free, and a rewarded video opens 10 more items in a
section. Locked items show a lock and lead to the paywall.

Paid content: Pro opens all 565 questions and 120 word cards and
removes ads. Paid products (Apple): com.roidnet.satprep.pro_weekly
(USD 2.99/week), com.roidnet.satprep.pro_monthly (USD 6.99/month),
com.roidnet.satprep.pro_yearly (USD 24.99/year),
com.roidnet.satprep.pro_lifetime (USD 34.99 one-time), plus the
one-time offer shown when the first paywall is closed:
com.roidnet.satprep.pro_yearly_offer (USD 17.99/year) and
com.roidnet.satprep.pro_lifetime_offer (USD 24.99 one-time).
Closing the offer goes to the home map. Every product unlocks the
same Pro entitlement. Purchases and restore are in the paywall;
subscription management stays with Apple.

External services: RevenueCat (purchases), Google AdMob (banner,
interstitial at natural breaks, app-open on return, native labeled
in the list, rewarded on tap; Pro removes all), Firebase Analytics/
Crashlytics/Firestore (feedback). No App Tracking Transparency
request; ads are non-personalized.

Regional differences: interface in English, Spanish and Arabic
(RTL). Content questions are in English, as the exam is. Same
features in all regions.
"""


def log(*a):
    F.log(*a)


def asc_state(asc):
    info = asc.read_app(PKG)
    if info is None:
        log("IDENTITY_FAIL", PKG)
        return None
    v1 = asc.all(f"/v1/apps/{info['id']}/inAppPurchases?limit=50")
    log("V1_IAPS", [(x["attributes"].get("productId"),
                     x["attributes"].get("state")) for x in v1])
    for pid, e in info["subs"].items():
        a = e["obj"]["attributes"]
        log("SUB_LEVEL", pid, "groupLevel", a.get("groupLevel"),
            "period", a.get("subscriptionPeriod"), "group", e["group"])
    for suf, _target in (NEW_SUB, NEW_IAP):
        pid = f"{PKG}.{suf}"
        log("NEW_ID_STATE", pid,
            "in_subs", pid in info["subs"],
            "in_iaps", pid in info["iaps"],
            "in_v1", any(x["attributes"].get("productId") == pid
                         for x in v1))
    for pid in BURNED:
        log("BURNED_STATE", pid,
            "in_subs", pid in info["subs"],
            "in_iaps", pid in info["iaps"],
            "v1", [(x["id"], x["attributes"].get("state"))
                   for x in v1
                   if x["attributes"].get("productId") == pid])
    # version localizations (app languages on Apple)
    versions = asc.all(f"/v1/apps/{info['id']}/appStoreVersions?limit=10")
    for v in versions:
        locs = asc.all(f"/v1/appStoreVersions/{v['id']}"
                       "/appStoreVersionLocalizations?limit=50")
        log("VERSION_LOCS", v["attributes"].get("versionString"),
            v["attributes"].get("appStoreState"),
            [l["attributes"].get("locale") for l in locs])
        info.setdefault("version_ids", []).append(v["id"])
    return info


def review_detail(asc, info):
    for vid in info.get("version_ids", []):
        st, d = asc.call("GET",
                         f"/v1/appStoreVersions/{vid}/appStoreReviewDetail",
                         quiet=True)
        if d.get("data"):
            notes = d["data"]["attributes"].get("notes") or ""
            log("REVIEW_NOTES", "len", len(notes),
                "burned", [b for b in BURNED if b in notes],
                "new", [f"{PKG}.{s}" for s, _ in (NEW_SUB, NEW_IAP)
                        if f"{PKG}.{s}" in notes or s in notes])
            return d["data"]
    log("REVIEW_NOTES MISSING")
    return None


def play_state():
    ptoken = F.play_token()
    if not ptoken:
        log("PLAY_NO_TOKEN")
        return
    play = F.Play(ptoken, PKG)
    subs, otps = play.read()
    for suf in ("pro_yearly_discount", "pro_lifetime_discount",
                "pro_lifetime"):
        us, bp = play.us_price(subs, otps, suf)
        log("PLAY_PRICE", suf, "us", F.fmt(us), "plan", bp,
            "target", F.APPS[APP]["targets"].get(suf))


def rc_state():
    if not F.RC_KEY:
        log("RC_NO_KEY")
        return None, None, None
    rc_map = F.rc_discover([PKG])
    if PKG not in rc_map:
        log("RC_NOT_FOUND", PKG)
        return None, None, None
    proj, apps = rc_map[PKG]
    state = F.rc_read(PKG, proj, apps)
    return proj, apps, state


def avail_count(asc, kind, oid):
    if kind == "sub":
        st, d = asc.call("GET",
                         f"/v1/subscriptions/{oid}/subscriptionAvailability",
                         quiet=True)
        base = "/v1/subscriptionAvailabilities"
    else:
        st, d = asc.call("GET",
                         f"/v2/inAppPurchases/{oid}/inAppPurchaseAvailability",
                         quiet=True)
        base = "/v1/inAppPurchaseAvailabilities"
    if not d.get("data"):
        return 0
    terr = asc.all(f"{base}/{d['data']['id']}/availableTerritories?limit=200")
    return len(terr)


def verify(asc, info, proj, apps, rc):
    ok = True
    checks = []
    # yearly offer subscription
    pid = f"{PKG}.{NEW_SUB[0]}"
    e = info["subs"].get(pid)
    if not e:
        checks.append(("sub_exists", False))
        ok = False
    else:
        a = e["obj"]["attributes"]
        locs = {l["attributes"].get("locale") for l in e["locs"]}
        yearly = info["subs"].get(f"{PKG}.pro_yearly") or {}
        shot_state = ((e.get("shot") or {}).get("attributes") or {}) \
            .get("assetDeliveryState", {}).get("state")
        sub_ok = (
            a.get("state") == "READY_TO_SUBMIT"
            and a.get("subscriptionPeriod") == "ONE_YEAR"
            and e["usa"] is not None
            and abs(float(e["usa"]) - NEW_SUB[1]) < 0.005
            and e["rows"] >= 175
            and WANT_LOCALES <= locs
            and avail_count(asc, "sub", e["obj"]["id"]) >= 175
            and shot_state == "COMPLETE"
            and bool(a.get("reviewNote"))
            and "pro_yearly_discount" not in (a.get("reviewNote") or "")
            and e["group"] == yearly.get("group"))
        log("VERIFY_SUB", pid, a.get("state"), "usa", e["usa"],
            "rows", e["rows"], "locs", sorted(locs),
            "shot", shot_state, "group_same_as_yearly",
            e["group"] == yearly.get("group"), "ok", sub_ok)
        checks.append(("sub", sub_ok))
        ok = ok and sub_ok
    # lifetime offer iap
    pid = f"{PKG}.{NEW_IAP[0]}"
    e = info["iaps"].get(pid)
    if not e:
        checks.append(("iap_exists", False))
        ok = False
    else:
        a = e["obj"]["attributes"]
        locs = {l["attributes"].get("locale") for l in e["locs"]}
        usa = next((p for t, p in e["prices"] if t == "USA"), None)
        shot_state = ((e.get("shot") or {}).get("attributes") or {}) \
            .get("assetDeliveryState", {}).get("state")
        iap_ok = (
            a.get("state") == "READY_TO_SUBMIT"
            and a.get("inAppPurchaseType") == "NON_CONSUMABLE"
            and usa is not None and abs(float(usa) - NEW_IAP[1]) < 0.005
            and WANT_LOCALES <= locs
            and avail_count(asc, "iap", e["obj"]["id"]) >= 175
            and shot_state == "COMPLETE"
            and bool(a.get("reviewNote"))
            and "pro_lifetime_discount" not in (a.get("reviewNote") or ""))
        log("VERIFY_IAP", pid, a.get("state"), "usa", usa,
            "locs", sorted(locs), "shot", shot_state, "ok", iap_ok)
        checks.append(("iap", iap_ok))
        ok = ok and iap_ok
    # RevenueCat paths
    if rc is None:
        checks.append(("rc", False))
        ok = False
    else:
        store_type = {a["id"]: a.get("type") for a in apps}
        ent = rc["entitlements"].get("pro")
        ent_ids = set()
        if ent:
            ent_ids = {(store_type.get(p.get("app_id")),
                        p.get("store_identifier")) for p in ent[1]}
        discount_refs = set()
        for lookup, (off, pkgs) in rc["offerings"].items():
            if lookup in ("discount", "welcome"):
                for pk in pkgs:
                    discount_refs.update(pk.get("_refs", []))
        prod_ids = {(store_type.get(p.get("app_id")),
                     p.get("store_identifier"))
                    for p in rc["products"]}
        rc_checks = {
            "ent_new_sub": ("app_store", f"{PKG}.{NEW_SUB[0]}") in ent_ids,
            "ent_new_iap": ("app_store", f"{PKG}.{NEW_IAP[0]}") in ent_ids,
            "ent_play_yearly_discount":
                ("play_store", "pro_yearly_discount:yearly-discount")
                in ent_ids,
            "ent_play_lifetime_discount":
                ("play_store", f"{PKG}.pro_lifetime_discount") in ent_ids,
            "ent_no_burned": not any(
                t == "app_store" and sid in BURNED for t, sid in ent_ids),
            "offering_new_sub":
                ("app_store", f"{PKG}.{NEW_SUB[0]}") in discount_refs,
            "offering_new_iap":
                ("app_store", f"{PKG}.{NEW_IAP[0]}") in discount_refs,
            "offering_play_yearly":
                ("play_store", "pro_yearly_discount:yearly-discount")
                in discount_refs,
            "offering_play_lifetime":
                ("play_store", f"{PKG}.pro_lifetime_discount")
                in discount_refs,
            "offering_no_burned": not any(
                t == "app_store" and sid in BURNED
                for t, sid in discount_refs),
            "burned_products_deleted": not any(
                t == "app_store" and sid in BURNED for t, sid in prod_ids),
        }
        log("VERIFY_RC", json.dumps(rc_checks))
        checks.append(("rc", all(rc_checks.values())))
        ok = ok and all(rc_checks.values())
    # review notes
    detail = review_detail(asc, info)
    notes = (detail or {}).get("attributes", {}).get("notes") or ""
    notes_ok = (NEW_SUB[0] in notes and NEW_IAP[0] in notes
                and not any(b in notes for b in BURNED))
    log("VERIFY_REVIEW_NOTES", "ok", notes_ok)
    checks.append(("review_notes", notes_ok))
    ok = ok and notes_ok
    log("VERIFY_RESULT", ok, checks)
    return ok


def apply_asc(asc, info, territories):
    live = bool(info["live"])
    log("APPLY_ASC live", live)
    # create yearly offer subscription in the current group
    pid = f"{PKG}.{NEW_SUB[0]}"
    if pid not in info["subs"]:
        yearly = info["subs"].get(f"{PKG}.pro_yearly")
        gid = (yearly or {}).get("group") or (
            info["groups"][0]["id"] if info["groups"] else None)
        if not gid:
            raise SystemExit("CREATE_NO_GROUP")
        st, data = asc.call("POST", "/v1/subscriptions", {"data": {
            "type": "subscriptions",
            "attributes": {"name": "Pro Yearly Offer", "productId": pid,
                           "familySharable": False,
                           "subscriptionPeriod": "ONE_YEAR",
                           "reviewNote": NOTE, "groupLevel": 2},
            "relationships": {"group": {"data": {
                "type": "subscriptionGroups", "id": gid}}}}})
        log("CREATE_SUB", pid, st)
        if st >= 400:
            raise SystemExit(f"CREATE_SUB_FAILED {st}")
    # create lifetime offer non-consumable
    pid = f"{PKG}.{NEW_IAP[0]}"
    if pid not in info["iaps"]:
        st, data = asc.call("POST", "/v2/inAppPurchases", {"data": {
            "type": "inAppPurchases",
            "attributes": {"name": "Pro Lifetime Offer", "productId": pid,
                           "inAppPurchaseType": "NON_CONSUMABLE",
                           "familySharable": False, "reviewNote": NOTE},
            "relationships": {"app": {"data": {"type": "apps",
                                               "id": info["id"]}}}}})
        log("CREATE_IAP", pid, st)
        if st >= 400:
            raise SystemExit(f"CREATE_IAP_FAILED {st}")
    # fresh read, then complete both (locs, availability, price, shot)
    info = asc_state(asc)
    raw = asc.shot_raw(info)
    e = info["subs"].get(f"{PKG}.{NEW_SUB[0]}")
    if e:
        asc.complete_sub(APP, NEW_SUB[0], e, NEW_SUB[1], territories,
                         raw, live)
    e = info["iaps"].get(f"{PKG}.{NEW_IAP[0]}")
    if e:
        import time as _time
        for _try in range(30):
            vers = asc.all(f"/v2/inAppPurchases/{e['obj']['id']}"
                           "/versions?limit=10")
            if vers:
                log("IAP_VERSION_READY", vers[0]["id"],
                    vers[0]["attributes"].get("state"))
                break
            _time.sleep(10)
        asc.complete_iap(APP, NEW_IAP[0], e, NEW_IAP[1], territories,
                         raw, live)
    # group localization for Spanish if missing
    for g in info["groups"]:
        glocs = asc.all(f"/v1/subscriptionGroups/{g['id']}"
                        "/subscriptionGroupLocalizations?limit=50")
        have = {l["attributes"].get("locale") for l in glocs}
        for locale in sorted(WANT_LOCALES - have):
            st, _ = asc.call("POST", "/v1/subscriptionGroupLocalizations",
                             {"data": {
                                 "type": "subscriptionGroupLocalizations",
                                 "attributes": {"locale": locale,
                                                "name": "Pro"},
                                 "relationships": {"subscriptionGroup": {
                                     "data": {"type": "subscriptionGroups",
                                              "id": g["id"]}}}}})
            log("GROUP_LOC", locale, st)
    # product review notes: no burned identifiers anywhere on Apple
    info = asc_state(asc)
    for pid, e in info["subs"].items():
        note = e["obj"]["attributes"].get("reviewNote") or ""
        if "discount" in note and "offer" not in note or \
                any(b in note for b in BURNED) or \
                "pro_yearly_discount" in note or \
                "pro_lifetime_discount" in note:
            sid = e["obj"]["id"]
            st, _ = asc.call("PATCH", f"/v1/subscriptions/{sid}",
                             {"data": {"type": "subscriptions", "id": sid,
                                       "attributes": {"reviewNote": NOTE}}})
            log("SUB_REVIEWNOTE_FIX", pid, st)
    for pid, e in info["iaps"].items():
        note = e["obj"]["attributes"].get("reviewNote") or ""
        if "pro_yearly_discount" in note or \
                "pro_lifetime_discount" in note or \
                any(b in note for b in BURNED):
            iid = e["obj"]["id"]
            st, _ = asc.call("PATCH", f"/v2/inAppPurchases/{iid}",
                             {"data": {"type": "inAppPurchases", "id": iid,
                                       "attributes": {"reviewNote": NOTE}}})
            log("IAP_REVIEWNOTE_FIX", pid, st)
    # app review notes: name the new offer products, drop burned ids
    detail = review_detail(asc, info)
    if detail:
        cur = detail["attributes"]
        notes = cur.get("notes") or ""
        new_notes = FULL_NOTES if len(notes.strip()) < 200 else notes
        for b in BURNED:
            new_notes = new_notes.replace(b, f"{PKG}.pro_yearly_offer"
                                          if "yearly" in b else
                                          f"{PKG}.pro_lifetime_offer")
        if NEW_SUB[0] not in new_notes or NEW_IAP[0] not in new_notes:
            new_notes = (new_notes.rstrip() + "\n\nPaid products (Apple): "
                         f"{PKG}.pro_weekly, {PKG}.pro_monthly, "
                         f"{PKG}.pro_yearly, {PKG}.pro_lifetime, plus the "
                         f"one-time offer {PKG}.pro_yearly_offer "
                         "(USD 17.99/year) and "
                         f"{PKG}.pro_lifetime_offer (USD 24.99) shown "
                         "when the first paywall is closed; closing the "
                         "offer goes to the home map. Every product "
                         "unlocks the same Pro entitlement.\n")
        if new_notes != notes:
            attrs = {k: cur.get(k) for k in
                     ("contactFirstName", "contactLastName", "contactPhone",
                      "contactEmail", "demoAccountRequired")
                     if cur.get(k) is not None}
            attrs["notes"] = new_notes
            st, _ = asc.call("PATCH",
                             f"/v1/appStoreReviewDetails/{detail['id']}",
                             {"data": {"type": "appStoreReviewDetails",
                                       "id": detail["id"],
                                       "attributes": attrs}})
            log("REVIEW_NOTES_PATCH", st)
    return asc_state(asc)


def apply_rc(proj, apps, state):
    pid = proj["id"]
    by_type = {a["type"]: a for a in apps}
    apple_app = by_type.get("app_store")
    if not apple_app:
        raise SystemExit("RC_NO_APPLE_APP")
    products = F.rc_items(f"/projects/{pid}/products?limit=100")
    by_key = {(p.get("app_id"), p.get("store_identifier")): p
              for p in products}
    # create the new Apple products in RevenueCat
    new_ids = {}
    for suf, rc_type in ((NEW_SUB[0], "subscription"),
                         (NEW_IAP[0], "non_consumable")):
        sid = f"{PKG}.{suf}"
        prod = by_key.get((apple_app["id"], sid))
        if prod is None:
            st, data = F.rc_call("POST", f"/projects/{pid}/products",
                                 {"store_identifier": sid,
                                  "app_id": apple_app["id"],
                                  "type": rc_type,
                                  "display_name":
                                      F.NAMES[suf]["en-US"][0]})
            log("RC_CREATE_PRODUCT", sid, st, data.get("id"))
            if st >= 400:
                raise SystemExit(f"RC_CREATE_FAILED {sid} {st}")
            prod = data
            by_key[(apple_app["id"], sid)] = prod
        new_ids[suf] = prod["id"]
    # entitlement pro: attach new first
    ents = F.rc_items(f"/projects/{pid}/entitlements?limit=100")
    ent = next((e for e in ents if e.get("lookup_key") == "pro"), None)
    if not ent:
        raise SystemExit("RC_NO_ENTITLEMENT_PRO")
    st, _ = F.rc_call(
        "POST", f"/projects/{pid}/entitlements/{ent['id']}"
                "/actions/attach_products",
        {"product_ids": list(new_ids.values())})
    log("RC_ENT_ATTACH_NEW", st)
    # remove the burned Apple products from every path, then delete them
    products = F.rc_items(f"/projects/{pid}/products?limit=100")
    burned = [p for p in products
              if p.get("app_id") == apple_app["id"]
              and p.get("store_identifier") in BURNED]
    for p in burned:
        st, _ = F.rc_call(
            "POST", f"/projects/{pid}/entitlements/{ent['id']}"
                    "/actions/detach_products",
            {"product_ids": [p["id"]]})
        log("RC_ENT_DETACH_BURNED", p.get("store_identifier"), st)
        for o in F.rc_items(f"/projects/{pid}/offerings?limit=100"):
            for pk in F.rc_items(f"/projects/{pid}/offerings/{o['id']}"
                                 "/packages?limit=100"):
                attached = F.rc_items(f"/projects/{pid}/packages/{pk['id']}"
                                      "/products?limit=100")
                hit = [x for x in attached
                       if ((x.get("product") or {}).get("id")
                           or x.get("product_id")) == p["id"]]
                if hit:
                    st, _ = F.rc_call(
                        "POST", f"/projects/{pid}/packages/{pk['id']}"
                                "/actions/detach_products",
                        {"product_ids": [p["id"]]})
                    log("RC_PACKAGE_DETACH_BURNED",
                        p.get("store_identifier"),
                        o.get("lookup_key"), pk.get("lookup_key"), st)
        st, _ = F.rc_call("DELETE", f"/projects/{pid}/products/{p['id']}")
        log("RC_DELETE_BURNED", p.get("store_identifier"), p["id"], st)
    # discount offering packages: attach new beside the Play products
    offerings = F.rc_items(f"/projects/{pid}/offerings?limit=100")
    off = next((o for o in offerings
                if o.get("lookup_key") in ("discount", "welcome")), None)
    if not off:
        st, data = F.rc_call("POST", f"/projects/{pid}/offerings",
                             {"lookup_key": "discount",
                              "display_name": "Discount"})
        log("RC_CREATE_OFFERING discount", st)
        off = data if st < 400 else None
    if not off:
        raise SystemExit("RC_NO_DISCOUNT_OFFERING")
    pkgs = F.rc_items(f"/projects/{pid}/offerings/{off['id']}"
                      "/packages?limit=100")
    pkg_map = {p.get("lookup_key"): p for p in pkgs}
    for suf, key in ((NEW_SUB[0], "$rc_yearly"),
                     (NEW_IAP[0], "$rc_lifetime")):
        # reuse the package that already holds the Play discount product
        play_sid = ("pro_yearly_discount:yearly-discount"
                    if suf == NEW_SUB[0]
                    else f"{PKG}.pro_lifetime_discount")
        target_pkg = None
        for p in pkgs:
            attached = F.rc_items(f"/projects/{pid}/packages/{p['id']}"
                                  "/products?limit=100")
            sids = {(x.get("product") or x).get("store_identifier")
                    for x in attached}
            if play_sid in sids:
                target_pkg = p
                break
        if target_pkg is None:
            target_pkg = pkg_map.get(key)
        if target_pkg is None:
            st, data = F.rc_call(
                "POST", f"/projects/{pid}/offerings/{off['id']}/packages",
                {"lookup_key": key,
                 "display_name": key.replace("$rc_", "").title(),
                 "position": 1})
            log("RC_CREATE_PACKAGE", key, st)
            target_pkg = data if st < 400 else None
        if not target_pkg:
            raise SystemExit(f"RC_NO_PACKAGE {key}")
        st, _ = F.rc_call(
            "POST", f"/projects/{pid}/packages/{target_pkg['id']}"
                    "/actions/attach_products",
            {"products": [{"product_id": new_ids[suf],
                           "eligibility_criteria": "all"}]})
        log("RC_PACKAGE_ATTACH_NEW", suf, target_pkg.get("lookup_key"), st)
    return F.rc_read(PKG, proj, apps)


def main():
    log("MODE", MODE, "pkg", PKG,
        "new", [f"{PKG}.{NEW_SUB[0]}", f"{PKG}.{NEW_IAP[0]}"],
        "prices", NEW_SUB[1], NEW_IAP[1])
    play_state()
    asc = F.Asc(F.asc_token())
    territories = [t["id"] for t in asc.all("/v1/territories?limit=200")]
    log("TERRITORIES", len(territories))
    info = asc_state(asc)
    if info is None:
        raise SystemExit("IDENTITY_FAIL")
    review_detail(asc, info)
    proj, apps, rc = rc_state()
    if APPLY:
        info = apply_asc(asc, info, territories)
        if proj is None:
            raise SystemExit("RC_NOT_FOUND_APPLY_ABORTED_AFTER_ASC")
        rc = apply_rc(proj, apps, rc)
        info = asc_state(asc)
    ok = verify(asc, info, proj, apps, rc)
    log("RESULT", MODE, "ok", ok)
    if APPLY and not ok:
        raise SystemExit("APPLY_VERIFY_FAILED")


if __name__ == "__main__":
    main()
