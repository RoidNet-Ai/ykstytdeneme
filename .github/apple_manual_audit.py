#!/usr/bin/env python3
"""Apple manual-items audit / safe-apply for worked RoidNet apps only.

Guard: bundle must be com.roidnet.* AND in .github/factory_apps.json (worked
list). External/client apps are counted as excluded and never read further
or touched. Official App Store Connect API only. No certificates, no signing.
Modes: audit (read-only) / apply (whitelisted safe fixes on editable
versions/app-infos only, each verified by independent read-back).
Hard stop on HTTP 429 (partial report is still written).
Secrets from CI env only, never printed.
"""
import argparse, base64, json, os, sys, time, urllib.error, urllib.request
from collections import Counter
from pathlib import Path

PHONE = "+905510185488"
EMAIL = "info@roidnet.com"
PRIVACY_URL = "https://roidnet.com/links/app-privacy.html"
TERMS_URL = "https://roidnet.com/links/app-terms.html"
SITE_URL = "https://roidnet.com"
ASC_KEY_ID = "XNCL6YSP92"
ASC_ISSUER = "b2ce6a35-e81a-49bf-8d70-71266b8ae739"
BASE = "https://api.appstoreconnect.apple.com"
EDITABLE = {"PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED",
            "METADATA_REJECTED", "INVALID_BINARY", "READY_FOR_REVIEW"}
IN_REVIEW = {"WAITING_FOR_REVIEW", "IN_REVIEW", "WAITING_FOR_EXPORT_COMPLIANCE"}
# Slugs where shared-location could plausibly be true: never auto-answer.
SHARED_LOCATION_REVIEW = ("wassel",)
NO_ADS = {"nooraniqaida.learnquran"}


class RateLimited(Exception):
    pass


def b64u(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


class ASC:
    def __init__(self):
        self.token = None
        self.token_at = 0
        self.calls = 0
        self.statuses = Counter()

    def _token(self):
        if self.token and time.time() - self.token_at < 600:
            return self.token
        key = os.environ.get("ASC_KEY_P8") or ""
        if not key:
            raise SystemExit("ASC_KEY_P8 absent")
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec, utils
        pem = key if "BEGIN" in key else (
            "-----BEGIN PRIVATE KEY-----\n" + key + "\n-----END PRIVATE KEY-----")
        priv = serialization.load_pem_private_key(pem.encode(), None)
        now = int(time.time())
        head = b64u(json.dumps({"alg": "ES256", "kid": ASC_KEY_ID, "typ": "JWT"}).encode())
        pay = b64u(json.dumps({"iss": ASC_ISSUER, "iat": now, "exp": now + 900,
                               "aud": "appstoreconnect-v1"}).encode())
        der = priv.sign(f"{head}.{pay}".encode(), ec.ECDSA(hashes.SHA256()))
        r, s = utils.decode_dss_signature(der)
        self.token = f"{head}.{pay}.{b64u(r.to_bytes(32, 'big') + s.to_bytes(32, 'big'))}"
        self.token_at = time.time()
        return self.token

    def call(self, method, path, body=None):
        url = path if path.startswith("http") else BASE + path
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": f"Bearer {self._token()}",
            "Accept": "application/json", "Content-Type": "application/json"})
        self.calls += 1
        time.sleep(0.12)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read().decode("utf-8", "replace")
                self.statuses[resp.status] += 1
                return resp.status, (json.loads(raw) if raw else {})
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", "replace")
            self.statuses[e.code] += 1
            if e.code == 429:
                raise RateLimited(f"429 on {method} {path.split('?')[0]}")
            try:
                return e.code, json.loads(raw)
            except Exception:
                return e.code, {"raw": raw[:300]}
        except Exception as e:
            self.statuses[0] += 1
            return 0, {"error": type(e).__name__}

    def get_all(self, path, cap=400):
        items, included, url = [], [], path
        while url and len(items) < cap:
            st, d = self.call("GET", url)
            if st >= 400 or not isinstance(d, dict):
                return st, items, included, d
            items += d.get("data") or []
            included += d.get("included") or []
            url = (d.get("links") or {}).get("next")
        return 200, items, included, {}


def worked_apps():
    data = json.loads(Path(".github/factory_apps.json").read_text())
    return [(s, p) for s, p in data.get("apps", []) if p.startswith("com.roidnet.")]


def err_text(d):
    if isinstance(d, dict):
        errs = d.get("errors") or []
        if errs:
            return "; ".join(f"{e.get('status')} {e.get('code')} {e.get('title')}" for e in errs)[:300]
        return str(d)[:200]
    return str(d)[:200]


def audit_app(asc, slug, pkg, app):
    rec = {"slug": slug, "package": pkg, "exists": bool(app)}
    if not app:
        return rec
    aid = app["id"]
    a = app.get("attributes") or {}
    rec.update(app_id=aid, name=a.get("name"), primary_locale=a.get("primaryLocale"),
               content_rights=a.get("contentRightsDeclaration"),
               made_for_kids=a.get("isOrEverWasMadeForKids"),
               subscription_status_url=bool(a.get("subscriptionStatusUrl")),
               accessibility_url=a.get("accessibilityUrl"))
    # App infos + categories + age rating declaration
    st, infos, inc, d = asc.get_all(
        f"/v1/apps/{aid}/appInfos?limit=10&include=primaryCategory,secondaryCategory,"
        f"primarySubcategoryOne,primarySubcategoryTwo,secondarySubcategoryOne,"
        f"secondarySubcategoryTwo,ageRatingDeclaration")
    rec["app_infos_status"] = st
    cats = {x["id"]: (x.get("attributes") or {}).get("platforms") and x["id"] for x in inc
            if x.get("type") == "appCategories"}
    rec["app_infos"] = []
    rec["age_rating"] = None
    for info in infos:
        ia = info.get("attributes") or {}
        rel = info.get("relationships") or {}
        def cat(name):
            r = (rel.get(name) or {}).get("data")
            return r["id"] if r else None
        entry = {"id": info["id"], "state": ia.get("appStoreState"),
                 "primary_category": cat("primaryCategory"),
                 "secondary_category": cat("secondaryCategory")}
        st2, locs, _, d2 = asc.get_all(
            f"/v1/appInfos/{info['id']}/appInfoLocalizations?limit=50")
        entry["localizations_status"] = st2
        entry["localizations"] = [
            {"id": x["id"], "locale": (x.get("attributes") or {}).get("locale"),
             "name": bool((x.get("attributes") or {}).get("name")),
             "subtitle": bool((x.get("attributes") or {}).get("subtitle")),
             "privacy_policy_url": (x.get("attributes") or {}).get("privacyPolicyUrl"),
             "privacy_choices_url": (x.get("attributes") or {}).get("privacyChoicesUrl")}
            for x in locs]
        rec["app_infos"].append(entry)
    for x in inc:
        if x.get("type") == "ageRatingDeclarations":
            rec["age_rating"] = {"id": x["id"], "attributes": x.get("attributes") or {}}
    # Versions
    st, vers, vinc, d = asc.get_all(
        f"/v1/apps/{aid}/appStoreVersions?limit=5&filter[platform]=IOS&include=build"
        f"&fields[appStoreVersions]=versionString,appStoreState,releaseType,copyright,"
        f"earliestReleaseDate,downloadable,createdDate,platform"
        f"&fields[builds]=version,processingState,usesNonExemptEncryption,uploadedDate")
    rec["versions_status"] = st
    builds = {x["id"]: x.get("attributes") or {} for x in vinc if x.get("type") == "builds"}
    rec["versions"] = []
    for v in vers:
        va = v.get("attributes") or {}
        brel = ((v.get("relationships") or {}).get("build") or {}).get("data")
        rec["versions"].append({
            "id": v["id"], "version": va.get("versionString"),
            "state": va.get("appStoreState"), "release_type": va.get("releaseType"),
            "copyright": va.get("copyright"), "downloadable": va.get("downloadable"),
            "earliest_release_date": va.get("earliestReleaseDate"),
            "build_id": brel["id"] if brel else None,
            "build": builds.get(brel["id"]) if brel else None})
    target = next((v for v in rec["versions"] if v["state"] in EDITABLE), None) \
        or (rec["versions"][0] if rec["versions"] else None)
    rec["target"] = target
    if target:
        vid = target["id"]
        st, locs, linc, d = asc.get_all(
            f"/v1/appStoreVersions/{vid}/appStoreVersionLocalizations?limit=50"
            f"&include=appScreenshotSets,appPreviewSets")
        shot_sets = {}
        for x in linc:
            if x.get("type") == "appScreenshotSets":
                shot_sets[x["id"]] = {
                    "display": (x.get("attributes") or {}).get("screenshotDisplayType"),
                    "count": len(((x.get("relationships") or {}).get("appScreenshots")
                                  or {}).get("data") or [])}
        rec["version_localizations_status"] = st
        rec["version_localizations"] = []
        for x in locs:
            xa = x.get("attributes") or {}
            desc = xa.get("description") or ""
            sids = [s["id"] for s in
                    (((x.get("relationships") or {}).get("appScreenshotSets") or {})
                     .get("data") or [])]
            rec["version_localizations"].append({
                "id": x["id"], "locale": xa.get("locale"),
                "description_len": len(desc),
                "has_terms_link": TERMS_URL in desc or "app-terms" in desc,
                "has_privacy_link": PRIVACY_URL in desc or "app-privacy" in desc,
                "keywords_len": len(xa.get("keywords") or ""),
                "promo": bool(xa.get("promotionalText")),
                "whats_new": bool(xa.get("whatsNew")),
                "support_url": xa.get("supportUrl"),
                "marketing_url": xa.get("marketingUrl"),
                "screenshot_sets": [shot_sets.get(s) for s in sids]})
        st, bd = asc.call("GET", f"/v1/appStoreVersions/{vid}/build")
        if isinstance(bd, dict) and bd.get("data"):
            ba2 = bd["data"].get("attributes") or {}
            target["build_id"] = bd["data"]["id"]
            target["build"] = {"version": ba2.get("version"),
                               "processingState": ba2.get("processingState"),
                               "usesNonExemptEncryption": ba2.get("usesNonExemptEncryption")}
        rec["build_status"] = st
        st, rd = asc.call("GET", f"/v1/appStoreVersions/{vid}/appStoreReviewDetail")
        data = rd.get("data") if isinstance(rd, dict) else None
        rec["review_detail_status"] = st
        if data:
            ra = data.get("attributes") or {}
            rec["review_detail"] = {
                "id": data["id"], "contact_first_name": bool(ra.get("contactFirstName")),
                "contact_last_name": bool(ra.get("contactLastName")),
                "contact_phone": ra.get("contactPhone"),
                "contact_email": ra.get("contactEmail"),
                "demo_required": ra.get("demoAccountRequired"),
                "demo_name": bool(ra.get("demoAccountName")),
                "notes_len": len(ra.get("notes") or "")}
        else:
            rec["review_detail"] = None
    # Availability: relationship read, then territory rows (v2)
    st, av = asc.call("GET", f"/v1/apps/{aid}/appAvailabilityV2")
    rec["availability_status"] = st
    if st < 400 and isinstance(av, dict) and av.get("data"):
        rec["available_in_new_territories"] = (
            (av.get("data") or {}).get("attributes") or {}).get("availableInNewTerritories")
        st2, tas, tinc, _ = asc.get_all(
            f"/v2/appAvailabilities/{aid}/territoryAvailabilities?limit=200&include=territory")
        rec["territory_rows_status"] = st2
        rec["territories_total"] = len(tas)
        rec["territories_available"] = sum(
            1 for x in tas if (x.get("attributes") or {}).get("available"))
        terr = {x["id"]: x["id"] for x in tinc if x.get("type") == "territories"}
        rec["territories_unavailable"] = [
            ((x.get("relationships") or {}).get("territory") or {}).get("data", {}).get("id")
            for x in tas if not (x.get("attributes") or {}).get("available")]
    # Products
    st, iaps, _, d = asc.get_all(f"/v1/apps/{aid}/inAppPurchasesV2?limit=50"
                                 f"&fields[inAppPurchases]=productId,state,name")
    rec["iap_status"] = st
    rec["iap_states"] = dict(Counter((x.get("attributes") or {}).get("state") for x in iaps))
    st, groups, _, d = asc.get_all(f"/v1/apps/{aid}/subscriptionGroups?limit=10")
    rec["subscription_groups"] = len(groups)
    sub_states = Counter()
    for g in groups[:5]:
        st2, subs, _, _ = asc.get_all(
            f"/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50"
            f"&fields[subscriptions]=productId,state")
        for x in subs:
            sub_states[(x.get("attributes") or {}).get("state")] += 1
    rec["subscription_states"] = dict(sub_states)
    st, ps = asc.call("GET", f"/v1/apps/{aid}/appPriceSchedule")
    rec["price_schedule_status"] = st
    # Declarations / misc gates
    st, acc, _, d = asc.get_all(f"/v1/apps/{aid}/accessibilityDeclarations?limit=20")
    rec["accessibility_status"] = st
    rec["accessibility"] = [
        {"device": (x.get("attributes") or {}).get("deviceFamily"),
         "state": (x.get("attributes") or {}).get("state")} for x in acc]
    st, enc, _, d = asc.get_all(f"/v1/apps/{aid}/appEncryptionDeclarations?limit=20")
    rec["encryption_declarations_status"] = st
    rec["encryption_declarations"] = [
        (x.get("attributes") or {}).get("appEncryptionDeclarationState") for x in enc]
    st, eula = asc.call("GET", f"/v1/apps/{aid}/endUserLicenseAgreement")
    rec["custom_eula_status"] = st  # 404 = Apple standard EULA
    st, subs_rev, _, d = asc.get_all(
        f"/v1/apps/{aid}/reviewSubmissions?limit=5&filter[platform]=IOS")
    rec["review_submissions"] = [
        {"state": (x.get("attributes") or {}).get("state"),
         "submitted": (x.get("attributes") or {}).get("submittedDate")} for x in subs_rev]
    st, rev = asc.call("GET", f"/v1/apps/{aid}/customerReviews"
                              f"?exists[publishedResponse]=false&limit=1")
    rec["unreplied_reviews_status"] = st
    if isinstance(rev, dict):
        rec["unreplied_reviews"] = ((rev.get("meta") or {}).get("paging") or {}).get("total")
    st, beta = asc.call("GET", f"/v1/apps/{aid}/betaAppReviewDetail")
    rec["beta_review_detail_status"] = st
    if isinstance(beta, dict) and beta.get("data"):
        ba = beta["data"].get("attributes") or {}
        rec["beta_contact_email"] = bool(ba.get("contactEmail"))
        rec["beta_demo_required"] = ba.get("demoAccountRequired")
    # Creative assets (header/search) in asset library
    st, lib = asc.call("GET", f"/v1/apps/{aid}/assetLibrary")
    rec["asset_library_status"] = st
    if isinstance(lib, dict) and lib.get("data"):
        lid = lib["data"]["id"]
        st2, assets, _, _ = asc.get_all(f"/v1/appAssetLibraries/{lid}/images?limit=200")
        rec["creative_assets_status"] = st2
        rec["creative_asset_types"] = dict(Counter(
            (x.get("attributes") or {}).get("category") for x in assets))
        rec["creative_asset_states"] = dict(Counter(
            (x.get("attributes") or {}).get("state") for x in assets
            if (x.get("attributes") or {}).get("category") == "CREATIVE_ASSETS"))
    # Placements on target version localizations (header/search)
    rec["placements"] = {}
    for loc in rec.get("version_localizations") or []:
        st3, pls, _, _ = asc.get_all(
            f"/v1/appStoreVersionLocalizations/{loc['id']}/placements?limit=50")
        rec["placements"][loc.get("locale")] = {
            "status": st3,
            "types": sorted({(x.get("attributes") or {}).get("placementType")
                             for x in pls})}
    st, gp = asc.call("GET", f"/v1/apps/{aid}/subscriptionGracePeriod")
    rec["grace_period_status"] = st
    if isinstance(gp, dict) and gp.get("data"):
        rec["grace_period"] = gp["data"].get("attributes") or {}
    return rec


CONTACT_NAME = {}


def apply_safe(asc, rec, opts):
    """Whitelisted fixes, editable states only, read-back each. Returns actions."""
    actions = []
    slug = rec["slug"]

    def act(kind, ok, detail):
        actions.append({"kind": kind, "ok": bool(ok), "detail": detail})

    # 1) New age-rating booleans still null -> false (editable appInfo only)
    infos = rec.get("app_infos") or []
    editable_info = any(i.get("state") in EDITABLE for i in infos)
    age = rec.get("age_rating") or {}
    attrs = age.get("attributes") or {}
    live_info = any(i.get("state") == "READY_FOR_SALE" for i in infos)
    if age.get("id") and (editable_info or (opts.fix_live_age and live_info)):
        patch = {}
        for key in ("sharedLocation", "datingAndRelationships",
                    "socialMedia", "socialMediaAgeRestricted"):
            if key in attrs and attrs.get(key) is None:
                if key == "sharedLocation" and slug.startswith(SHARED_LOCATION_REVIEW):
                    act("age_sharedLocation_skip", False, "needs owner verify (delivery)")
                    continue
                patch[key] = False
        if opts.fix_advertising and editable_info \
                and attrs.get("advertising") in (False, None) \
                and slug not in NO_ADS:
            patch["advertising"] = True
        # Complete declaration where the questionnaire was never answered
        # (editable only): content descriptors NONE, capabilities false.
        if editable_info and sum(1 for v in attrs.values() if v is None) >= 10:
            for key, val in attrs.items():
                if val is not None or key in patch:
                    continue
                if key in ("developerAgeRatingInfoUrl", "kidsAgeBand",
                           "ageRatingOverride", "ageRatingOverrideV2",
                           "koreaAgeRatingOverride", "gracRatingClassificationNumber"):
                    continue
                if key in ("alcoholTobaccoOrDrugUseOrReferences", "contests",
                           "gamblingSimulated", "gunsOrOtherWeapons",
                           "horrorOrFearThemes", "matureOrSuggestiveThemes",
                           "medicalOrTreatmentInformation", "profanityOrCrudeHumor",
                           "sexualContentGraphicAndNudity", "sexualContentOrNudity",
                           "violenceCartoonOrFantasy", "violenceRealistic",
                           "violenceRealisticProlongedGraphicOrSadistic"):
                    patch[key] = "NONE"
                elif key == "advertising":
                    patch[key] = slug not in NO_ADS
                else:
                    patch[key] = False
        if patch:
            st, d = asc.call("PATCH", f"/v1/ageRatingDeclarations/{age['id']}",
                             {"data": {"type": "ageRatingDeclarations",
                                       "id": age["id"], "attributes": patch}})
            if st < 400:
                info_id = next((i["id"] for i in infos
                                if i.get("state") in EDITABLE), infos[0]["id"])
                # (live apps: first appInfo)
                st2, d2 = asc.call("GET", f"/v1/appInfos/{info_id}"
                                          f"?include=ageRatingDeclaration")
                got = {}
                if st2 < 400:
                    for x in d2.get("included") or []:
                        if x.get("type") == "ageRatingDeclarations":
                            got = x.get("attributes") or {}
                ok = all(got.get(k) == v for k, v in patch.items())
                act("age_rating_patch", ok, f"{patch} readback={ {k: got.get(k) for k in patch} }")
            else:
                act("age_rating_patch", False, f"{patch} -> {st} {err_text(d)}")
    # 2) Privacy policy URL empty on editable appInfo localizations
    for info in infos:
        if info.get("state") not in EDITABLE:
            continue
        for loc in info.get("localizations") or []:
            if not loc.get("privacy_policy_url"):
                st, d = asc.call("PATCH", f"/v1/appInfoLocalizations/{loc['id']}",
                                 {"data": {"type": "appInfoLocalizations", "id": loc["id"],
                                           "attributes": {"privacyPolicyUrl": PRIVACY_URL}}})
                ok = False
                if st < 400:
                    st2, d2 = asc.call("GET", f"/v1/appInfoLocalizations/{loc['id']}")
                    ok = (((d2.get("data") or {}).get("attributes") or {})
                          .get("privacyPolicyUrl") == PRIVACY_URL)
                act("privacy_policy_url", ok, f"{loc.get('locale')} status={st} {err_text(d) if st>=400 else ''}")
    # Category + content rights where never set (editable appInfo only)
    CATEGORY = {"asvabprep": "EDUCATION", "ielts": "EDUCATION", "nclexrn": "EDUCATION",
                "realestateprep": "EDUCATION", "satprep": "EDUCATION",
                "airesumebuilder.atscv": "BUSINESS",
                "smallbusinessdeductions": "FINANCE",
                "collage.arabic": "PHOTO_AND_VIDEO",
                "sleepresetcoach": "HEALTH_AND_FITNESS",
                "visualschedule": "EDUCATION",
                "freelancecontracts": "BUSINESS"}
    for info in infos:
        if info.get("state") in EDITABLE and not info.get("primary_category") \
                and slug in CATEGORY:
            st, d = asc.call("PATCH", f"/v1/appInfos/{info['id']}",
                             {"data": {"type": "appInfos", "id": info["id"],
                                       "relationships": {"primaryCategory": {
                                           "data": {"type": "appCategories",
                                                    "id": CATEGORY[slug]}}}}})
            ok = False
            if st < 400:
                st2, d2 = asc.call("GET", f"/v1/appInfos/{info['id']}?include=primaryCategory")
                rel = (((d2.get("data") or {}).get("relationships") or {})
                       .get("primaryCategory") or {}).get("data") or {}
                ok = rel.get("id") == CATEGORY[slug]
            act("primary_category", ok,
                f"{CATEGORY[slug]} status={st} {err_text(d) if st>=400 else ''}")
    if not rec.get("content_rights") and slug in CATEGORY and editable_info:
        st, d = asc.call("PATCH", f"/v1/apps/{rec['app_id']}",
                         {"data": {"type": "apps", "id": rec["app_id"], "attributes": {
                             "contentRightsDeclaration":
                                 "USES_THIRD_PARTY_CONTENT"
                                 if slug == "airesumebuilder.atscv"
                                 else "DOES_NOT_USE_THIRD_PARTY_CONTENT"}}})
        ok = False
        if st < 400:
            st2, d2 = asc.call("GET", f"/v1/apps/{rec['app_id']}")
            ok = (((d2.get("data") or {}).get("attributes") or {})
                  .get("contentRightsDeclaration") in
                  ("DOES_NOT_USE_THIRD_PARTY_CONTENT", "USES_THIRD_PARTY_CONTENT"))
        act("content_rights", ok, f"status={st} {err_text(d) if st>=400 else ''}")
    target = rec.get("target") or {}
    # Waiting-for-review AFTER_APPROVAL -> MANUAL protects the owner's
    # release decision; attempted only, Apple state errors are reported.
    if opts.fix_waiting_release and target.get("state") == "WAITING_FOR_REVIEW" \
            and target.get("release_type") == "AFTER_APPROVAL":
        vid = target["id"]
        st, d = asc.call("PATCH", f"/v1/appStoreVersions/{vid}",
                         {"data": {"type": "appStoreVersions", "id": vid,
                                   "attributes": {"releaseType": "MANUAL"}}})
        ok = False
        if st < 400:
            st2, d2 = asc.call("GET", f"/v1/appStoreVersions/{vid}"
                                      f"?fields[appStoreVersions]=releaseType,appStoreState")
            va = (d2.get("data") or {}).get("attributes") or {}
            ok = va.get("releaseType") == "MANUAL"
            act("waiting_release_type_manual", ok,
                f"status={st} state_after={va.get('appStoreState')}")
        else:
            act("waiting_release_type_manual", False, f"status={st} {err_text(d)}")
    if target.get("state") in EDITABLE:
        vid = target["id"]
        # 3) Release type AFTER_APPROVAL -> MANUAL on editable version
        if target.get("release_type") == "AFTER_APPROVAL":
            st, d = asc.call("PATCH", f"/v1/appStoreVersions/{vid}",
                             {"data": {"type": "appStoreVersions", "id": vid,
                                       "attributes": {"releaseType": "MANUAL"}}})
            ok = False
            if st < 400:
                st2, d2 = asc.call("GET", f"/v1/appStoreVersions/{vid}"
                                          f"?fields[appStoreVersions]=releaseType")
                ok = (((d2.get("data") or {}).get("attributes") or {})
                      .get("releaseType") == "MANUAL")
            act("release_type_manual", ok, f"status={st} {err_text(d) if st>=400 else ''}")
        # 4) Copyright empty -> reuse sibling version copyright, else standard
        if not target.get("copyright"):
            sib = next((v.get("copyright") for v in rec.get("versions") or []
                        if v.get("copyright")), None)
            value = sib or "2026 RoidNet"
            st, d = asc.call("PATCH", f"/v1/appStoreVersions/{vid}",
                             {"data": {"type": "appStoreVersions", "id": vid,
                                       "attributes": {"copyright": value}}})
            ok = False
            if st < 400:
                st2, d2 = asc.call("GET", f"/v1/appStoreVersions/{vid}"
                                          f"?fields[appStoreVersions]=copyright")
                ok = (((d2.get("data") or {}).get("attributes") or {})
                      .get("copyright") == value)
            act("copyright", ok, f"{value!r} status={st} {err_text(d) if st>=400 else ''}")
        # 5) Version localizations: support/marketing URL empty, description footer
        for loc in rec.get("version_localizations") or []:
            patch = {}
            if not loc.get("support_url"):
                patch["supportUrl"] = SITE_URL
            if not loc.get("marketing_url"):
                patch["marketingUrl"] = SITE_URL
            if loc.get("description_len") and not (loc.get("has_terms_link")
                                                   and loc.get("has_privacy_link")):
                st, d = asc.call("GET", f"/v1/appStoreVersionLocalizations/{loc['id']}")
                desc = (((d.get("data") or {}).get("attributes") or {})
                        .get("description") or "") if st < 400 else ""
                if desc:
                    footer = (f"\n\nTerms of Use (EULA): {TERMS_URL}"
                              f"\nPrivacy Policy: {PRIVACY_URL}")
                    if len(desc) + len(footer) <= 4000:
                        patch["description"] = desc.rstrip() + footer
                    else:
                        act("description_footer_skip", False,
                            f"{loc.get('locale')} description too long {len(desc)}")
            if patch:
                st, d = asc.call("PATCH", f"/v1/appStoreVersionLocalizations/{loc['id']}",
                                 {"data": {"type": "appStoreVersionLocalizations",
                                           "id": loc["id"], "attributes": patch}})
                ok = False
                if st < 400:
                    st2, d2 = asc.call("GET", f"/v1/appStoreVersionLocalizations/{loc['id']}")
                    got = ((d2.get("data") or {}).get("attributes") or {}) if st2 < 400 else {}
                    ok = all((got.get(k) == v) if k != "description"
                             else (TERMS_URL in (got.get(k) or "")
                                   and PRIVACY_URL in (got.get(k) or ""))
                             for k, v in patch.items())
                act("version_localization", ok,
                    f"{loc.get('locale')} {sorted(patch)} status={st} "
                    f"{err_text(d) if st>=400 else ''}")
        # 6) Review contact phone/email
        rd = rec.get("review_detail") or {}
        if rd.get("id"):
            patch = {}
            if rd.get("contact_phone") != PHONE:
                patch["contactPhone"] = PHONE
            if not rd.get("contact_email"):
                patch["contactEmail"] = EMAIL
            if not rd.get("contact_first_name"):
                patch["contactFirstName"] = CONTACT_NAME.get("first") or "Muhammad"
            if not rd.get("contact_last_name") and CONTACT_NAME.get("last"):
                patch["contactLastName"] = CONTACT_NAME["last"]
            if patch:
                st, d = asc.call("PATCH", f"/v1/appStoreReviewDetails/{rd['id']}",
                                 {"data": {"type": "appStoreReviewDetails",
                                           "id": rd["id"], "attributes": patch}})
                ok = False
                if st < 400:
                    st2, d2 = asc.call("GET", f"/v1/appStoreVersions/{vid}/appStoreReviewDetail")
                    got = ((d2.get("data") or {}).get("attributes") or {}) if st2 < 400 else {}
                    ok = all(got.get(k) == v for k, v in patch.items())
                act("review_contact", ok,
                    f"{sorted(patch)} status={st} {err_text(d) if st>=400 else ''}")
        if not (rec.get("review_detail") or {}).get("id"):
            body = {"data": {"type": "appStoreReviewDetails", "attributes": {
                "contactFirstName": CONTACT_NAME.get("first") or "Muhammad",
                "contactLastName": CONTACT_NAME.get("last") or "RoidNet",
                "contactPhone": PHONE,
                "contactEmail": EMAIL, "demoAccountRequired": False},
                "relationships": {"appStoreVersion": {
                    "data": {"type": "appStoreVersions", "id": vid}}}}}
            st, d = asc.call("POST", "/v1/appStoreReviewDetails", body)
            ok = False
            if st < 400:
                st2, d2 = asc.call("GET", f"/v1/appStoreVersions/{vid}/appStoreReviewDetail")
                got = ((d2.get("data") or {}).get("attributes") or {}) if st2 < 400 else {}
                ok = got.get("contactPhone") == PHONE and got.get("contactEmail") == EMAIL
            act("review_detail_create", ok,
                f"status={st} {err_text(d) if st>=400 else ''}")
        # 7) Build export compliance null -> false (gated)
        build = target.get("build") or {}
        if opts.fix_encryption and target.get("build_id") \
                and build.get("usesNonExemptEncryption") is None:
            st, d = asc.call("PATCH", f"/v1/builds/{target['build_id']}",
                             {"data": {"type": "builds", "id": target["build_id"],
                                       "attributes": {"usesNonExemptEncryption": False}}})
            ok = False
            if st < 400:
                st2, d2 = asc.call("GET", f"/v1/builds/{target['build_id']}"
                                          f"?fields[builds]=usesNonExemptEncryption")
                ok = (((d2.get("data") or {}).get("attributes") or {})
                      .get("usesNonExemptEncryption") is False)
            act("build_encryption_false", ok, f"status={st} {err_text(d) if st>=400 else ''}")
    # 8) Availability completely missing -> create all territories (gated)
    if opts.fix_availability and rec.get("availability_status") == 404:
        st, terr, _, d = asc.get_all("/v1/territories?limit=200")
        if st < 400 and terr:
            body = {"data": {"type": "appAvailabilities",
                             "attributes": {"availableInNewTerritories": True},
                             "relationships": {
                                 "app": {"data": {"type": "apps", "id": rec["app_id"]}},
                                 "territoryAvailabilities": {"data": [
                                     {"type": "territoryAvailabilities",
                                      "id": "${" + t["id"] + "}"} for t in terr]}}},
                    "included": [{"type": "territoryAvailabilities",
                                  "id": "${" + t["id"] + "}",
                                  "attributes": {"available": True},
                                  "relationships": {"territory": {"data": {
                                      "type": "territories", "id": t["id"]}}}}
                                 for t in terr]}
            st, d = asc.call("POST", "/v2/appAvailabilities", body)
            ok = False
            if st < 400:
                st2, av = asc.call("GET", f"/v2/appAvailabilities/{rec['app_id']}"
                                          f"?include=territoryAvailabilities"
                                          f"&limit[territoryAvailabilities]=200")
                tas = [x for x in (av.get("included") or [])
                       if x.get("type") == "territoryAvailabilities"] if st2 < 400 else []
                avail = sum(1 for x in tas
                            if (x.get("attributes") or {}).get("available"))
                ok = avail >= len(terr) - 2
                act("availability_create", ok,
                    f"territories={len(terr)} available_after={avail} status={st}")
            else:
                act("availability_create", False, f"status={st} {err_text(d)}")
    return actions


def summarize(records, mode, asc, excluded, partial):
    ex = [r for r in records if r.get("exists")]
    def slugs(pred):
        return [r["slug"] for r in ex if pred(r)]
    def target(r):
        return r.get("target") or {}
    age_null = {}
    for key in ("sharedLocation", "datingAndRelationships", "socialMedia",
                "socialMediaAgeRestricted", "advertising", "ageAssurance",
                "healthOrWellnessTopics", "medicalOrTreatmentInformation",
                "unrestrictedWebAccess", "userGeneratedContent", "messagingAndChat",
                "parentalControls", "lootBox"):
        vals = [(r["slug"], (r.get("age_rating") or {}).get("attributes", {}).get(key),
                 key in ((r.get("age_rating") or {}).get("attributes") or {}))
                for r in ex if r.get("age_rating")]
        age_null[key] = {
            "present": sum(1 for _, _, p in vals if p),
            "null": [s for s, v, p in vals if p and v is None],
            "true": [s for s, v, p in vals if v is True],
            "false_count": sum(1 for _, v, p in vals if v is False)}
    summary = {
        "mode": mode, "partial_429": partial, "api_calls": asc.calls,
        "http_statuses": dict(asc.statuses),
        "worked_apps": len(records), "exists_on_apple": len(ex),
        "missing_on_apple": [r["slug"] for r in records if not r.get("exists")],
        "external_excluded_count": excluded,
        "version_states": dict(Counter(target(r).get("state") for r in ex)),
        "release_types": dict(Counter(target(r).get("release_type") for r in ex)),
        "after_approval": slugs(lambda r: target(r).get("release_type") == "AFTER_APPROVAL"),
        "copyright_empty": slugs(lambda r: not target(r).get("copyright")),
        "content_rights": dict(Counter(str(r.get("content_rights")) for r in ex)),
        "primary_categories": dict(Counter(
            ((r.get("app_infos") or [{}])[0]).get("primary_category") for r in ex)),
        "age_rating_keys": age_null,
        "age_rating_missing": slugs(lambda r: not r.get("age_rating")),
        "privacy_url_empty": {
            r["slug"]: [l["locale"] for i in r.get("app_infos") or []
                        for l in i.get("localizations") or []
                        if not l.get("privacy_policy_url")]
            for r in ex if any(not l.get("privacy_policy_url")
                               for i in r.get("app_infos") or []
                               for l in i.get("localizations") or [])},
        "description_footer_missing": {
            r["slug"]: [l["locale"] for l in r.get("version_localizations") or []
                        if l.get("description_len")
                        and not (l.get("has_terms_link") and l.get("has_privacy_link"))]
            for r in ex if any(l.get("description_len")
                               and not (l.get("has_terms_link") and l.get("has_privacy_link"))
                               for l in r.get("version_localizations") or [])},
        "support_url_empty": {
            r["slug"]: [l["locale"] for l in r.get("version_localizations") or []
                        if not l.get("support_url")]
            for r in ex if any(not l.get("support_url")
                               for l in r.get("version_localizations") or [])},
        "marketing_url_empty_count": sum(
            1 for r in ex for l in r.get("version_localizations") or []
            if not l.get("marketing_url")),
        "keywords_empty": {
            r["slug"]: [l["locale"] for l in r.get("version_localizations") or []
                        if not l.get("keywords_len")]
            for r in ex if any(not l.get("keywords_len")
                               for l in r.get("version_localizations") or [])},
        "review_notes_empty": slugs(
            lambda r: not (r.get("review_detail") or {}).get("notes_len")),
        "review_phone_wrong": slugs(
            lambda r: (r.get("review_detail") or {}).get("contact_phone") != PHONE),
        "review_email_empty": slugs(
            lambda r: not (r.get("review_detail") or {}).get("contact_email")),
        "review_name_missing": slugs(
            lambda r: not ((r.get("review_detail") or {}).get("contact_first_name")
                           and (r.get("review_detail") or {}).get("contact_last_name"))),
        "build_encryption_null": slugs(
            lambda r: (target(r).get("build") or {}).get("usesNonExemptEncryption") is None
            and bool(target(r).get("build_id"))),
        "build_encryption_true": slugs(
            lambda r: (target(r).get("build") or {}).get("usesNonExemptEncryption") is True),
        "availability": {r["slug"]: [r.get("availability_status"),
                                     r.get("territories_available"),
                                     r.get("territories_total")]
                         for r in ex if r.get("availability_status") != 200
                         or (r.get("territories_available") or 0) < 175},
        "iap_states_total": dict(sum((Counter(r.get("iap_states") or {}) for r in ex),
                                     Counter())),
        "subscription_states_total": dict(sum(
            (Counter(r.get("subscription_states") or {}) for r in ex), Counter())),
        "no_products": slugs(lambda r: not r.get("iap_states")
                             and not r.get("subscription_states")),
        "price_schedule_statuses": dict(Counter(
            str(r.get("price_schedule_status")) for r in ex)),
        "accessibility_states": dict(Counter(
            f"{a.get('device')}:{a.get('state')}" for r in ex
            for a in r.get("accessibility") or [])),
        "accessibility_none": slugs(lambda r: not r.get("accessibility")),
        "encryption_declarations": dict(Counter(
            s for r in ex for s in r.get("encryption_declarations") or [])),
        "custom_eula": slugs(lambda r: r.get("custom_eula_status") == 200),
        "review_submission_states": dict(Counter(
            (r.get("review_submissions") or [{}])[0].get("state") for r in ex)),
        "unreplied_reviews_total": sum(r.get("unreplied_reviews") or 0 for r in ex),
        "unreplied_reviews_apps": {r["slug"]: r.get("unreplied_reviews") for r in ex
                                   if r.get("unreplied_reviews")},
        "creative_asset_types_total": dict(sum(
            (Counter(r.get("creative_asset_types") or {}) for r in ex), Counter())),
        "creative_assets_none": slugs(lambda r: not r.get("creative_asset_types")),
        "screenshot_sets_missing_locales": {
            r["slug"]: [l["locale"] for l in r.get("version_localizations") or []
                        if not l.get("screenshot_sets")]
            for r in ex if any(not l.get("screenshot_sets")
                               for l in r.get("version_localizations") or [])},
        "territories_unavailable": {r["slug"]: r.get("territories_unavailable")
                                    for r in ex if r.get("territories_unavailable")},
        "china_available": {r["slug"]: ("CHN" not in (r.get("territories_unavailable") or []))
                            for r in ex if r.get("territories_total")},
        "placements_missing": {
            r["slug"]: {loc: v.get("types") for loc, v in (r.get("placements") or {}).items()
                        if not {"PRODUCT_PAGE_HEADER_ASSET",
                                "APP_STORE_SEARCH_RESULTS_ASSET"} <= set(v.get("types") or [])}
            for r in ex if any(
                not {"PRODUCT_PAGE_HEADER_ASSET", "APP_STORE_SEARCH_RESULTS_ASSET"}
                <= set(v.get("types") or [])
                for v in (r.get("placements") or {}).values())},
        "grace_period": {r["slug"]: r.get("grace_period") for r in ex
                         if r.get("grace_period")},
        "build_encryption": dict(Counter(
            str((target(r).get("build") or {}).get("usesNonExemptEncryption"))
            for r in ex)),
        "actions": {r["slug"]: r.get("actions") for r in ex if r.get("actions")},
    }
    return summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["audit", "apply"], required=True)
    ap.add_argument("--fix-advertising", action="store_true")
    ap.add_argument("--fix-encryption", action="store_true")
    ap.add_argument("--fix-availability", action="store_true")
    ap.add_argument("--fix-waiting-release", action="store_true")
    ap.add_argument("--fix-live-age", action="store_true")
    ap.add_argument("--slugs", default="", help="comma-separated worked slugs; empty=all")
    opts = ap.parse_args()
    apps = worked_apps()
    if opts.slugs.strip():
        wanted = [s.strip() for s in opts.slugs.split(",") if s.strip()]
        known = {s for s, _ in apps}
        unknown = [s for s in wanted if s not in known]
        if unknown:
            print(f"unknown/non-worked slugs refused: {unknown}")
            return 1
        apps = [(s, p) for s, p in apps if s in wanted]
        print(f"scoped to {len(apps)} worked apps: {[s for s, _ in apps]}")
    worked = {pkg: slug for slug, pkg in apps}
    asc = ASC()
    records, excluded, partial = [], 0, False
    try:
        st, all_apps, _, d = asc.get_all(
            "/v1/apps?limit=200&fields[apps]=bundleId,name,primaryLocale,"
            "contentRightsDeclaration,isOrEverWasMadeForKids,subscriptionStatusUrl,"
            "accessibilityUrl,sku")
        if st >= 400:
            print(f"apps list failed {st} {err_text(d)}")
            return 1
        by_bundle = {}
        for a in all_apps:
            bundle = (a.get("attributes") or {}).get("bundleId")
            if bundle in worked:
                by_bundle[bundle] = a
            else:
                excluded += 1  # external/client: counted only, never touched
        print(f"worked={len(apps)} apple_total={len(all_apps)} excluded={excluded}")
        for slug, pkg in apps:
            rec = audit_app(asc, slug, pkg, by_bundle.get(pkg))
            if not CONTACT_NAME.get("last") and (rec.get("target") or {}).get("id"):
                stn, rdn = asc.call(
                    "GET", f"/v1/appStoreVersions/{rec['target']['id']}"
                           f"/appStoreReviewDetail")
                ran = ((rdn.get("data") or {}).get("attributes") or {}) \
                    if isinstance(rdn, dict) else {}
                if ran.get("contactFirstName") and ran.get("contactLastName"):
                    CONTACT_NAME.update(first=ran["contactFirstName"],
                                        last=ran["contactLastName"])
            if opts.mode == "apply" and rec.get("exists"):
                rec["actions"] = apply_safe(asc, rec, opts)
            records.append(rec)
            t = rec.get("target") or {}
            print(f"{slug}: exists={rec.get('exists')} state={t.get('state')} "
                  f"release={t.get('release_type')} terr={rec.get('territories_available')} "
                  f"actions={len(rec.get('actions') or [])}", flush=True)
    except RateLimited as e:
        partial = True
        print(f"HARD STOP 429: {e}; partial records={len(records)}")
    summary = summarize(records, opts.mode, asc, excluded, partial)
    Path("apple-manual-report.json").write_text(
        json.dumps({"summary": summary, "apps": records}, ensure_ascii=False, indent=1))
    lines = [f"# Apple manual items {opts.mode}", "",
             "```json", json.dumps(summary, ensure_ascii=False, indent=1), "```"]
    Path("apple-manual-report.md").write_text("\n".join(lines))
    print("\n".join(lines))
    return 2 if partial else 0


if __name__ == "__main__":
    raise SystemExit(main())
