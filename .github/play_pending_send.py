#!/usr/bin/env python3
"""Probe/send pending Play changes: empty edit commit changesNotSentForReview=false.
SLUGS env: comma list, or ALL_OLD for published apps excluding first-release 16.
Reports commit status per app; a success on an app with pending changes sends them."""
import json, os
import concurrent.futures as cf
from pathlib import Path
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
EXCLUDE = {"ttccoatings", "wassel.delivery.order", "wassel.delivery.order.admin", "secretcodes.deviceinfo", "agecalculatorbydob", "currency.syria.usd"}
FIRST16 = set("freelancecontracts anxietytoolkit asvabprep collage.arabic ielts migrainediary mileagetracker nclexrn pelvicfloortrainer pmpprep realestateprep satprep sleepresetcoach smallbusinessdeductions toddlerspeech visualschedule".split())

def session():
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession
    info = json.loads(os.environ["PLAY_SA_JSON"])
    creds = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/androidpublisher"])
    return AuthorizedSession(creds)

def req(s, method, url, body=None, params=None):
    try:
        r = s.request(method, url, json=body, params=params, timeout=60)
        try: d = r.json() if r.text else {}
        except Exception: d = {"raw": r.text[:300]}
        if r.status_code == 429:
            print("HARD STOP 429", flush=True); os._exit(2)
        return r.status_code, d
    except Exception as e:
        return 0, {"error": type(e).__name__}

def one(args):
    slug, pkg = args
    s = session()
    st, ed = req(s, "POST", f"{PB}/{pkg}/edits", {})
    if st >= 400 or "id" not in ed:
        return {"slug": slug, "package": pkg, "edit_status": st}
    eid = ed["id"]
    st, tr = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/tracks")
    prod = []
    for t in tr.get("tracks", []) if isinstance(tr, dict) else []:
        if t.get("track") == "production":
            prod = [{"status": r.get("status"), "name": r.get("name"),
                     "versionCodes": r.get("versionCodes") or []}
                    for r in t.get("releases", [])]
    st, resp = req(s, "POST", f"{PB}/{pkg}/edits/{eid}:commit", {},
                   params={"changesNotSentForReview": "false"})
    err = ""
    if isinstance(resp, dict):
        err = str(resp.get("error", {}).get("message", ""))[:240] if resp.get("error") else ""
    return {"slug": slug, "package": pkg, "production": prod,
            "commit_status": st, "error": err}

def main():
    data = json.loads(Path(".github/factory_apps.json").read_text())
    apps = [(s, p) for s, p in data.get("apps", [])
            if p.startswith("com.roidnet.") and s not in EXCLUDE]
    want = os.environ.get("SLUGS", "").strip()
    if want and want != "ALL_OLD":
        sel = set(want.split(","))
        apps = [a for a in apps if a[0] in sel]
    else:
        apps = [a for a in apps if a[0] not in FIRST16]
    print("probing", len(apps), flush=True)
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(one, apps))
    for r in sorted(results, key=lambda x: x["slug"]):
        print("ROW", json.dumps(r, ensure_ascii=False), flush=True)
    ok = [r["slug"] for r in results if r.get("commit_status") == 200]
    print("COMMIT200", len(ok), ok, flush=True)

if __name__ == "__main__":
    main()
