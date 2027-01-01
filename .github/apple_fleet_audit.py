#!/usr/bin/env python3
"""Fleet Apple audit + empty Review Notes fill for worked RoidNet apps only.

Guard: bundle com.roidnet.* AND in .github/factory_apps.json. External/client
apps are counted as excluded and never read further or touched.
Official ASC API only. No submit/withdraw/resubmit, no certificates/signing.
Modes: audit (read-only) / apply-notes (PATCH notes only where empty (<20
chars) on a non-live target version, independent read-back each).
MANUAL->AFTER_APPROVAL is handled by apple_release_auto.py, not here.
App Privacy questionnaire is not exposed by the ASC API; this reports the
privacy-adjacent blockers the API does expose (privacy URL, age-rating nulls,
content rights, category, build encryption).
Hard stop on HTTP 429 (partial report still written). Secrets from CI env.
"""
import argparse, base64, json, os, re, time, urllib.error, urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ASC_KEY_ID = "XNCL6YSP92"
ASC_ISSUER = "b2ce6a35-e81a-49bf-8d70-71266b8ae739"
BASE = "https://api.appstoreconnect.apple.com"
NO_ADS = {"nooraniqaida.learnquran"}
NON_LIVE = {"PREPARE_FOR_SUBMISSION", "WAITING_FOR_REVIEW", "IN_REVIEW",
            "PENDING_DEVELOPER_RELEASE", "REJECTED", "METADATA_REJECTED",
            "DEVELOPER_REJECTED", "READY_FOR_REVIEW", "INVALID_BINARY",
            "WAITING_FOR_EXPORT_COMPLIANCE", "PENDING_APPLE_RELEASE",
            "PROCESSING_FOR_APP_STORE"}
SHORT_NOTES = 400
EMPTY_NOTES = 20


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


def err_text(d):
    if isinstance(d, dict):
        errs = d.get("errors") or []
        if errs:
            return "; ".join(f"{e.get('status')} {e.get('code')} {e.get('title')}: "
                             f"{e.get('detail')}" for e in errs)[:400]
        return str(d)[:250]
    return str(d)[:250]


def age_days(iso):
    if not iso:
        return None
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return round((datetime.now(timezone.utc) - dt).total_seconds() / 86400, 1)
    except Exception:
        return None


def audit_app(asc, slug, pkg, app):
    rec = {"slug": slug, "package": pkg, "exists": bool(app)}
    if not app:
        return rec
    aid = app["id"]
    a = app.get("attributes") or {}
    rec.update(app_id=aid, name=a.get("name"),
               primary_locale=a.get("primaryLocale"),
               content_rights=a.get("contentRightsDeclaration"),
               made_for_kids=a.get("isOrEverWasMadeForKids"))
    st, vers, vinc, d = asc.get_all(
        f"/v1/apps/{aid}/appStoreVersions?limit=10&filter[platform]=IOS&include=build"
        "&fields[appStoreVersions]=versionString,appStoreState,releaseType,copyright,"
        "createdDate,platform,downloadable,build"
        "&fields[builds]=version,processingState,usesNonExemptEncryption,uploadedDate")
    builds = {x["id"]: x.get("attributes") or {} for x in vinc if x.get("type") == "builds"}
    rec["versions_status"] = st
    rec["versions"] = []
    for v in vers:
        va = v.get("attributes") or {}
        brel = ((v.get("relationships") or {}).get("build") or {}).get("data")
        b = builds.get(brel["id"]) if brel else None
        rec["versions"].append({
            "id": v["id"], "version": va.get("versionString"),
            "state": va.get("appStoreState"), "release_type": va.get("releaseType"),
            "created": va.get("createdDate"), "created_age_days": age_days(va.get("createdDate")),
            "copyright": bool(va.get("copyright")),
            "build": (b or {}).get("version"),
            "build_state": (b or {}).get("processingState"),
            "encryption": (b or {}).get("usesNonExemptEncryption")})
    target = next((v for v in rec["versions"] if v["state"] in NON_LIVE), None) \
        or (rec["versions"][0] if rec["versions"] else None)
    rec["target"] = target
    st, subs, _, d = asc.get_all(
        f"/v1/apps/{aid}/reviewSubmissions?limit=5&filter[platform]=IOS")
    rec["review_submissions"] = [
        {"state": (x.get("attributes") or {}).get("state"),
         "submitted": (x.get("attributes") or {}).get("submittedDate"),
         "age_days": age_days((x.get("attributes") or {}).get("submittedDate"))}
        for x in subs]
    if target:
        st, rd = asc.call("GET", f"/v1/appStoreVersions/{target['id']}/appStoreReviewDetail")
        data = rd.get("data") if isinstance(rd, dict) else None
        rec["review_detail_status"] = st
        if data:
            ra = data.get("attributes") or {}
            notes = ra.get("notes") or ""
            rec["review_detail"] = {
                "id": data["id"], "notes_len": len(notes.strip()),
                "demo_required": ra.get("demoAccountRequired"),
                "demo_name": bool(ra.get("demoAccountName")),
                "contact_email": bool(ra.get("contactEmail")),
                "contact_phone": bool(ra.get("contactPhone")),
                "contact_name": bool(ra.get("contactFirstName") and ra.get("contactLastName"))}
        else:
            rec["review_detail"] = None
    # Territories
    st, av = asc.call("GET", f"/v1/apps/{aid}/appAvailabilityV2")
    rec["availability_status"] = st
    if st < 400 and isinstance(av, dict) and av.get("data"):
        rec["available_in_new_territories"] = (
            (av.get("data") or {}).get("attributes") or {}).get("availableInNewTerritories")
        st2, tas, _, _ = asc.get_all(
            f"/v2/appAvailabilities/{aid}/territoryAvailabilities?limit=200&include=territory")
        rec["territory_rows_status"] = st2
        rec["territories_total"] = len(tas)
        rec["territories_available"] = sum(
            1 for x in tas if (x.get("attributes") or {}).get("available"))
        rec["territories_unavailable"] = [
            ((x.get("relationships") or {}).get("territory") or {}).get("data", {}).get("id")
            for x in tas if not (x.get("attributes") or {}).get("available")]
    # Privacy-adjacent blockers visible via API
    st, infos, inc, d = asc.get_all(
        f"/v1/apps/{aid}/appInfos?limit=10&include=primaryCategory,ageRatingDeclaration")
    rec["app_infos"] = []
    rec["age_rating_null_keys"] = None
    for info in infos:
        ia = info.get("attributes") or {}
        rel = info.get("relationships") or {}
        cat = ((rel.get("primaryCategory") or {}).get("data") or {}).get("id")
        st2, locs, _, _ = asc.get_all(
            f"/v1/appInfos/{info['id']}/appInfoLocalizations?limit=50")
        rec["app_infos"].append({
            "state": ia.get("appStoreState"), "primary_category": cat,
            "privacy_url_empty_locales": [
                (x.get("attributes") or {}).get("locale") for x in locs
                if not (x.get("attributes") or {}).get("privacyPolicyUrl")]})
    for x in inc:
        if x.get("type") == "ageRatingDeclarations":
            attrs = x.get("attributes") or {}
            rec["age_rating_null_keys"] = sorted(k for k, v in attrs.items() if v is None)
    # Products (for notes + evidence)
    st, iaps, _, d = asc.get_all(
        f"/v1/apps/{aid}/inAppPurchasesV2?limit=50&fields[inAppPurchases]=productId,state")
    rec["iaps"] = [{"id": (x.get("attributes") or {}).get("productId"),
                    "state": (x.get("attributes") or {}).get("state")} for x in iaps]
    st, groups, _, d = asc.get_all(f"/v1/apps/{aid}/subscriptionGroups?limit=10")
    rec["subscriptions"] = []
    for g in groups[:5]:
        st2, ss, _, _ = asc.get_all(
            f"/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50"
            "&fields[subscriptions]=productId,state")
        rec["subscriptions"] += [{"id": (x.get("attributes") or {}).get("productId"),
                                  "state": (x.get("attributes") or {}).get("state")} for x in ss]
    return rec


def description_excerpt(asc, rec):
    target = rec.get("target") or {}
    if not target.get("id"):
        return ""
    st, locs, _, _ = asc.get_all(
        f"/v1/appStoreVersions/{target['id']}/appStoreVersionLocalizations?limit=50")
    if st >= 400:
        return ""
    pick = None
    for want in (rec.get("primary_locale"), "en-US", "en-GB"):
        pick = next((x for x in locs
                     if (x.get("attributes") or {}).get("locale") == want), None)
        if pick:
            break
    pick = pick or (locs[0] if locs else None)
    desc = ((pick.get("attributes") or {}).get("description") or "") if pick else ""
    desc = re.sub(r"https?://\S+", "", desc)
    desc = re.sub(r"\s+", " ", desc).strip()
    # Drop trailing terms/privacy footer lines.
    desc = re.split(r"Terms of Use|Privacy Policy", desc)[0].strip()
    return desc[:550]


def build_notes(asc, rec):
    name = rec.get("name") or rec["slug"]
    cat = next((i.get("primary_category") for i in rec.get("app_infos") or []
                if i.get("primary_category")), None)
    excerpt = description_excerpt(asc, rec)
    purpose = excerpt or (
        f"{name} is a {cat.lower().replace('_', ' ') if cat else 'utility'} app "
        f"for general users, as described in its App Store listing.")
    rd = rec.get("review_detail") or {}
    if rd.get("demo_required") is False:
        access = ("No account, login, or registration is required, and no demo "
                  "account is needed. Open the app, complete any short onboarding, "
                  "and the free/main features are reachable without purchase. "
                  "Paid features are shown behind the in-app paywall.")
    elif rd.get("demo_required") and rd.get("demo_name"):
        access = ("A demo account is provided in the Demo Account fields of this "
                  "review detail. Sign in with it to access the account features; "
                  "the free/main features are also reachable after onboarding.")
    elif rd.get("demo_required"):
        access = ("Some features require sign-in. Please contact us at the review "
                  "contact email if demo access is needed; the free/main features "
                  "are reachable after onboarding without purchase.")
    else:
        access = ("Open the app and complete any short onboarding; the free/main "
                  "features are reachable without purchase. Paid features are "
                  "shown behind the in-app paywall. Please contact us at the "
                  "review contact email if any access issue appears.")
    products = [p["id"] for p in (rec.get("subscriptions") or []) + (rec.get("iaps") or [])
                if p.get("id")]
    if products:
        shown = ", ".join(products[:14])
        extra = f" (and {len(products) - 14} more)" if len(products) > 14 else ""
        iap = (f"In-app purchases/subscriptions configured for this app: {shown}{extra}. "
               "Each unlocks the app's Pro/premium features (the full paid content/"
               "features, and removal of ads where ads are shown) for its stated "
               "period, or permanently for lifetime products. Subscriptions renew "
               "through Apple unless cancelled; Restore Purchases is available in "
               "the app. Closing the first paywall may show a discounted offer "
               "with its own product/price; closing that returns to the app.")
    else:
        iap = ("No in-app purchase or subscription products are configured in App "
               "Store Connect for this app in this version.")
    if rec["slug"] in NO_ADS:
        external = ("External services: Apple In-App Purchase only if products are "
                    "listed above. This app shows no ads, uses no advertising "
                    "identifier, no App Tracking Transparency prompt, and does "
                    "not track users. Core content works on the device.")
    else:
        external = ("External services: Apple In-App Purchase for the products "
                    "above; subscription status may be managed with RevenueCat. "
                    "Where ads are shown they are served by Google AdMob as "
                    "non-personalized ads; the app shows no App Tracking "
                    "Transparency prompt and does not track users across apps. "
                    "Some features may use an online service as described in the "
                    "listing; core features remain usable as described there.")
    terr = rec.get("territories_available")
    regional = (f"Regional differences: the app is available in {terr} territories"
                if terr else "Regional differences: availability follows the "
                "territories selected in App Store Connect")
    regional += (" and the same core functionality is offered in all of them; "
                 "content language follows the listing localizations. There are "
                 "no region-specific paid features.")
    notes = (
        f"App Review notes for {name} ({rec['package']}).\n\n"
        f"Purpose and audience: {purpose}\n\n"
        f"Access: {access}\n\n"
        f"Paid content: {iap}\n\n"
        f"{external}\n\n"
        f"{regional}\n\n"
        "Content position: content is educational/informational or for personal "
        "organization as described in the listing, and is not affiliated with or "
        "endorsed by any exam body, government agency, or third-party brand that "
        "may be named only to identify the subject. It does not replace "
        "professional, medical, legal, or financial advice where such topics "
        "appear.")
    return notes[:3900]


def apply_notes(asc, rec):
    target = rec.get("target") or {}
    rd = rec.get("review_detail") or {}
    action = {"slug": rec["slug"], "version": target.get("version"),
              "state": target.get("state"), "notes_len_before": rd.get("notes_len")}
    if target.get("state") not in NON_LIVE:
        action.update(action="skip_live_or_none", ok=None)
        return action
    if not rd.get("id"):
        action.update(action="skip_no_review_detail", ok=False,
                      detail=f"review_detail_status={rec.get('review_detail_status')}")
        return action
    if (rd.get("notes_len") or 0) >= EMPTY_NOTES:
        action.update(action="skip_not_empty", ok=None)
        return action
    notes = build_notes(asc, rec)
    st, d = asc.call("PATCH", f"/v1/appStoreReviewDetails/{rd['id']}",
                     {"data": {"type": "appStoreReviewDetails", "id": rd["id"],
                               "attributes": {"notes": notes}}})
    action["patch_status"] = st
    if st >= 400:
        action.update(action="fill_failed", ok=False, detail=err_text(d))
        return action
    st2, d2 = asc.call("GET", f"/v1/appStoreVersions/{target['id']}/appStoreReviewDetail")
    got = (((d2.get("data") or {}).get("attributes") or {}).get("notes") or "") \
        if isinstance(d2, dict) else ""
    action.update(action="filled", notes_len_after=len(got.strip()),
                  ok=len(got.strip()) >= 400 and got.strip()[:60] == notes.strip()[:60])
    return action


def summarize(records, mode, asc, excluded, partial, actions):
    ex = [r for r in records if r.get("exists")]

    def tgt(r):
        return r.get("target") or {}

    def label(r):
        t = tgt(r)
        sub = (r.get("review_submissions") or [{}])[0]
        return (f"{r['slug']} v{t.get('version')} {t.get('state')} "
                f"release={t.get('release_type')} sub_age_days={sub.get('age_days')} "
                f"notes_len={(r.get('review_detail') or {}).get('notes_len')} "
                f"terr={r.get('territories_available')}")

    def in_state(states):
        return [label(r) for r in ex if tgt(r).get("state") in states]

    summary = {
        "mode": mode, "partial_429": partial, "api_calls": asc.calls,
        "http_statuses": dict(asc.statuses),
        "worked_apps": len(records), "exists_on_apple": len(ex),
        "missing_on_apple": [r["slug"] for r in records if not r.get("exists")],
        "external_excluded_count": excluded,
        "target_states": dict(Counter(tgt(r).get("state") for r in ex)),
        "all_version_states": dict(Counter(
            v.get("state") for r in ex for v in r.get("versions") or [])),
        "waiting_or_in_review": in_state({"WAITING_FOR_REVIEW", "IN_REVIEW"}),
        "rejected": in_state({"REJECTED", "METADATA_REJECTED", "DEVELOPER_REJECTED",
                              "INVALID_BINARY"}),
        "pending_developer_release": in_state({"PENDING_DEVELOPER_RELEASE"}),
        "prepare_for_submission": in_state({"PREPARE_FOR_SUBMISSION",
                                            "READY_FOR_REVIEW"}),
        "manual_release": [f"{r['slug']} v{v.get('version')} {v.get('state')}"
                           for r in ex for v in r.get("versions") or []
                           if v.get("release_type") == "MANUAL"],
        "notes_empty_nonlive": [label(r) for r in ex
                                if tgt(r).get("state") in NON_LIVE
                                and ((r.get("review_detail") or {}).get("notes_len") or 0)
                                < EMPTY_NOTES],
        "notes_short_nonlive": [label(r) for r in ex
                                if tgt(r).get("state") in NON_LIVE
                                and EMPTY_NOTES <= ((r.get("review_detail") or {})
                                                    .get("notes_len") or 0) < SHORT_NOTES],
        "notes_missing_detail_nonlive": [label(r) for r in ex
                                         if tgt(r).get("state") in NON_LIVE
                                         and not (r.get("review_detail") or {}).get("id")],
        "demo_required_no_demo_name": [r["slug"] for r in ex
                                       if (r.get("review_detail") or {}).get("demo_required")
                                       and not (r.get("review_detail") or {}).get("demo_name")],
        "territories_under_175": {
            r["slug"]: [r.get("availability_status"), r.get("territories_available"),
                        r.get("territories_total"), r.get("territories_unavailable")]
            for r in ex if r.get("availability_status") != 200
            or (r.get("territories_available") or 0) < 175},
        "privacy_visible_blockers": {
            r["slug"]: {
                "privacy_url_empty": sorted({loc for i in r.get("app_infos") or []
                                             for loc in i.get("privacy_url_empty_locales")
                                             or []}),
                "age_rating_null_keys": r.get("age_rating_null_keys"),
                "content_rights": r.get("content_rights"),
                "category_missing": not any(i.get("primary_category")
                                            for i in r.get("app_infos") or []),
                "build_encryption": tgt(r).get("encryption"),
                "copyright_missing": not tgt(r).get("copyright")}
            for r in ex
            if any(i.get("privacy_url_empty_locales") for i in r.get("app_infos") or [])
            or r.get("age_rating_null_keys") or not r.get("content_rights")
            or not any(i.get("primary_category") for i in r.get("app_infos") or [])
            or (tgt(r).get("state") in NON_LIVE and tgt(r).get("encryption") is None
                and tgt(r).get("build"))
            or (tgt(r).get("state") in NON_LIVE and not tgt(r).get("copyright"))},
        "app_privacy_questionnaire": "not exposed by ASC API (no read/write endpoint); "
                                     "only privacy-adjacent blockers above are API-visible",
        "notes_actions": actions,
    }
    return summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["audit", "apply-notes"], required=True)
    ap.add_argument("--slugs", default="")
    opts = ap.parse_args()
    data = json.loads(Path(".github/factory_apps.json").read_text())
    apps = [(s, p) for s, p in data.get("apps", []) if p.startswith("com.roidnet.")]
    if opts.slugs.strip():
        wanted = [s.strip() for s in opts.slugs.split(",") if s.strip()]
        known = {s for s, _ in apps}
        unknown = [s for s in wanted if s not in known]
        if unknown:
            print(f"unknown/non-worked slugs refused: {unknown}")
            return 1
        apps = [(s, p) for s, p in apps if s in wanted]
    worked = {pkg: slug for slug, pkg in apps}
    asc = ASC()
    records, excluded, partial, actions = [], 0, False, []
    try:
        st, all_apps, _, d = asc.get_all(
            "/v1/apps?limit=200&fields[apps]=bundleId,name,primaryLocale,"
            "contentRightsDeclaration,isOrEverWasMadeForKids")
        if st >= 400:
            print(f"apps list failed {st} {err_text(d)}")
            return 1
        by_bundle = {}
        for a in all_apps:
            bundle = (a.get("attributes") or {}).get("bundleId")
            if bundle in worked:
                by_bundle[bundle] = a
            else:
                excluded += 1
        print(f"worked={len(apps)} apple_total={len(all_apps)} excluded={excluded}")
        for slug, pkg in apps:
            rec = audit_app(asc, slug, pkg, by_bundle.get(pkg))
            records.append(rec)
            t = rec.get("target") or {}
            print(f"{slug}: exists={rec.get('exists')} state={t.get('state')} "
                  f"v={t.get('version')} release={t.get('release_type')} "
                  f"notes_len={(rec.get('review_detail') or {}).get('notes_len')} "
                  f"terr={rec.get('territories_available')}", flush=True)
            if opts.mode == "apply-notes" and rec.get("exists"):
                act = apply_notes(asc, rec)
                if act["action"] != "skip_not_empty":
                    actions.append(act)
                    print(f"  notes_action {json.dumps(act, ensure_ascii=False)}",
                          flush=True)
    except RateLimited as e:
        partial = True
        print(f"HARD STOP 429: {e}; partial records={len(records)}")
    summary = summarize(records, opts.mode, asc, excluded, partial, actions)
    Path("apple-fleet-report.json").write_text(
        json.dumps({"summary": summary, "apps": records}, ensure_ascii=False, indent=1))
    lines = [f"# Apple fleet {opts.mode}", "", "```json",
             json.dumps(summary, ensure_ascii=False, indent=1), "```"]
    Path("apple-fleet-report.md").write_text("\n".join(lines))
    print("\n".join(lines))
    return 2 if partial else 0


if __name__ == "__main__":
    raise SystemExit(main())
