#!/usr/bin/env python3
"""Scoped read-only Play verify for worked apps (Group round 2026-12-21).
Guard: slug in .github/factory_apps.json AND package com.roidnet.*.
Reads tracks (full releases), country availability, details via an edit
that is deleted uncommitted. Also records public store page HTTP status
(US/TR) to check 404 reports. Never commits, submits or publishes.
Secrets from CI env only, never printed. Hard stop on 429.
"""
import json, os, sys, urllib.error, urllib.request
from pathlib import Path
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"

def session():
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession
    info = json.loads(os.environ["PLAY_SA_JSON"])
    creds = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/androidpublisher"])
    return AuthorizedSession(creds)

def req(s, method, url, body=None):
    r = s.request(method, url, json=body, timeout=60)
    if r.status_code == 429:
        print("HARD STOP 429 Play"); sys.exit(2)
    try: d = r.json() if r.text else {}
    except Exception: d = {"raw": r.text[:300]}
    return r.status_code, d

def page_status(pkg, gl):
    url = f"https://play.google.com/store/apps/details?id={pkg}&gl={gl}&hl=en"
    r = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return resp.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:
        return type(e).__name__

def main():
    slugs = [x.strip() for x in os.environ.get("SLUGS", "").split(",") if x.strip()]
    data = json.loads(Path(".github/factory_apps.json").read_text())
    worked = {s: p for s, p in data.get("apps", []) if p.startswith("com.roidnet.")}
    unknown = [s for s in slugs if s not in worked]
    if unknown:
        print(f"unknown/non-worked slugs refused: {unknown}"); return 1
    s = session()
    for slug in slugs:
        pkg = worked[slug]
        out = {"slug": slug, "package": pkg}
        st, ed = req(s, "POST", f"{PB}/{pkg}/edits", {})
        out["edit_status"] = st
        if st >= 400 or "id" not in ed:
            out["error"] = str(ed)[:200]
            print("ROW", json.dumps(out)); continue
        eid = ed["id"]
        st, tr = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/tracks")
        out["tracks_status"] = st
        out["tracks"] = {}
        for t in tr.get("tracks", []) if isinstance(tr, dict) else []:
            out["tracks"][t.get("track")] = [
                {"name": r.get("name"), "status": r.get("status"),
                 "versionCodes": r.get("versionCodes"),
                 "userFraction": r.get("userFraction")}
                for r in t.get("releases", [])]
        st, ca = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/countryAvailability/production")
        out["country_status"] = st
        if st < 400 and isinstance(ca, dict):
            countries = ca.get("countries", [])
            out["countries_count"] = len(countries)
            out["rest_of_world"] = ca.get("restOfWorld")
            codes = [c.get("countryCode") for c in countries]
            out["has"] = {c: (c in codes) for c in ("US", "TR", "SA", "EG", "GB", "DE")}
            out["countries_sample"] = codes[:10]
        else:
            out["country_error"] = str(ca)[:200]
        st, det = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/details")
        out["default_language"] = det.get("defaultLanguage") if isinstance(det, dict) else None
        req(s, "DELETE", f"{PB}/{pkg}/edits/{eid}")
        out["page_us"] = page_status(pkg, "US")
        out["page_tr"] = page_status(pkg, "TR")
        print("ROW", json.dumps(out, ensure_ascii=False), flush=True)
    print("RESULT done")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
