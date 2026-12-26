#!/usr/bin/env python3
"""pmpprep Play: upload AAB code 6 from GitHub release, production release
with notes in every listing locale, commit sent for review, read back."""
import json, os, sys, hashlib
import requests
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq

PKG = "com.roidnet.pmpprep"; CODE = "6"; TAG = "v1.3.1-6"
MODE = os.environ.get("MODE", "state")
raw = os.environ.get("PLAY_SA_JSON") or ""
assert raw, "Play service account secret empty"
creds = service_account.Credentials.from_service_account_info(
    json.loads(raw), scopes=["https://www.googleapis.com/auth/androidpublisher"])
creds.refresh(GReq())
H = {"Authorization": "Bearer " + creds.token}
API = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/" + PKG
UP = "https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/" + PKG

def call(method, url, body=None, rawdata=None, ctype="application/json"):
    headers = dict(H); headers["Content-Type"] = ctype
    data = rawdata if rawdata is not None else (json.dumps(body).encode() if body is not None else None)
    r = requests.request(method, url, headers=headers, data=data, timeout=600)
    try: d = r.json() if r.content else {}
    except Exception: d = {"raw": r.text[:800]}
    if r.status_code == 429:
        print("429 RATE LIMIT HARD STOP"); sys.exit(3)
    return r.status_code, d

def new_edit():
    st, e = call("POST", API + "/edits", {}); assert st == 200, e; return e["id"]

def show(eid, tag):
    st, lst = call("GET", f"{API}/edits/{eid}/listings")
    langs = [i.get("language") for i in lst.get("listings") or []]
    print(tag, "LISTING_LANGS", langs, flush=True)
    for i in lst.get("listings") or []:
        print(tag, "LISTING", i.get("language"), repr(i.get("title")), flush=True)
    st, tr = call("GET", f"{API}/edits/{eid}/tracks")
    for t in tr.get("tracks") or []:
        for rel in t.get("releases") or []:
            print(tag, "TRACK", t.get("track"), rel.get("status"), rel.get("versionCodes"),
                  "notes", [(n.get("language"), len(n.get("text") or "")) for n in rel.get("releaseNotes") or []],
                  flush=True)
    st, det = call("GET", f"{API}/edits/{eid}/details")
    print(tag, "DETAILS", st, json.dumps(det)[:500], flush=True)
    return langs

eid = new_edit(); langs = show(eid, "BEFORE")
if MODE == "state":
    call("DELETE", f"{API}/edits/{eid}"); print("RESULT state only"); sys.exit(0)

# download AAB from the pmpprep GitHub release (public repo)
gh = {"Accept": "application/vnd.github+json"}
if os.environ.get("GITHUB_TOKEN"): gh["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
r = requests.get(f"https://api.github.com/repos/RoidNet-Ai/pmpprep/releases/tags/{TAG}", headers=gh, timeout=60)
print("GH_RELEASE", r.status_code, flush=True); assert r.status_code == 200, r.text[:400]
assets = [a for a in r.json().get("assets", []) if a["name"].endswith(".aab")]
assert assets, [a["name"] for a in r.json().get("assets", [])]
a = assets[0]; print("AAB_ASSET", a["name"], a["size"], flush=True)
gh2 = dict(gh); gh2["Accept"] = "application/octet-stream"
r = requests.get(a["url"], headers=gh2, timeout=600)
assert r.status_code == 200, r.status_code
data = r.content
print("AAB_BYTES", len(data), hashlib.sha256(data).hexdigest()[:16], flush=True)

st, bundle = call("POST", f"{UP}/edits/{eid}/bundles?uploadType=media",
                  rawdata=data, ctype="application/octet-stream")
print("UPLOAD_BUNDLE", st, bundle.get("versionCode"), flush=True)
if st >= 400 and "already" not in json.dumps(bundle).lower():
    print(json.dumps(bundle)[:1000]); sys.exit(1)

NOTES = {
 "en-US": "✨ Clearer study screens, a real tablet layout, and smoother practice sessions with instant explanations.",
 "ar-SA": "✨ شاشات دراسة أوضح، وتخطيط حقيقي للأجهزة اللوحية، وجلسات تدريب أسهل مع شرح فوري.",
 "es-MX": "✨ Pantallas de estudio más claras, diseño real para tableta y práctica más fluida con explicaciones al instante.",
}
notes = [{"language": l, "text": NOTES.get(l, NOTES["en-US"])} for l in langs]
st, tr = call("PUT", f"{API}/edits/{eid}/tracks/production",
              {"track": "production", "releases": [{
                  "name": "1.3.1", "versionCodes": [CODE], "status": "completed",
                  "releaseNotes": notes}]})
print("TRACK_PRODUCTION", st, json.dumps(tr)[:600], flush=True); assert st < 400, tr
st, d = call("POST", f"{API}/edits/{eid}:validate", {})
print("VALIDATE", st, d if st != 200 else "", flush=True); assert st == 200, d
st, d = call("POST", f"{API}/edits/{eid}:commit?changesNotSentForReview=false", {})
print("COMMIT_SEND", st, json.dumps(d)[:600], flush=True)
if st == 400 and "must not be set" in json.dumps(d):
    st, d = call("POST", f"{API}/edits/{eid}:commit", {})
    print("COMMIT_PLAIN", st, json.dumps(d)[:600], flush=True)
assert st == 200, d
eid2 = new_edit(); show(eid2, "AFTER")
for loc in langs:
    for typ in ("phoneScreenshots","sevenInchScreenshots","tenInchScreenshots","featureGraphic","icon"):
        st, d = call("GET", f"{API}/edits/{eid2}/listings/{loc}/{typ}")
        print("AFTER_IMAGES", loc, typ, st, len(d.get("images") or []), flush=True)
call("DELETE", f"{API}/edits/{eid2}")
print("RESULT play production sent, code", CODE)
