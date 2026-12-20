#!/usr/bin/env python3
"""asvabprep only: replace burned Apple discount ids with clean offer ids.

Burned (V1-only CREATED, cannot delete/recreate):
  com.roidnet.asvabprep.pro_yearly_discount
  com.roidnet.asvabprep.pro_lifetime_discount
New Apple only:
  com.roidnet.asvabprep.pro_yearly_offer   $19.99/year subscription
  com.roidnet.asvabprep.pro_lifetime_offer $29.99 non-consumable
Google Play keeps its discount identifiers untouched.
Modes: probe | apply | verify. No submit/publish/withdraw, no certs.
429 is handled as hard stop inside fleet_products_resume.http.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
import fleet_products_resume as F

MODE = sys.argv[1] if len(sys.argv) > 1 else "probe"
APP = "asvabprep"
PKG = "com.roidnet.asvabprep"
BURNED = [f"{PKG}.pro_yearly_discount", f"{PKG}.pro_lifetime_discount"]
NEW = {"pro_yearly_offer": 19.99, "pro_lifetime_offer": 29.99}

# App languages on Apple (live): en-US, ar-SA, es-MX.
F.APPS[APP]["es"] = True
F.NAMES["pro_yearly_offer"] = {
    "en-US": ("Pro Yearly Offer", "All questions and no ads, for a year."),
    "ar-SA": ("برو سنوي - عرض", "كل الأسئلة بلا إعلانات لسنة."),
    "es-MX": ("Pro anual - oferta",
              "Todo sin anuncios, un año."),
}
F.NAMES["pro_lifetime_offer"] = {
    "en-US": ("Pro Lifetime Offer", "Pay once. Unlocked forever, no renewal."),
    "ar-SA": ("برو مدى الحياة - عرض", "دفعة واحدة، مفتوح للأبد بلا تجديد."),
    "es-MX": ("Pro de por vida - oferta",
              "Un pago. Todo abierto, sin renovar."),
}


def note(app):
    return ("Pro products unlock the full ASVAB question bank (the first "
            "35% of every section, capped at 100 questions, is free) and "
            "remove all ads. No account is needed. RevenueCat validates "
            "purchases and restore. The offer products "
            "(pro_yearly_offer, pro_lifetime_offer on Apple) are the same "
            "Pro entitlement at a lower price, shown once when the first "
            "paywall is closed; closing that offer returns home.")


F.review_note = note


FULL_NOTES = """ASVAB Prep 2027 is an independent study app for the ASVAB military entrance test. It is not affiliated with or endorsed by the U.S. Department of Defense or any branch of the armed forces. All 1104 practice questions are original, written for this app.

Audience: people preparing for the ASVAB. No account, no sign-up, no demo credentials needed. Everything works offline on the device.

Free and paid access: 35% of every section is free (383 questions), with the free/locked counts shown per section. Every explanation is free. A rewarded ad opens 10 more questions in a section. Pro (subscription or lifetime) opens all questions and removes ads. Closing the first paywall shows a discount offer with real offer products; closing that returns home.

What each purchase unlocks (all unlock the same Pro entitlement): pro_weekly, pro_monthly, pro_yearly and pro_yearly_offer are auto-renewing subscriptions; pro_lifetime and pro_lifetime_offer are one-time purchases. Prices are shown from the store in the app.

External services: RevenueCat (purchases/entitlement) and Google AdMob with UMP consent (banner, interstitial, app-open, native, rewarded; Pro removes all). No App Tracking Transparency request and no tracking. No backend, no user data leaves the device except through those SDKs.

Regional differences: none in content. Interface in English, Arabic (RTL), and Spanish; questions stay in English because the real ASVAB is in English, and the app states this. Assembling Objects is not included because it needs figure-based items; the listing says so."""


def avail_count(asc, kind, oid):
    if kind == "sub":
        path = f"/v1/subscriptions/{oid}/subscriptionAvailability"
    else:
        path = f"/v2/inAppPurchases/{oid}/inAppPurchaseAvailability"
    st, data = asc.call("GET", path, quiet=True)
    d = data.get("data") or {}
    rel = ((d.get("relationships") or {}).get("availableTerritories") or {})
    related = ((rel.get("links") or {}).get("related") or "")
    if related:
        terrs = asc.all(related.replace(
            "https://api.appstoreconnect.apple.com", "") + "?limit=200")
        if terrs:
            return len(terrs)
    if d.get("id"):
        base = ("/v1/subscriptionAvailabilities/" if kind == "sub"
                else "/v1/inAppPurchaseAvailabilities/")
        terrs = asc.all(f"{base}{d['id']}/availableTerritories?limit=200")
        return len(terrs)
    return 0


def review_detail(asc, info, apply=False):
    for v in asc.all(f"/v1/apps/{info['id']}/appStoreVersions?limit=10"):
        st, data = asc.call(
            "GET", f"/v1/appStoreVersions/{v['id']}/appStoreReviewDetail",
            quiet=True)
        d = data.get("data")
        F.log("REVIEW_DETAIL", v["id"],
              v["attributes"].get("versionString"),
              v["attributes"].get("appStoreState"), st,
              "exists", bool(d))
        if not d:
            continue
        notes = (d.get("attributes") or {}).get("notes") or ""
        F.log("REVIEW_NOTES_LEN", len(notes),
              "burned_yearly", "pro_yearly_discount" in notes,
              "burned_lifetime", "pro_lifetime_discount" in notes,
              "offer_yearly", "pro_yearly_offer" in notes,
              "offer_lifetime", "pro_lifetime_offer" in notes)
        if notes:
            F.log("REVIEW_NOTES_TEXT", json.dumps(notes)[:2000])
        if apply and (not notes or "pro_yearly_discount" in notes
                      or "pro_lifetime_discount" in notes):
            new = FULL_NOTES
            st2, _ = asc.call(
                "PATCH", f"/v1/appStoreReviewDetails/{d['id']}",
                {"data": {"type": "appStoreReviewDetails", "id": d["id"],
                          "attributes": {"notes": new}}})
            F.log("REVIEW_NOTES_PATCH", st2)
            st3, data3 = asc.call(
                "GET", f"/v1/appStoreVersions/{v['id']}/appStoreReviewDetail",
                quiet=True)
            n3 = ((data3.get("data") or {}).get("attributes") or {}).get("notes") or ""
            F.log("REVIEW_NOTES_AFTER", st3, len(n3),
                  "burned", ("pro_yearly_discount" in n3
                             or "pro_lifetime_discount" in n3),
                  "offer", ("pro_yearly_offer" in n3
                            and "pro_lifetime_offer" in n3))


def probe(asc):
    info = asc.read_app(PKG)
    if info is None:
        F.log("IDENTITY_FAIL", PKG)
        return None
    v1 = asc.all(f"/v1/apps/{info['id']}/inAppPurchases?limit=50")
    F.log("V1_IAPS", [(x["attributes"].get("productId"),
                       x["attributes"].get("state"),
                       x["attributes"].get("inAppPurchaseType")) for x in v1])
    for suf in list(NEW) + ["pro_yearly_discount", "pro_lifetime_discount"]:
        pid = f"{PKG}.{suf}"
        F.log("ID_CHECK", pid,
              "v1", any(x["attributes"].get("productId") == pid for x in v1),
              "sub", pid in info["subs"], "iap", pid in info["iaps"])
    for pid, e in info["subs"].items():
        a = e["obj"]["attributes"]
        F.log("SUB_ATTRS", pid, "groupLevel", a.get("groupLevel"),
              "familySharable", a.get("familySharable"),
              "descs", [(l["attributes"].get("locale"),
                         l["attributes"].get("description"))
                        for l in e["locs"]],
              "avail_territories", avail_count(asc, "sub", e["obj"]["id"]))
    for pid, e in info["iaps"].items():
        F.log("IAP_ATTRS", pid,
              "descs", [(l["attributes"].get("locale"),
                         l["attributes"].get("description"))
                        for l in e["locs"]],
              "avail_territories", avail_count(asc, "iap", e["obj"]["id"]))
    review_detail(asc, info)
    return info


def rc_state():
    rc_map = F.rc_discover([PKG]) if F.RC_KEY else {}
    if PKG not in rc_map:
        F.log("RC_NOT_FOUND", PKG)
        return None, None, None
    proj, apps = rc_map[PKG]
    state = F.rc_read(PKG, proj, apps)
    return proj, apps, state


def play_read():
    ptoken = F.play_token()
    if not ptoken:
        F.log("PLAY_NO_TOKEN")
        return
    play = F.Play(ptoken, PKG)
    subs, otps = play.read()
    F.log("PLAY_COUNTS", "subs", len(subs), "otps", len(otps),
          "otp_ids", sorted(otps))
    for suf in ("pro_yearly_discount", "pro_lifetime_discount",
                "pro_yearly_offer", "pro_lifetime_offer"):
        us, bp = play.us_price(subs, otps, suf)
        F.log("PLAY_ID", suf, "us", F.fmt(us), "plan", bp)


def apply_apple(asc, territories):
    info = probe(asc)
    if info is None or info["live"]:
        F.log("APPLY_SKIP", "live_or_identity", bool(info and info["live"]))
        return False
    # yearly offer subscription in existing group
    pid = f"{PKG}.pro_yearly_offer"
    if pid not in info["subs"]:
        if not info["groups"]:
            F.log("NO_GROUP")
            return False
        gid = info["groups"][0]["id"]
        st, data = asc.call("POST", "/v1/subscriptions", {"data": {
            "type": "subscriptions",
            "attributes": {"name": "Pro Yearly Offer", "productId": pid,
                           "familySharable": False,
                           "subscriptionPeriod": "ONE_YEAR",
                           "reviewNote": note(APP), "groupLevel": 2},
            "relationships": {"group": {"data": {
                "type": "subscriptionGroups", "id": gid}}}}})
        F.log("CREATE_SUB", pid, st, json.dumps(data)[:500] if st >= 400 else "")
        if st >= 400:
            return False
    pid = f"{PKG}.pro_lifetime_offer"
    if pid not in info["iaps"]:
        st, data = asc.call("POST", "/v2/inAppPurchases", {"data": {
            "type": "inAppPurchases",
            "attributes": {"name": "Pro Lifetime Offer", "productId": pid,
                           "inAppPurchaseType": "NON_CONSUMABLE",
                           "familySharable": False,
                           "reviewNote": note(APP)},
            "relationships": {"app": {"data": {"type": "apps",
                                               "id": info["id"]}}}}})
        F.log("CREATE_IAP", pid, st, json.dumps(data)[:500] if st >= 400 else "")
        if st >= 400:
            return False
    info = asc.read_app(PKG)
    raw = asc.shot_raw(info)
    F.log("SHOT_RAW", len(raw) if raw else None)
    e = info["subs"].get(f"{PKG}.pro_yearly_offer")
    if e:
        asc.complete_sub(APP, "pro_yearly_offer", e, NEW["pro_yearly_offer"],
                         territories, raw, False)
    e = info["iaps"].get(f"{PKG}.pro_lifetime_offer")
    if e:
        asc.complete_iap(APP, "pro_lifetime_offer", e,
                         NEW["pro_lifetime_offer"], territories, raw, False)
    review_detail(asc, info, apply=True)
    return True


def apply_rc():
    proj, apps, state = rc_state()
    if not proj:
        return False
    pid = proj["id"]
    by_type = {a["type"]: a for a in apps}
    apple = by_type.get("app_store")
    if not apple:
        F.log("RC_NO_APPLE_APP")
        return False
    have = {(p.get("app_id"), p.get("store_identifier")): p
            for p in state["products"]}
    new_ids = {}
    for suf, rc_type, disp in (
            ("pro_yearly_offer", "subscription", "Pro Yearly Offer"),
            ("pro_lifetime_offer", "non_consumable", "Pro Lifetime Offer")):
        sid = f"{PKG}.{suf}"
        prod = have.get((apple["id"], sid))
        if prod is None:
            st, data = F.rc_call("POST", f"/projects/{pid}/products",
                                 {"store_identifier": sid,
                                  "app_id": apple["id"], "type": rc_type,
                                  "display_name": disp})
            F.log("RC_PRODUCT_CREATE", sid, st)
            if st >= 400:
                return False
            prod = data
        new_ids[suf] = prod["id"]
    burned_ids = [have[(apple["id"], b)]["id"] for b in BURNED
                  if (apple["id"], b) in have]
    F.log("RC_BURNED_PRODUCT_IDS", burned_ids, "NEW_IDS", new_ids)
    # entitlement: attach new, detach burned Apple only
    ent, _attached = state["entitlements"].get("pro", (None, []))
    if ent:
        st, _ = F.rc_call(
            "POST",
            f"/projects/{pid}/entitlements/{ent['id']}/actions/attach_products",
            {"product_ids": list(new_ids.values())})
        F.log("RC_ENT_ATTACH_NEW", st)
        if burned_ids:
            st, data = F.rc_call(
                "POST",
                f"/projects/{pid}/entitlements/{ent['id']}"
                "/actions/detach_products",
                {"product_ids": burned_ids})
            F.log("RC_ENT_DETACH_BURNED", st,
                  json.dumps(data)[:300] if st >= 400 else "")
    # discount offering packages: attach new, detach burned everywhere
    burned_by_sid = {b: have[(apple["id"], b)]["id"] for b in BURNED
                     if (apple["id"], b) in have}
    for lookup, (off, pkgs) in state["offerings"].items():
        for pk in pkgs:
            attached = [burned_by_sid[b] for b in BURNED
                        if ("app_store", b) in pk.get("_refs", [])
                        and b in burned_by_sid]
            if attached:
                st, data = F.rc_call(
                    "POST",
                    f"/projects/{pid}/packages/{pk['id']}"
                    "/actions/detach_products",
                    {"product_ids": attached})
                F.log("RC_PKG_DETACH_BURNED", lookup, pk.get("lookup_key"),
                      st, json.dumps(data)[:200] if st >= 400 else "")
    off, pkgs = state["offerings"].get("discount", (None, []))
    if off is None:
        off, pkgs = state["offerings"].get("welcome", (None, []))
    if off is None:
        F.log("RC_NO_DISCOUNT_OFFERING")
        return False
    pkg_map = {pk.get("lookup_key"): pk for pk in pkgs}
    for suf, key in (("pro_yearly_offer", "$rc_yearly"),
                     ("pro_lifetime_offer", "$rc_lifetime")):
        pk = pkg_map.get(key) or pkg_map.get("$rc_annual" if suf == "pro_yearly_offer" else key)
        if pk is None:
            F.log("RC_NO_PACKAGE", key, list(pkg_map))
            return False
        st, _ = F.rc_call(
            "POST", f"/projects/{pid}/packages/{pk['id']}/actions/attach_products",
            {"products": [{"product_id": new_ids[suf],
                           "eligibility_criteria": "all"}]})
        F.log("RC_PKG_ATTACH_NEW", suf, key, st)
    return True


def verify(asc):
    info = probe(asc)
    ok = bool(info)
    if info:
        for suf, target in NEW.items():
            pid = f"{PKG}.{suf}"
            e = info["subs"].get(pid) or info["iaps"].get(pid)
            if not e:
                F.log("VERIFY_MISSING", pid)
                ok = False
                continue
            kind = "sub" if pid in info["subs"] else "iap"
            usa = e.get("usa")
            if usa is None and e.get("prices"):
                usa = next((x for t, x in e["prices"] if t == "USA"), None)
            locs = sorted(l["attributes"].get("locale") for l in e["locs"])
            terr = avail_count(asc, kind, e["obj"]["id"])
            shot = e.get("shot") or {}
            shot_state = ((shot.get("attributes") or {})
                          .get("assetDeliveryState") or {}).get("state")
            good = (e["obj"]["attributes"].get("state") == "READY_TO_SUBMIT"
                    and usa is not None and abs(float(usa) - target) < 0.005
                    and locs == ["ar-SA", "en-US", "es-MX"]
                    and terr >= 175 and shot_state == "COMPLETE"
                    and bool(e["obj"]["attributes"].get("reviewNote")))
            F.log("VERIFY_APPLE", pid, e["obj"]["id"],
                  e["obj"]["attributes"].get("state"), "usa", usa,
                  "target", target, "locs", locs, "territories", terr,
                  "price_rows", e.get("rows"), "shot", shot_state,
                  "reviewNote", bool(e["obj"]["attributes"].get("reviewNote")),
                  "ok", good)
            ok = ok and good
    proj, apps, state = rc_state()
    if state:
        store_ids = state["store_ids"]
        ent, attached = state["entitlements"].get("pro", (None, []))
        ent_refs = sorted((store_ids.get(p.get("app_id")),
                           p.get("store_identifier")) for p in attached)
        F.log("VERIFY_RC_ENT", ent_refs)
        for b in BURNED:
            if ("app_store", b) in ent_refs:
                F.log("VERIFY_RC_BURNED_IN_ENT", b)
                ok = False
        for suf in NEW:
            if ("app_store", f"{PKG}.{suf}") not in ent_refs:
                F.log("VERIFY_RC_NEW_NOT_IN_ENT", suf)
                ok = False
        if ("play_store", "pro_yearly_discount:yearly-discount") not in ent_refs:
            F.log("VERIFY_RC_PLAY_YEARLY_DISCOUNT_NOT_IN_ENT")
            ok = False
        if ("play_store", f"{PKG}.pro_lifetime_discount") not in ent_refs:
            F.log("VERIFY_RC_PLAY_LIFETIME_DISCOUNT_NOT_IN_ENT")
            ok = False
        for lookup, (off, pkgs) in state["offerings"].items():
            for pk in pkgs:
                for b in BURNED:
                    if ("app_store", b) in pk.get("_refs", []):
                        F.log("VERIFY_RC_BURNED_IN_PKG", lookup,
                              pk.get("lookup_key"), b)
                        ok = False
        disc = state["offerings"].get("discount") or state["offerings"].get("welcome")
        if disc:
            refs = [sid for pk in disc[1] for _t, sid in pk.get("_refs", [])]
            F.log("VERIFY_RC_DISCOUNT_REFS", sorted(refs))
            for suf in NEW:
                if f"{PKG}.{suf}" not in refs:
                    ok = False
            # Play discount identifiers must remain
            if "pro_yearly_discount:yearly-discount" not in refs:
                F.log("VERIFY_RC_PLAY_YEARLY_DISCOUNT_MISSING")
                ok = False
            if f"{PKG}.pro_lifetime_discount" not in refs:
                # play lifetime discount shares this string; check platform
                play_refs = [sid for pk in disc[1]
                             for t, sid in pk.get("_refs", [])
                             if t == "play_store"]
                F.log("VERIFY_RC_PLAY_REFS", play_refs)
                ok = False
            else:
                play_refs = [sid for pk in disc[1]
                             for t, sid in pk.get("_refs", [])
                             if t == "play_store"]
                apple_refs = [sid for pk in disc[1]
                              for t, sid in pk.get("_refs", [])
                              if t == "app_store"]
                F.log("VERIFY_RC_PLAY_REFS", play_refs,
                      "APPLE_REFS", apple_refs)
                if f"{PKG}.pro_lifetime_discount" not in play_refs:
                    ok = False
                if any(b in apple_refs for b in BURNED):
                    ok = False
    else:
        ok = False
    play_read()
    F.log("VERIFY_RESULT", ok)
    return ok


def main():
    F.log("MODE", MODE, PKG, "new", NEW)
    asc = F.Asc(F.asc_token())
    territories = [t["id"] for t in asc.all("/v1/territories?limit=200")]
    F.log("TERRITORIES", len(territories))
    if MODE == "probe":
        probe(asc)
        rc_state()
        play_read()
    elif MODE == "apply":
        ok1 = apply_apple(asc, territories)
        F.log("APPLY_APPLE", ok1)
        ok2 = apply_rc() if ok1 else False
        F.log("APPLY_RC", ok2)
        verify(asc)
    elif MODE == "verify":
        verify(asc)
    else:
        F.log("UNKNOWN_MODE", MODE)


if __name__ == "__main__":
    main()
