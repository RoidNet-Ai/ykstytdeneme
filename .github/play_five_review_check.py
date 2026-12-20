#!/usr/bin/env python3
"""Five first-release Play apps: precise state + explicit send-for-review.

Guard: only the five named slugs, package must be com.roidnet.<slug> and
present in .github/factory_apps.json (worked apps). External/client apps
are never touched. Apple is never touched.

audit: read-only (transient edit created, validated, deleted; no commit).
send:  per app, audit gate first (listings/images/products/release notes/
       validate). If complete, re-assert the production track exactly as
       read in a fresh edit, validate, then commit with
       changesNotSentForReview=false AND
       changesInReviewBehavior=ERROR_IF_IN_REVIEW.
       - commit 200            -> was NOT in review; now sent.
       - 400 changes-in-review -> already in review; review untouched,
                                  edit deleted. This is the proof that a
                                  first-release "draft" release status was
                                  already sent (draft app: Play only allows
                                  draft release status before first publish).
       - 400 parameter must not be set (auto-send app) -> retry same edit
                                  commit with only ERROR_IF_IN_REVIEW.
Data Safety: write-only API, no readback. Audit only checks the dashboard
CSV exists and is structurally valid (no blank ephemeral answers); it does
not re-POST, so an in-review submission is never disturbed.
Secrets from CI env only, never printed.
"""
import argparse, csv, io, json, os, sys, time
from pathlib import Path

APPS = [
    ("smallbusinessdeductions", "com.roidnet.smallbusinessdeductions"),
    ("collage.arabic", "com.roidnet.collage.arabic"),
    ("sleepresetcoach", "com.roidnet.sleepresetcoach"),
    ("visualschedule", "com.roidnet.visualschedule"),
    ("freelancecontracts", "com.roidnet.freelancecontracts"),
]
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
EMAIL, WEBSITE, PHONE = "info@roidnet.com", "https://roidnet.com", "+905510185488"


def session():
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession
    info = json.loads(os.environ["PLAY_SA_JSON"])
    creds = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/androidpublisher"])
    return AuthorizedSession(creds)


def req(s, method, url, body=None, params=None):
    try:
        r = s.request(method, url, json=body, params=params, timeout=90)
        try:
            d = r.json() if r.text else {}
        except Exception:
            d = {"raw": r.text[:500]}
        return r.status_code, d, r.text[:800]
    except Exception as e:
        return 0, {"error": type(e).__name__}, str(e)[:300]


def guard():
    data = json.loads(Path(".github/factory_apps.json").read_text())
    worked = {slug: pkg for slug, pkg in data.get("apps", [])}
    for slug, pkg in APPS:
        assert pkg.startswith("com.roidnet."), pkg
        assert worked.get(slug) == pkg, f"guard refuse {slug} {pkg} worked={worked.get(slug)}"
    print("GUARD ok worked-apps only", [p for _, p in APPS], flush=True)


def validate_csv(text):
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or "Question ID" not in rows[0][0]:
        return "bad-header"
    selected = {r[1] for r in rows[1:] if len(r) >= 3
                and r[0].startswith("PSL_DATA_TYPES_") and r[2].strip().lower() == "true"}
    blank = []
    for typ in selected:
        eph = [r for r in rows[1:] if len(r) >= 3
               and r[0] == f"PSL_DATA_USAGE_RESPONSES:{typ}:PSL_DATA_USAGE_EPHEMERAL"]
        if not eph or not eph[0][2].strip():
            blank.append(typ)
    return f"rows={len(rows)-1} selected={len(selected)} blank_ephemeral={len(blank)}"


def audit_one(s, slug, pkg):
    out = {"slug": slug, "package": pkg}
    st, ed, _ = req(s, "POST", f"{PB}/{pkg}/edits", {})
    out["edit_create_status"] = st
    if st >= 400 or "id" not in ed:
        out["exists"] = False
        out["error"] = str(ed)[:300]
        return out
    out["exists"] = True
    eid = ed["id"]
    try:
        st, det, _ = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/details")
        out["details_status"] = st
        out["details"] = {k: det.get(k) or "" for k in
                          ("contactEmail", "contactPhone", "contactWebsite", "defaultLanguage")}
        out["contact_ok"] = (
            out["details"]["contactEmail"] == EMAIL
            and out["details"]["contactPhone"] == PHONE
            and out["details"]["contactWebsite"].rstrip("/") == WEBSITE)
        st, tr, _ = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/tracks")
        out["tracks_status"] = st
        tracks = {}
        for t in tr.get("tracks", []) if isinstance(tr, dict) else []:
            tracks[t.get("track")] = [
                {"status": r.get("status"), "name": r.get("name"),
                 "versionCodes": r.get("versionCodes"),
                 "releaseNotes": [{"language": n.get("language"),
                                    "chars": len(n.get("text") or "")}
                                   for n in r.get("releaseNotes", [])]}
                for r in t.get("releases", [])]
        out["tracks"] = tracks
        out["_prod_releases_raw"] = []
        for t in tr.get("tracks", []) if isinstance(tr, dict) else []:
            if t.get("track") == "production":
                out["_prod_releases_raw"] = t.get("releases", [])
        st, li, _ = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/listings")
        out["listings_status"] = st
        listings = {}
        for x in li.get("listings", []) if isinstance(li, dict) else []:
            listings[x.get("language")] = {
                "title": x.get("title"),
                "short_chars": len(x.get("shortDescription") or ""),
                "full_chars": len(x.get("fullDescription") or "")}
        out["listings"] = listings
        images = {}
        for lang in listings:
            images[lang] = {}
            for typ in ("icon", "featureGraphic", "phoneScreenshots",
                        "sevenInchScreenshots", "tenInchScreenshots"):
                st, im, _ = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/listings/{lang}/{typ}")
                images[lang][typ] = len(im.get("images", [])) if st < 400 and isinstance(im, dict) else f"err{st}"
        out["images"] = images
        st, bu, _ = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/bundles")
        out["bundles_status"] = st
        out["bundle_codes"] = sorted(
            b.get("versionCode") for b in bu.get("bundles", [])) if isinstance(bu, dict) else []
        st, ca, _ = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/countryavailability")
        out["country_status"] = st
        if st < 400 and isinstance(ca, dict):
            out["countries"] = len(ca.get("countries", []))
            out["rest_of_world"] = ca.get("restOfWorld")
        st, vd, vtext = req(s, "POST", f"{PB}/{pkg}/edits/{eid}:validate", {})
        out["validate_status"] = st
        if st >= 400:
            out["validate_error"] = vtext[:600]
    finally:
        req(s, "DELETE", f"{PB}/{pkg}/edits/{eid}")
    st, subs, _ = req(s, "GET", f"{PB}/{pkg}/subscriptions")
    out["subs_status"] = st
    out["subs"] = [{"productId": x.get("productId"),
                    "basePlans": [(b.get("basePlanId"), b.get("state"))
                                  for b in x.get("basePlans", [])]}
                   for x in subs.get("subscriptions", [])] if isinstance(subs, dict) else []
    st, otp, _ = req(s, "GET", f"{PB}/{pkg}/oneTimeProducts")
    out["otp_status"] = st
    out["otp"] = [{"productId": x.get("productId"),
                   "purchaseOptions": [(o.get("purchaseOptionId"), o.get("state"))
                                       for o in x.get("purchaseOptions", [])]}
                  for x in otp.get("oneTimeProducts", [])] if isinstance(otp, dict) else []
    # Data Safety CSV source check only (write-only API; no re-post here)
    try:
        import requests
        url = (f"https://raw.githubusercontent.com/RoidNet-Ai/roidnet-dashboard/"
               f"main/apps/data-safety/{slug}.csv?v={int(time.time())}")
        r = requests.get(url, timeout=60)
        out["ds_csv_status"] = r.status_code
        out["ds_csv_check"] = validate_csv(r.text) if r.status_code == 200 else "missing"
    except Exception as e:
        out["ds_csv_status"] = 0
        out["ds_csv_check"] = f"fetch-error {type(e).__name__}"
    out["gaps"] = gaps(out)
    out["complete"] = not out["gaps"]
    return out


def gaps(out):
    g = []
    if not out.get("exists"):
        return ["no-play-record"]
    prod = out.get("tracks", {}).get("production", [])
    if len(prod) != 1:
        g.append(f"production-releases={len(prod)}")
    else:
        rel = prod[0]
        if rel.get("status") not in ("draft", "completed", "inProgress"):
            g.append(f"production-status={rel.get('status')}")
        if not rel.get("versionCodes"):
            g.append("no-version-codes")
        notes = {n["language"] for n in rel.get("releaseNotes", []) if n.get("chars", 0) > 0}
        # release-note language may be ar vs listing ar and en-US; require
        # a note for every listing locale, allowing base-language match
        for lang in out.get("listings", {}):
            base = lang.split("-")[0]
            if lang not in notes and base not in {n.split("-")[0] for n in notes}:
                g.append(f"release-notes-missing-{lang}")
        if not notes:
            g.append("release-notes-empty")
    for lang, li in out.get("listings", {}).items():
        if not li.get("title") or li.get("short_chars", 0) == 0 or li.get("full_chars", 0) == 0:
            g.append(f"listing-incomplete-{lang}")
        im = out.get("images", {}).get(lang, {})
        if im.get("icon") != 1:
            g.append(f"icon-{lang}={im.get('icon')}")
        if im.get("featureGraphic") != 1:
            g.append(f"feature-{lang}={im.get('featureGraphic')}")
        if im.get("phoneScreenshots") != 8:
            g.append(f"phone-screenshots-{lang}={im.get('phoneScreenshots')}")
    if not out.get("listings"):
        g.append("no-listings")
    if not out.get("contact_ok"):
        g.append("contact-not-ok")
    for sub in out.get("subs", []):
        if not sub["basePlans"] or any(st != "ACTIVE" for _, st in sub["basePlans"]):
            g.append(f"sub-not-active-{sub['productId']}={sub['basePlans']}")
    for p in out.get("otp", []):
        if not p["purchaseOptions"] or any(st != "ACTIVE" for _, st in p["purchaseOptions"]):
            g.append(f"otp-not-active-{p['productId']}={p['purchaseOptions']}")
    if not out.get("subs") and not out.get("otp"):
        g.append("no-products")
    if out.get("validate_status") != 200:
        g.append(f"validate={out.get('validate_status')}")
    if out.get("ds_csv_status") != 200 or "blank_ephemeral=0" not in str(out.get("ds_csv_check")):
        g.append(f"ds-csv={out.get('ds_csv_status')}/{out.get('ds_csv_check')}")
    return g


def public(out):
    return {k: v for k, v in out.items() if not k.startswith("_")}


def send_one(s, slug, pkg):
    audit = audit_one(s, slug, pkg)
    print("AUDIT", json.dumps(public(audit), ensure_ascii=False), flush=True)
    result = {"slug": slug, "package": pkg, "complete": audit["complete"],
              "gaps": audit["gaps"]}
    prod = audit.get("tracks", {}).get("production", [])
    if prod and prod[0].get("status") in ("completed", "inProgress"):
        result["verdict"] = "already-released-or-rollout"
        result["changed"] = "nothing"
        print("RESULT", json.dumps(result, ensure_ascii=False), flush=True)
        return result
    if not audit["complete"]:
        result["verdict"] = "not-sent-incomplete-gate"
        result["changed"] = "nothing"
        print("RESULT", json.dumps(result, ensure_ascii=False), flush=True)
        return result
    # Fresh edit, re-assert production exactly as read, validate, commit
    # with ERROR_IF_IN_REVIEW so an existing review is never restarted.
    st, ed, _ = req(s, "POST", f"{PB}/{pkg}/edits", {})
    if st >= 400 or "id" not in ed:
        result.update(verdict="edit-create-failed", changed="nothing", status=st)
        print("RESULT", json.dumps(result, ensure_ascii=False), flush=True)
        return result
    eid = ed["id"]
    releases = []
    for r in audit["_prod_releases_raw"]:
        rel = {k: r[k] for k in ("name", "versionCodes", "status", "releaseNotes",
                                 "userFraction", "inAppUpdatePriority",
                                 "countryTargeting") if k in r}
        releases.append(rel)
    st, put, ptext = req(s, "PUT", f"{PB}/{pkg}/edits/{eid}/tracks/production",
                         {"track": "production", "releases": releases})
    result["track_put_status"] = st
    if st >= 400:
        result.update(verdict="track-put-failed", changed="nothing", error=ptext[:600])
        req(s, "DELETE", f"{PB}/{pkg}/edits/{eid}")
        print("RESULT", json.dumps(result, ensure_ascii=False), flush=True)
        return result
    st, vd, vtext = req(s, "POST", f"{PB}/{pkg}/edits/{eid}:validate", {})
    result["validate_before_commit"] = st
    if st >= 400:
        result.update(verdict="validate-failed-not-sent", changed="nothing",
                      error=vtext[:600])
        req(s, "DELETE", f"{PB}/{pkg}/edits/{eid}")
        print("RESULT", json.dumps(result, ensure_ascii=False), flush=True)
        return result
    params = {"changesNotSentForReview": "false",
              "changesInReviewBehavior": "ERROR_IF_IN_REVIEW"}
    st, com, ctext = req(s, "POST", f"{PB}/{pkg}/edits/{eid}:commit", {}, params=params)
    result["commit_status"] = st
    result["commit_params"] = params
    low = ctext.lower()
    if st >= 400 and "changesnotsentforreview" in low and "must not be set" in low:
        # Auto-send app: parameter forbidden. Same edit, error-if-in-review only.
        params2 = {"changesInReviewBehavior": "ERROR_IF_IN_REVIEW"}
        st, com, ctext = req(s, "POST", f"{PB}/{pkg}/edits/{eid}:commit", {}, params=params2)
        result["commit_retry_status"] = st
        result["commit_retry_params"] = params2
        low = ctext.lower()
    if st < 400:
        result["verdict"] = "sent-now"
        result["changed"] = "committed changesNotSentForReview=false (or auto-send equivalent) with ERROR_IF_IN_REVIEW"
    elif "in review" in low or "changes are in review" in low or "already in review" in low:
        result["verdict"] = "already-in-review"
        result["changed"] = "nothing; commit refused by ERROR_IF_IN_REVIEW, edit deleted, review untouched"
        result["commit_error"] = ctext[:700]
        req(s, "DELETE", f"{PB}/{pkg}/edits/{eid}")
    else:
        result["verdict"] = "commit-failed"
        result["changed"] = "nothing"
        result["commit_error"] = ctext[:700]
        req(s, "DELETE", f"{PB}/{pkg}/edits/{eid}")
    print("RESULT", json.dumps(result, ensure_ascii=False), flush=True)
    return result


def probe_one(s, slug, pkg):
    """Discriminating in-review probe.

    An identical re-assert commit is accepted even while in review, so it
    cannot distinguish sent vs not-sent. This probe makes one harmless real
    change (production release name format, console-internal only) in a
    fresh edit and commits with ERROR_IF_IN_REVIEW:
      - 400 in-review -> already in review; edit deleted, review untouched,
                         name change discarded. Proof of sent.
      - commit 200    -> was NOT in review; this commit sends everything
                         for review now (with the harmless name format).
    """
    audit = audit_one(s, slug, pkg)
    print("AUDIT", json.dumps(public(audit), ensure_ascii=False), flush=True)
    result = {"slug": slug, "package": pkg, "complete": audit["complete"],
              "gaps": audit["gaps"]}
    if not audit["complete"]:
        result.update(verdict="not-sent-incomplete-gate", changed="nothing")
        print("RESULT", json.dumps(result, ensure_ascii=False), flush=True)
        return result
    st, ed, _ = req(s, "POST", f"{PB}/{pkg}/edits", {})
    if st >= 400 or "id" not in ed:
        result.update(verdict="edit-create-failed", changed="nothing", status=st)
        print("RESULT", json.dumps(result, ensure_ascii=False), flush=True)
        return result
    eid = ed["id"]
    releases = []
    for r in audit["_prod_releases_raw"]:
        rel = {k: r[k] for k in ("name", "versionCodes", "status", "releaseNotes",
                                 "userFraction", "inAppUpdatePriority",
                                 "countryTargeting") if k in r}
        code = str(rel["versionCodes"][0])
        base = rel["name"].split(" (")[0]
        rel["name"] = base if rel["name"] != base else f"{base} ({code})"
        result["probe_release_name"] = rel["name"]
        releases.append(rel)
    st, put, ptext = req(s, "PUT", f"{PB}/{pkg}/edits/{eid}/tracks/production",
                         {"track": "production", "releases": releases})
    result["track_put_status"] = st
    if st >= 400:
        result.update(verdict="track-put-failed", changed="nothing", error=ptext[:600])
        req(s, "DELETE", f"{PB}/{pkg}/edits/{eid}")
        print("RESULT", json.dumps(result, ensure_ascii=False), flush=True)
        return result
    st, vd, vtext = req(s, "POST", f"{PB}/{pkg}/edits/{eid}:validate", {})
    result["validate_before_commit"] = st
    if st >= 400:
        result.update(verdict="validate-failed-not-sent", changed="nothing",
                      error=vtext[:600])
        req(s, "DELETE", f"{PB}/{pkg}/edits/{eid}")
        print("RESULT", json.dumps(result, ensure_ascii=False), flush=True)
        return result
    params = {"changesNotSentForReview": "false",
              "changesInReviewBehavior": "ERROR_IF_IN_REVIEW"}
    st, com, ctext = req(s, "POST", f"{PB}/{pkg}/edits/{eid}:commit", {}, params=params)
    result["commit_status"] = st
    result["commit_params"] = params
    low = ctext.lower()
    if st >= 400 and "changesnotsentforreview" in low and "must not be set" in low:
        params2 = {"changesInReviewBehavior": "ERROR_IF_IN_REVIEW"}
        st, com, ctext = req(s, "POST", f"{PB}/{pkg}/edits/{eid}:commit", {}, params=params2)
        result["commit_retry_status"] = st
        result["commit_retry_params"] = params2
        low = ctext.lower()
    if st < 400:
        result["verdict"] = "was-not-in-review-sent-now-by-probe"
        result["changed"] = "release name format + committed changesNotSentForReview=false with ERROR_IF_IN_REVIEW"
    elif "in review" in low:
        result["verdict"] = "already-in-review-proof"
        result["changed"] = "nothing; probe commit refused, edit deleted, review untouched"
        result["commit_error"] = ctext[:700]
        req(s, "DELETE", f"{PB}/{pkg}/edits/{eid}")
    else:
        result["verdict"] = "commit-failed"
        result["changed"] = "nothing"
        result["commit_error"] = ctext[:700]
        req(s, "DELETE", f"{PB}/{pkg}/edits/{eid}")
    print("RESULT", json.dumps(result, ensure_ascii=False), flush=True)
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["audit", "send", "probe"], required=True)
    args = ap.parse_args()
    guard()
    s = session()
    if args.mode == "audit":
        rows = []
        for slug, pkg in APPS:
            row = audit_one(s, slug, pkg)
            rows.append(row)
            print("ROW", json.dumps(public(row), ensure_ascii=False), flush=True)
        print("SUMMARY", json.dumps(
            {r["slug"]: {"complete": r["complete"], "gaps": r["gaps"],
                         "production": r.get("tracks", {}).get("production")}
             for r in rows}, ensure_ascii=False), flush=True)
    elif args.mode == "probe":
        results = [probe_one(s, slug, pkg) for slug, pkg in APPS]
        print("SUMMARY", json.dumps(
            {r["slug"]: r["verdict"] for r in results}, ensure_ascii=False), flush=True)
    else:
        results = [send_one(s, slug, pkg) for slug, pkg in APPS]
        print("SUMMARY", json.dumps(
            {r["slug"]: r["verdict"] for r in results}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
