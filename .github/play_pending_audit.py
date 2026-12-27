#!/usr/bin/env python3
"""Read-only: classify production state for every worked app.
No commit ever; edit deleted after read."""
import json, os, sys
import concurrent.futures as cf
from pathlib import Path
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
EXCLUDE = {"ttccoatings", "wassel.delivery.order", "wassel.delivery.order.admin"}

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
        except Exception: d = {"raw": r.text[:200]}
        if r.status_code == 429:
            print("HARD STOP 429", flush=True); os._exit(2)
        return r.status_code, d
    except Exception as e:
        return 0, {"error": type(e).__name__}

def one(args):
    slug, pkg = args
    s = session()
    out = {"slug": slug, "package": pkg}
    st, ed = req(s, "POST", f"{PB}/{pkg}/edits", {})
    if st >= 400 or "id" not in ed:
        out.update(exists=False, status=st); return out
    eid = ed["id"]; out["exists"] = True
    st, tr = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/tracks")
    tracks = {}
    for t in tr.get("tracks", []) if isinstance(tr, dict) else []:
        tracks[t.get("track")] = [
            {"status": r.get("status"), "name": r.get("name"),
             "versionCodes": r.get("versionCodes") or []}
            for r in t.get("releases", [])]
    out["tracks"] = tracks
    prod = tracks.get("production", [])
    statuses = [r["status"] for r in prod]
    out["prod_statuses"] = statuses
    if not prod:
        out["class"] = "no_production_release"
    elif statuses == ["draft"]:
        out["class"] = "first_release_draft_or_unpublished"
    elif "draft" in statuses:
        out["class"] = "published_plus_draft_update"
    elif set(statuses) <= {"completed", "inProgress", "halted"}:
        out["class"] = "published_no_draft_release"
    else:
        out["class"] = "other"
    st, li = req(s, "GET", f"{PB}/{pkg}/edits/{eid}/listings")
    titles = {}
    for l in li.get("listings", []) if isinstance(li, dict) else []:
        titles[l.get("language")] = l.get("title")
    out["titles"] = titles
    req(s, "DELETE", f"{PB}/{pkg}/edits/{eid}")
    return out

def main():
    data = json.loads(Path(".github/factory_apps.json").read_text())
    apps = [(s, p) for s, p in data.get("apps", [])
            if p.startswith("com.roidnet.") and s not in EXCLUDE]
    print("apps", len(apps), flush=True)
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        results = list(ex.map(one, apps))
    from collections import Counter
    print("CLASSES", Counter(r["class"] if r.get("exists") else "no_record"
                             for r in results), flush=True)
    for r in sorted(results, key=lambda x: (x.get("class", ""), x["slug"])):
        if r.get("exists"):
            print("ROW", json.dumps(r, ensure_ascii=False), flush=True)
        else:
            print("NORECORD", r["slug"], r["package"], r.get("status"), flush=True)

if __name__ == "__main__":
    main()
