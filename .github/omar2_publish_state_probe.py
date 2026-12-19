"""Read-only: what does Play say about the release state of the apps whose store page 404s?"""
import json, os, urllib.error, urllib.parse, urllib.request
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq

PKGS = [p.strip() for p in (os.environ.get("PROBE_PKGS") or "").split(",") if p.strip()]
creds = service_account.Credentials.from_service_account_info(
    json.loads(os.environ["PLAY_SA_JSON"]),
    scopes=["https://www.googleapis.com/auth/androidpublisher"])
creds.refresh(GReq())
H = {"Authorization": "Bearer " + creds.token, "Content-Type": "application/json"}
BASE = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/"


def call(method, url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=H, method=method)
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode()[:200]}
    except Exception as e:
        return 0, {"error": repr(e)[:120]}


for pkg in PKGS:
    base = BASE + urllib.parse.quote(pkg)
    st, edit = call("POST", base + "/edits", {})
    eid = (edit or {}).get("id")
    if st != 200 or not eid:
        print(f"{pkg} edit -> {st} {(edit or {}).get('error','')[:120]}")
        continue
    st2, tr = call("GET", f"{base}/edits/{eid}/tracks")
    rows = []
    for t in ((tr or {}).get("tracks") or []):
        for rel in (t.get("releases") or []):
            rows.append(f"{t.get('track')}:{rel.get('status')}({','.join(map(str, rel.get('versionCodes') or []))})")
    st3, ap = call("GET", base + "/edits/" + eid)
    call("DELETE", f"{base}/edits/{eid}")
    print(f"{pkg} tracks={st2} " + " ".join(rows[:6]))
