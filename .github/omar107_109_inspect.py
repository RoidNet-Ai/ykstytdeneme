#!/usr/bin/env python3
"""Read-only live Play listing inspect for omar2-audit #107/#109 SEO length fix.
Prints full current descriptions so expansion is based on live text. 429 = hard stop."""
import json, os, sys
PKGS = ["com.roidnet.azkarAlsabah",
        "com.roidnet.ai.math.solver.tutor.camera.exercise"]
from google.oauth2 import service_account
from google.auth.transport.requests import AuthorizedSession
info = json.loads(os.environ["PLAY_SA_JSON"])
creds = service_account.Credentials.from_service_account_info(
    info, scopes=["https://www.googleapis.com/auth/androidpublisher"])
s = AuthorizedSession(creds)
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
def req(m, url, body=None):
    r = s.request(m, url, json=body, timeout=60)
    if r.status_code == 429:
        print("HARD STOP play 429", flush=True); sys.exit(2)
    try: d = r.json() if r.text else {}
    except Exception: d = {"raw": r.text[:300]}
    return r.status_code, d
for pkg in PKGS:
    assert pkg.startswith("com.roidnet.")
    st, ed = req("POST", f"{PB}/{pkg}/edits", {})
    print("PKG", pkg, "edit", st, flush=True)
    assert st == 200, ed
    eid = ed["id"]
    st, det = req("GET", f"{PB}/{pkg}/edits/{eid}/details")
    print("DETAILS", pkg, st, det.get("contactEmail"), det.get("contactWebsite"),
          det.get("defaultLanguage"), flush=True)
    st, li = req("GET", f"{PB}/{pkg}/edits/{eid}/listings")
    assert st == 200, li
    for x in li.get("listings") or []:
        full = x.get("fullDescription") or ""
        print(f"LISTING {pkg} {x['language']} title={x.get('title')!r} "
              f"short_len={len(x.get('shortDescription') or '')} full_len={len(full)}", flush=True)
        print(f"---- live text {pkg} {x['language']} ----", flush=True)
        print(full, flush=True)
        print(f"---- end live text {pkg} {x['language']} ----", flush=True)
    req("DELETE", f"{PB}/{pkg}/edits/{eid}")
print("INSPECT_DONE", flush=True)
