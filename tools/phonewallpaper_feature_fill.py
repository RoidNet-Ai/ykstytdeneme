#!/usr/bin/env python3
"""phonewallpaper Play feature graphic fill (missing locales only).

Uploads the existing current-identity feature graphic
(assets/phonewallpaper/feature-en.png, already live on en-US) to every
listing locale that has no featureGraphic. Never touches icon,
screenshots, listings text, tracks or releases. Commits the edit, then
read-back in a fresh edit.
"""
import hashlib
import json
import os
import sys

import requests
from google.auth.transport.requests import Request
from google.oauth2 import service_account

PKG = "com.roidnet.phonewallpaper"
FEATURE = "assets/phonewallpaper/feature-en.png"
BASE = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
UP = f"https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/{PKG}"


def token():
    raw = ""
    for name in ("FIREBASE_SA_JSON", "GOOGLE_PLAY_SERVICE_ACCOUNT_JSON"):
        if os.environ.get(name, "").strip():
            raw = os.environ[name]
            print("SA_FROM", name, flush=True)
            break
    if not raw:
        print("MISSING SA secret")
        sys.exit(1)
    creds = service_account.Credentials.from_service_account_info(
        json.loads(raw),
        scopes=["https://www.googleapis.com/auth/androidpublisher"])
    creds.refresh(Request())
    return creds.token


H = {"Authorization": f"Bearer {token()}"}


def call(method, url, **kw):
    r = requests.request(method, url, headers=H, timeout=300, **kw)
    print(method, url.split(PKG)[-1], r.status_code, flush=True)
    if r.status_code >= 400:
        print(r.text[:1500], flush=True)
    return r


def images(edit, lang, typ):
    r = call("GET", f"{BASE}/edits/{edit}/listings/{lang}/{typ}")
    return r.json().get("images", []) if r.status_code < 400 else []


def counts(edit, label):
    listings = call("GET", f"{BASE}/edits/{edit}/listings").json().get("listings", [])
    locales = [l.get("language") for l in listings]
    print(label, "LOCALES", len(locales), locales, flush=True)
    result = {}
    for lang in locales:
        result[lang] = {t: len(images(edit, lang, t))
                        for t in ("icon", "featureGraphic", "phoneScreenshots")}
        print(label, lang, result[lang], flush=True)
    return locales, result


def main():
    data = open(FEATURE, "rb").read()
    print("FEATURE_FILE", FEATURE, len(data),
          hashlib.sha256(data).hexdigest(), flush=True)
    r = call("POST", f"{BASE}/edits", json={})
    assert r.status_code < 400
    edit = r.json()["id"]
    print("EDIT", edit, flush=True)
    locales, before = counts(edit, "BEFORE")
    missing = [l for l in locales if before[l]["featureGraphic"] == 0]
    print("MISSING_FEATURE", missing, flush=True)
    if not missing:
        print("NOTHING_TO_DO")
        return
    for lang in missing:
        r = requests.post(
            f"{UP}/edits/{edit}/listings/{lang}/featureGraphic"
            "?uploadType=media",
            headers={**H, "Content-Type": "image/png"},
            data=data, timeout=300)
        print("UPLOAD", lang, r.status_code, r.text[:400], flush=True)
        if r.status_code >= 400:
            print("ABORT no commit")
            sys.exit(1)
    r = call("POST", f"{BASE}/edits/{edit}:validate", json={})
    if r.status_code >= 400:
        print("VALIDATE_FAILED no commit")
        sys.exit(1)
    r = call("POST", f"{BASE}/edits/{edit}:commit", json={})
    if r.status_code >= 400:
        print("COMMIT_FAILED")
        sys.exit(1)
    print("COMMITTED", flush=True)
    # Independent read-back in a fresh edit (not committed).
    r = call("POST", f"{BASE}/edits", json={})
    assert r.status_code < 400
    edit2 = r.json()["id"]
    locales2, after = counts(edit2, "AFTER")
    still = [l for l in locales2 if after[l]["featureGraphic"] == 0]
    print("STILL_MISSING", still, flush=True)
    changed_shots = [l for l in locales2
                     if after[l]["phoneScreenshots"] != before[l]["phoneScreenshots"]
                     or after[l]["icon"] != before[l]["icon"]]
    print("ICON_OR_SHOTS_CHANGED", changed_shots, flush=True)
    if still or changed_shots:
        sys.exit(1)
    print("FEATURE_FILL_OK", len(locales2), "locales all have featureGraphic")


if __name__ == "__main__":
    main()
