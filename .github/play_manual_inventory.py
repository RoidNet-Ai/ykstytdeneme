#!/usr/bin/env python3
"""Play manual-items inventory + safe execution, worked RoidNet apps only.
Guard: package in .github/factory_apps.json AND com.roidnet.* AND not in EXCLUDE
(suspected client apps). External apps never touched.
Modes:
  audit  read-only: details, tracks, listings locales, default-locale images,
         subscriptions/one-time products counts, country availability.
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
    out["contact_ok"] = (out["details"]["contactEmail"] == EMAIL and
                         out["details"]["contactWebsite"] == WEBSITE and
                         out["details"]["contactPhone"] == PHONE)
    st, tr = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/tracks")
    tracks = {}
    for t in tr.get("tracks", []) if isinstance(tr, dict) else []:
        tracks[t.get("track")] = [r.get("status") for r in t.get("releases", [])]
    out["tracks"] = tracks
    out["prod_live_or_review"] = any(x in ("completed", "inProgress", "halted")
                                     for x in tracks.get("production", []))
    st, li = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/listings")
    locales = [x.get("language") for x in li.get("listings", [])] if isinstance(li, dict) else []
    out["locales"] = locales
    dl = out["details"]["defaultLanguage"] or (locales[0] if locales else "")
    imgs = {}
    if dl:
        for typ in ("icon", "featureGraphic", "phoneScreenshots", "sevenInchScreenshots", "tenInchScreenshots"):
            st, im = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/listings/{dl}/{typ}")
            imgs[typ] = len(im.get("images", [])) if st < 400 and isinstance(im, dict) else f"err{st}"
    out["images_default_locale"] = imgs
    st, ca = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/countryavailability")
    out["country_status"] = st
    if st < 400 and isinstance(ca, dict):
        out["countries"] = len(ca.get("countries", []))
        out["rest_of_world"] = ca.get("restOfWorld")
    req(s, "DELETE", f"{PB}/{pkg}/edits/{eid}")
    st, subs = req(s, "GET", f"{PB}/{pkg}/subscriptions")
    out["subs"] = len(subs.get("subscriptions", [])) if st < 400 else f"err{st}"
    st, otp = req(s, "GET", f"{PB}/{pkg}/oneTimeProducts")
    out["otp"] = len(otp.get("oneTimeProducts", [])) if st < 400 else f"err{st}"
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
    st, com = req(s, "POST", f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=true&changesInReviewBehavior=ERROR_IF_IN_REVIEW", {})
    out["commit_status"] = st
    if st >= 400:
        out["action"] = "commit-rejected-not-forced"; out["error"] = str(com)[:220]
        req(s, "DELETE", f"{PB}/{pkg}/edits/{eid}"); return out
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
            "website_wrong": [r["slug"] for r in ex if r["details"]["contactWebsite"] != WEBSITE],
            "phone_wrong": [r["slug"] for r in ex if r["details"]["contactPhone"] != PHONE],
            "no_prod_live_or_review": [r["slug"] for r in ex if not r.get("prod_live_or_review")],
            "images_gap_default": [r["slug"] for r in ex if isinstance(r.get("images_default_locale"), dict)
                                   and (r["images_default_locale"].get("icon") in (0, None)
                                        or r["images_default_locale"].get("featureGraphic") in (0, None)
                                        or (isinstance(r["images_default_locale"].get("phoneScreenshots"), int)
                                            and r["images_default_locale"]["phoneScreenshots"] < 2))],
            "subs_zero": [r["slug"] for r in ex if r.get("subs") == 0],
            "otp_zero": [r["slug"] for r in ex if r.get("otp") == 0],
        }, ensure_ascii=False))
    else:
        rows = list(cf.ThreadPoolExecutor(8).map(lambda a: apply_contact(session(), a[0], a[1]), apps))
        for r in rows: print("CONTACT", json.dumps(r, ensure_ascii=False))
        ds_slugs = [x.strip() for x in os.environ.get("DS_SLUGS", "").split(",") if x.strip()]
        by_slug = dict(apps)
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
