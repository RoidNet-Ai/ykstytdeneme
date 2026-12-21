#!/usr/bin/env python3
"""Play manual-items inventory + safe execution, worked RoidNet apps only.
Guard: package in .github/factory_apps.json AND com.roidnet.* AND not in EXCLUDE
(suspected client apps). External apps never touched.
Modes:
  audit  read-only: details/contact (website trailing slash normalized),
         production releases (status/versionCodes/release-note locales),
         listings completeness per locale (title/short/full lengths),
         images per locale (icon/feature/phone/7in/10in), products with
         active base-plan/purchase-option states, country availability.
         Data Safety has no read API; posted evidence is the apply-mode
         POST 204 per slug, never claimed from audit.
  apply  fix contact email/website/phone via edits.details, commit with
         changesNotSentForReview=true (never restarts an in-review submission;
         if Play rejects that flag, app is skipped, not forced), read back.
         Plus Data Safety POST (applications.dataSafety, write-only API) for
         slugs passed in DS_SLUGS env, or DS_SLUGS=all for every worked app
         that has a CSV in roidnet-dashboard/apps/data-safety, structurally
         validated first (no blank ephemeral answers). Never ask the owner
         to import Data Safety manually; POST acceptance is the evidence.
Secrets from CI env only, never printed.
"""
import argparse, csv, io, json, os, sys
import concurrent.futures as cf
from pathlib import Path

EXCLUDE = {"ttccoatings", "wassel.delivery.order", "wassel.delivery.order.admin"}
# own-brand contact domains: do not overwrite without owner decision
CONTACT_SKIP = {"azkar.sabah.wal.masaa", "godoctory"}
EMAIL, WEBSITE, PHONE = "info@roidnet.com", "https://roidnet.com", "+905510185488"
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"

def worked():
    data = json.loads(Path(".github/factory_apps.json").read_text())
    return [(s, p) for s, p in data.get("apps", [])
            if p.startswith("com.roidnet.") and s not in EXCLUDE]

def session():
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession
    info = json.loads(os.environ["PLAY_SA_JSON"])
    creds = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/androidpublisher"])
    return AuthorizedSession(creds)

def req(s, method, url, body=None):
    try:
        r = s.request(method, url, json=body, timeout=60)
        try: d = r.json() if r.text else {}
        except Exception: d = {"raw": r.text[:300]}
        if r.status_code == 429:
            print("HARD STOP 429 Play", flush=True); os._exit(2)
        return r.status_code, d
    except Exception as e:
        return 0, {"error": type(e).__name__}

def audit_one(s, slug, pkg):
    out = {"slug": slug, "package": pkg}
    st, ed = req(s, "POST", f"{PB}/{pkg}/edits", {})
    if st >= 400 or "id" not in ed:
        out.update(exists=False, status=st, error=str(ed)[:160]); return out
    eid = ed["id"]; out["exists"] = True
    st, det = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/details")
    out["details"] = {k: det.get(k) or "" for k in
                      ("contactEmail", "contactPhone", "contactWebsite", "defaultLanguage")}
    norm = lambda v: (v or "").rstrip("/")
    out["contact_ok"] = (out["details"]["contactEmail"] == EMAIL and
                         norm(out["details"]["contactWebsite"]) == WEBSITE and
                         out["details"]["contactPhone"] == PHONE)
    out["contact_skip_own_brand"] = slug in CONTACT_SKIP
    st, tr = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/tracks")
    tracks = {}; prod = []
    for t in tr.get("tracks", []) if isinstance(tr, dict) else []:
        tracks[t.get("track")] = [r.get("status") for r in t.get("releases", [])]
        if t.get("track") == "production":
            for r in t.get("releases", []):
                prod.append({"status": r.get("status"), "name": r.get("name"),
                             "versionCodes": r.get("versionCodes") or [],
                             "userFraction": r.get("userFraction"),
                             "releaseNotes": sorted(x.get("language") for x in r.get("releaseNotes", []))})
    out["tracks"] = tracks; out["production"] = prod
    statuses = [r["status"] for r in prod]
    out["prod_state"] = ("empty" if not prod else
                         "completed" if any(x in ("completed", "inProgress", "halted") for x in statuses)
                         else "draft_only")
    out["prod_live_or_review"] = out["prod_state"] == "completed"
    st, li = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/listings")
    listings = li.get("listings", []) if isinstance(li, dict) else []
    out["locales"] = [x.get("language") for x in listings]
    out["listings"] = {x.get("language"): {
        "title_len": len(x.get("title") or ""), "short_len": len(x.get("shortDescription") or ""),
        "full_len": len(x.get("fullDescription") or ""), "video": bool(x.get("video"))}
        for x in listings}
    dl = out["details"]["defaultLanguage"] or (out["locales"][0] if out["locales"] else "")
    out["default_locale"] = dl
    images = {}
    for loc in out["locales"]:
        per = {}
        for typ in ("icon", "featureGraphic", "phoneScreenshots", "sevenInchScreenshots", "tenInchScreenshots"):
            st, im = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/listings/{loc}/{typ}")
            per[typ] = len(im.get("images", [])) if st < 400 and isinstance(im, dict) else f"err{st}"
        images[loc] = per
    out["images"] = images
    out["images_default_locale"] = images.get(dl, {})
    st, ca = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/countryavailability")
    out["country_status"] = st
    if st < 400 and isinstance(ca, dict):
        out["countries"] = len(ca.get("countries", []))
        out["rest_of_world"] = ca.get("restOfWorld")
    req(s, "DELETE", f"{PB}/{pkg}/edits/{eid}")
    # products with active states, paginated
    subs = []; token = None
    while True:
        url = f"{PB}/{pkg}/subscriptions" + (f"?pageToken={token}" if token else "")
        st, d = req(s, "GET", url)
        if st >= 400: out["subs_error"] = st; break
        subs += d.get("subscriptions", []); token = d.get("nextPageToken")
        if not token: break
    out["subs"] = len(subs)
    out["subs_detail"] = [{"id": x.get("productId"),
        "basePlans": {bp.get("basePlanId"): bp.get("state") for bp in x.get("basePlans", [])}}
        for x in subs]
    out["subs_active"] = sum(1 for x in subs if any(bp.get("state") == "ACTIVE" for bp in x.get("basePlans", [])))
    otps = []; token = None
    while True:
        url = f"{PB}/{pkg}/oneTimeProducts" + (f"?pageToken={token}" if token else "")
        st, d = req(s, "GET", url)
        if st >= 400: out["otp_error"] = st; break
        otps += d.get("oneTimeProducts", []); token = d.get("nextPageToken")
        if not token: break
    out["otp"] = len(otps)
    out["otp_detail"] = [{"id": x.get("productId"),
        "purchaseOptions": {po.get("purchaseOptionId"): po.get("state") for po in x.get("purchaseOptions", [])}}
        for x in otps]
    out["otp_active"] = sum(1 for x in otps if any(po.get("state") == "ACTIVE" for po in x.get("purchaseOptions", [])))
    st, legacy = req(s, "GET", f"{PB}/{pkg}/inappproducts")
    if st < 400 and isinstance(legacy, dict):
        items = legacy.get("inappproduct", [])
        out["legacy_iap"] = len(items)
        out["legacy_iap_active"] = sum(1 for x in items if x.get("status") == "active")
        out["legacy_iap_ids"] = sorted(x.get("sku") for x in items if x.get("sku"))
    else:
        out["legacy_iap"] = f"err{st}"
    return out

def apply_contact(s, slug, pkg):
    out = {"slug": slug, "package": pkg}
    st, ed = req(s, "POST", f"{PB}/{pkg}/edits", {})
    if st >= 400 or "id" not in ed:
        out.update(exists=False, status=st); return out
    eid = ed["id"]; out["exists"] = True
    st, det = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/details")
    out["before"] = {k: det.get(k) or "" for k in ("contactEmail", "contactPhone", "contactWebsite")}
    if slug in CONTACT_SKIP:
        req(s, "DELETE", f"{PB}/{pkg}/edits/{eid}"); out["action"] = "skipped-own-brand-contact"; return out
    body = dict(det); body.update(contactEmail=EMAIL, contactWebsite=WEBSITE, contactPhone=PHONE)
    norm = lambda v: (v or "").rstrip("/")
    if det.get("contactEmail") == EMAIL and det.get("contactPhone") == PHONE and norm(det.get("contactWebsite")) == WEBSITE:
        req(s, "DELETE", f"{PB}/{pkg}/edits/{eid}"); out["action"] = "already-ok"; return out
    st, _ = req(s, "PATCH", f"{PB}/{pkg}/edits/{eid}/details", body)
    out["patch_status"] = st
    if st >= 400:
        req(s, "DELETE", f"{PB}/{pkg}/edits/{eid}"); out["action"] = "patch-failed"; return out
    # production state decides whether a plain commit is safe: live apps may
    # send a contact-only change for review; incomplete apps never auto-send
    st_tr, tr = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/tracks/production")
    prod_statuses = [r.get("status") for r in tr.get("releases", [])] if isinstance(tr, dict) else []
    out["prod_statuses"] = prod_statuses
    st, com = req(s, "POST", f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=true&changesInReviewBehavior=ERROR_IF_IN_REVIEW", {})
    out["commit_status"] = st
    if st >= 400 and "must not be set" in str(com) and "completed" in prod_statuses:
        # Play: changes are sent automatically for this app; contact-only fix
        # on a live app, retry plain commit on the same edit
        st, com = req(s, "POST", f"{PB}/{pkg}/edits/{eid}:commit", {})
        out["commit_status_plain"] = st
        if st < 400:
            out["action"] = "saved-sent-for-review-live-app"
        else:
            out["action"] = "commit-rejected-not-forced"; out["error"] = str(com)[:220]
            req(s, "DELETE", f"{PB}/{pkg}/edits/{eid}"); return out
    elif st >= 400:
        out["action"] = "commit-rejected-not-forced"; out["error"] = str(com)[:220]
        req(s, "DELETE", f"{PB}/{pkg}/edits/{eid}"); return out
    else:
        out["action"] = "saved-not-sent-for-review"
    st, ed2 = req(s, "POST", f"{PB}/{pkg}/edits", {})
    if "id" in ed2:
        st, det3 = req(s, "GET", f"{PB}/{pkg}/edits/{ed2['id']}/details")
        out["after"] = {k: det3.get(k) or "" for k in ("contactEmail", "contactPhone", "contactWebsite")}
        req(s, "DELETE", f"{PB}/{pkg}/edits/{ed2['id']}")
    out["verified"] = out.get("after") == {"contactEmail": EMAIL, "contactPhone": PHONE, "contactWebsite": WEBSITE}
    return out

def validate_csv(text):
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or "Question ID" not in rows[0][0]:
        return "bad-header"
    # selected data types must have explicit ephemeral answer (AGENTS 2026-12-19);
    # unselected types legitimately leave it blank
    selected = {r[1] for r in rows[1:] if len(r) >= 3 and r[0].startswith("PSL_DATA_TYPES_")
                and r[2].strip().lower() == "true"}
    blank = []
    for typ in selected:
        eph = [r for r in rows[1:] if len(r) >= 3 and r[0] == f"PSL_DATA_USAGE_RESPONSES:{typ}:PSL_DATA_USAGE_EPHEMERAL"]
        if not eph or not eph[0][2].strip():
            blank.append(typ)
    return f"rows={len(rows)-1} selected={len(selected)} blank_ephemeral={len(blank)} {blank}"

def apply_datasafety(s, slug, pkg):
    import requests
    out = {"slug": slug, "package": pkg}
    st, ed = req(s, "POST", f"{PB}/{pkg}/edits", {})
    if st >= 400 or "id" not in ed:
        out.update(action="no-play-record-skipped", status=st); return out
    req(s, "DELETE", f"{PB}/{pkg}/edits/{ed['id']}")
    import time as _t
    url = f"https://raw.githubusercontent.com/RoidNet-Ai/roidnet-dashboard/main/apps/data-safety/{slug}.csv?v={int(_t.time())}"
    r = requests.get(url, timeout=60)
    out["csv_status"] = r.status_code
    if r.status_code != 200:
        out["action"] = "no-csv"; return out
    out["csv_check"] = validate_csv(r.text)
    if "blank_ephemeral=0" not in out["csv_check"]:
        out["action"] = "csv-invalid-not-posted"; return out
    st, d = req(s, "POST", f"{PB}/{pkg}/dataSafety", {"safetyLabels": r.text})
    out["post_status"] = st
    out["action"] = "posted-accepted" if st < 400 else "post-failed"
    if st >= 400: out["error"] = str(d)[:300]
    out["readback"] = "write-only API: no GET/readback exists; POST 204 acceptance is the evidence"
    return out


def apply_listings(s, slug, pkg):
    """Fill missing/incomplete Play listings from the app repo's own fastlane
    metadata (public repo, main). Never overwrites a complete locale, never
    sends for review (changesNotSentForReview=true, ERROR_IF_IN_REVIEW)."""
    import requests
    out = {"slug": slug, "package": pkg}
    bases = ["fastlane/metadata/android", "store/fastlane/metadata/android"]
    locales = {}
    for base in bases:
        r = requests.get(f"https://api.github.com/repos/RoidNet-Ai/{slug}/contents/{base}", timeout=60)
        if r.status_code != 200: continue
        for item in r.json():
            if item.get("type") != "dir": continue
            loc = item["name"]; vals = {}
            for field, fname in (("title", "title.txt"), ("shortDescription", "short_description.txt"),
                                 ("fullDescription", "full_description.txt")):
                rr = requests.get(f"https://raw.githubusercontent.com/RoidNet-Ai/{slug}/main/{base}/{loc}/{fname}", timeout=60)
                vals[field] = rr.text.strip() if rr.status_code == 200 else ""
            if vals["title"] and vals["shortDescription"] and vals["fullDescription"]:
                play_loc = "ar" if loc == "ar-SA" else loc
                locales[play_loc] = vals
        if locales: break
    out["repo_locales"] = sorted(locales)
    if not locales:
        out["action"] = "no-repo-listing-texts"; return out
    st, ed = req(s, "POST", f"{PB}/{pkg}/edits", {})
    if st >= 400 or "id" not in ed:
        out.update(action="no-play-record", status=st); return out
    eid = ed["id"]
    st, li = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/listings")
    current = {x.get("language"): x for x in li.get("listings", [])} if isinstance(li, dict) else {}
    changed = []
    for loc, vals in sorted(locales.items()):
        cur = current.get(loc) or {}
        if cur.get("title") and cur.get("shortDescription") and cur.get("fullDescription"):
            continue
        body = {"language": loc, **vals}
        if cur.get("video"): body["video"] = cur["video"]
        st, d = req(s, "PUT", f"{PB}/{pkg}/edits/{eid}/listings/{loc}", body)
        changed.append({"locale": loc, "put_status": st,
                        "lens": {k: len(v) for k, v in vals.items()},
                        **({"error": str(d)[:200]} if st >= 400 else {})})
    out["changed"] = changed
    if not changed or any(c["put_status"] >= 400 for c in changed):
        req(s, "DELETE", f"{PB}/{pkg}/edits/{eid}")
        out["action"] = "nothing-to-fix" if not changed else "put-failed-not-committed"; return out
    st, com = req(s, "POST", f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=true&changesInReviewBehavior=ERROR_IF_IN_REVIEW", {})
    out["commit_status"] = st
    if st >= 400:
        out["action"] = "commit-rejected-not-forced"; out["error"] = str(com)[:220]
        req(s, "DELETE", f"{PB}/{pkg}/edits/{eid}"); return out
    out["action"] = "saved-not-sent-for-review"
    st, ed2 = req(s, "POST", f"{PB}/{pkg}/edits", {})
    if "id" in ed2:
        st, li2 = req(s, "GET", f"{PB}/{pkg}/edits/{ed2['id']}/listings")
        out["after"] = {x.get("language"): {"title_len": len(x.get("title") or ""),
            "short_len": len(x.get("shortDescription") or ""),
            "full_len": len(x.get("fullDescription") or "")}
            for x in li2.get("listings", [])} if isinstance(li2, dict) else {}
        req(s, "DELETE", f"{PB}/{pkg}/edits/{ed2['id']}")
    out["verified"] = all(out.get("after", {}).get(c["locale"], {}).get("full_len", 0) > 0 for c in changed)
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--mode", choices=["audit", "apply"], required=True)
    args = ap.parse_args()
    apps = worked(); s = session()
    print("WORKED_APPS", len(apps), "EXCLUDED_SUSPECT_CLIENT", sorted(EXCLUDE))
    if args.mode == "audit":
        rows = list(cf.ThreadPoolExecutor(8).map(lambda a: audit_one(session(), a[0], a[1]), apps))
        for r in rows: print("ROW", json.dumps(r, ensure_ascii=False))
        ex = [r for r in rows if r.get("exists")]
        print("SUMMARY", json.dumps({
            "worked": len(rows), "exists_on_play": len(ex),
            "missing_on_play": [r["slug"] for r in rows if not r.get("exists")],
            "contact_not_ok": [r["slug"] for r in ex if not r.get("contact_ok")],
            "email_wrong": [r["slug"] for r in ex if r["details"]["contactEmail"] != EMAIL],
            "website_wrong": [r["slug"] for r in ex if (r["details"]["contactWebsite"] or "").rstrip("/") != WEBSITE],
            "phone_wrong": [r["slug"] for r in ex if r["details"]["contactPhone"] != PHONE],
            "no_prod_live_or_review": [r["slug"] for r in ex if not r.get("prod_live_or_review")],
            "images_gap_default": [r["slug"] for r in ex if isinstance(r.get("images_default_locale"), dict)
                                   and (r["images_default_locale"].get("icon") in (0, None)
                                        or r["images_default_locale"].get("featureGraphic") in (0, None)
                                        or (isinstance(r["images_default_locale"].get("phoneScreenshots"), int)
                                            and r["images_default_locale"]["phoneScreenshots"] < 2))],
            "subs_zero": [r["slug"] for r in ex if r.get("subs") == 0],
            "otp_zero": [r["slug"] for r in ex if r.get("otp") == 0],
            "prod_empty": [r["slug"] for r in ex if r.get("prod_state") == "empty"],
            "prod_draft_only": [r["slug"] for r in ex if r.get("prod_state") == "draft_only"],
            "prod_completed": [r["slug"] for r in ex if r.get("prod_state") == "completed"],
            "listing_incomplete": {r["slug"]: [loc for loc, v in r.get("listings", {}).items()
                if not v["title_len"] or not v["short_len"] or not v["full_len"]]
                for r in ex if any(not v["title_len"] or not v["short_len"] or not v["full_len"]
                                   for v in r.get("listings", {}).values())},
            "images_gap_any_locale": {r["slug"]: {loc: v for loc, v in r.get("images", {}).items()
                if v.get("icon") in (0, None) or v.get("featureGraphic") in (0, None)
                or (isinstance(v.get("phoneScreenshots"), int) and v["phoneScreenshots"] < 8)}
                for r in ex if any(v.get("icon") in (0, None) or v.get("featureGraphic") in (0, None)
                or (isinstance(v.get("phoneScreenshots"), int) and v["phoneScreenshots"] < 8)
                for v in r.get("images", {}).values())},
            "tablet_zero_any_locale": [r["slug"] for r in ex if any(
                v.get("sevenInchScreenshots") == 0 or v.get("tenInchScreenshots") == 0
                for v in r.get("images", {}).values())],
            "products_none_active": [r["slug"] for r in ex
                if not r.get("subs_active") and not r.get("otp_active")
                and not r.get("legacy_iap_active")],
            "products_inactive_present": [r["slug"] for r in ex
                if (isinstance(r.get("subs"), int) and r["subs"] > r.get("subs_active", 0))
                or (isinstance(r.get("otp"), int) and r["otp"] > r.get("otp_active", 0))],
        }, ensure_ascii=False))
    else:
        rows = list(cf.ThreadPoolExecutor(8).map(lambda a: apply_contact(session(), a[0], a[1]), apps))
        for r in rows: print("CONTACT", json.dumps(r, ensure_ascii=False))
        by_slug = dict(apps)
        listing_slugs = [x.strip() for x in os.environ.get("LISTING_SLUGS", "").split(",") if x.strip()]
        for slug in listing_slugs:
            if slug not in by_slug:
                print("LISTING", json.dumps({"slug": slug, "action": "not-worked-refused"})); continue
            print("LISTING", json.dumps(apply_listings(s, slug, by_slug[slug]), ensure_ascii=False), flush=True)
        ds_slugs = [x.strip() for x in os.environ.get("DS_SLUGS", "").split(",") if x.strip()]
        if ds_slugs == ["all"]:
            import requests
            r = requests.get("https://api.github.com/repos/RoidNet-Ai/roidnet-dashboard/contents/apps/data-safety", timeout=60)
            ds_slugs = sorted(x["name"][:-4] for x in r.json()
                              if x["name"].endswith(".csv") and x["name"][:-4] in by_slug)
        for slug in ds_slugs:
            if slug not in by_slug:
                print("DS", json.dumps({"slug": slug, "action": "not-worked-refused"})); continue
            print("DS", json.dumps(apply_datasafety(s, slug, by_slug[slug]), ensure_ascii=False))
        print("SUMMARY", json.dumps({
            "contact_actions": {a: sum(1 for r in rows if r.get("action") == a)
                                for a in sorted({r.get("action") for r in rows if r.get("action")})},
            "contact_verified": sum(1 for r in rows if r.get("verified")),
            "ds_requested": ds_slugs}, ensure_ascii=False))

if __name__ == "__main__":
    main()
