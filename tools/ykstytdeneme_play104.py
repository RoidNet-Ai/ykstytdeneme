#!/usr/bin/env python3
"""ykstytdeneme Play 1.0.4 (code 20) production send.
Guarded to com.roidnet.ykstytdeneme only. Modes: audit | send | readback.
Send: upload AAB from AAB_PATH (skip if code 20 already uploaded), production
release completed with notes in every listing locale, contact details,
Data Safety CSV re-post when present, validate, commit
changesNotSentForReview=false, independent read-back."""
import csv, glob, io, json, os, sys
import requests
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq

PKG = "com.roidnet.ykstytdeneme"
CODE = "20"
MODE = os.environ.get("MODE", "audit")
assert MODE in ("audit", "send", "readback"), MODE
raw = os.environ.get("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON") or os.environ.get("FIREBASE_SA_JSON") or ""
assert raw, "Play service account secret empty"
creds = service_account.Credentials.from_service_account_info(
    json.loads(raw), scopes=["https://www.googleapis.com/auth/androidpublisher"])
creds.refresh(GReq())
H = {"Authorization": "Bearer " + creds.token}
API = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/" + PKG
UP = "https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/" + PKG

def call(method, url, body=None, data=None, ctype="application/json", timeout=600):
    h = dict(H); h["Content-Type"] = ctype
    r = requests.request(method, url, headers=h,
                         data=data if data is not None else
                         (json.dumps(body).encode() if body is not None else None),
                         timeout=timeout)
    try:
        d = r.json() if r.content else {}
    except Exception:
        d = {"raw": r.text[:800]}
    if r.status_code == 429:
        print("429 RATE LIMIT HARD STOP", flush=True); sys.exit(3)
    return r.status_code, d

def new_edit():
    st, e = call("POST", API + "/edits", {}); assert st == 200, (st, e); return e["id"]

def state(eid, tag):
    st, lst = call("GET", f"{API}/edits/{eid}/listings")
    listings = lst.get("listings") or []
    langs = [l.get("language") for l in listings]
    print(tag, "LISTINGS", st, langs, flush=True)
    for l in listings:
        print(tag, "LISTING", l.get("language"), repr(l.get("title")),
              "short_len", len(l.get("shortDescription") or ""),
              "full_len", len(l.get("fullDescription") or ""), flush=True)
    st, det = call("GET", f"{API}/edits/{eid}/details")
    print(tag, "DETAILS", st, json.dumps(det, ensure_ascii=False)[:600], flush=True)
    st, b = call("GET", f"{API}/edits/{eid}/bundles")
    codes = sorted(x.get("versionCode") for x in b.get("bundles") or [])
    print(tag, "BUNDLES", st, codes, flush=True)
    st, tr = call("GET", f"{API}/edits/{eid}/tracks")
    tracks = {}
    for t in tr.get("tracks") or []:
        tracks[t.get("track")] = t.get("releases") or []
        for rel in t.get("releases") or []:
            print(tag, "TRACK", t.get("track"), "name", rel.get("name"),
                  "status", rel.get("status"), "codes", rel.get("versionCodes"),
                  "notes", [(n.get("language"), len(n.get("text") or ""))
                            for n in rel.get("releaseNotes") or []], flush=True)
            for n in rel.get("releaseNotes") or []:
                print(tag, "NOTE_TEXT", t.get("track"), n.get("language"),
                      repr(n.get("text")), flush=True)
    images = {}
    for loc in langs:
        images[loc] = {}
        for typ in ("icon", "featureGraphic", "phoneScreenshots"):
            st, d = call("GET", f"{API}/edits/{eid}/listings/{loc}/{typ}")
            images[loc][typ] = len(d.get("images") or []) if st < 400 else f"err{st}"
    print(tag, "IMAGES", json.dumps(images), flush=True)
    return langs, listings, det, codes, tracks, images

NOTES = {}
for loc, folder in (("en-US", "en-US"), ("ar", "ar"), ("tr-TR", "tr-TR")):
    p = f"fastlane/metadata/android/{folder}/changelogs/default.txt"
    if os.path.exists(p):
        NOTES[loc] = open(p, encoding="utf-8").read().strip()
assert NOTES.get("en-US"), NOTES
for k, v in NOTES.items():
    assert len(v) <= 500, (k, len(v))

eid = new_edit()
langs, listings, det, codes, tracks, images = state(eid, "BEFORE")
if MODE in ("audit", "readback"):
    call("DELETE", f"{API}/edits/{eid}")
    prod = tracks.get("production") or []
    print("RESULT", MODE, "production",
          [(r.get("name"), r.get("status"), r.get("versionCodes")) for r in prod],
          flush=True)
    sys.exit(0)

assert langs, "no listings"
for loc in langs:
    im = images[loc]
    assert im["icon"] >= 1 and im["featureGraphic"] >= 1 and im["phoneScreenshots"] >= 1, (loc, im)
    print("IMAGE_GATE_OK", loc, im, flush=True)

if int(CODE) not in codes:
    aab = os.environ.get("AAB_PATH") or (sorted(glob.glob("aab/*.aab")) or [""])[0]
    assert aab and os.path.exists(aab), f"AAB missing {aab}"
    data = open(aab, "rb").read()
    print("AAB", aab, len(data), flush=True)
    st, d = call("POST", f"{UP}/edits/{eid}/bundles?uploadType=media",
                 data=data, ctype="application/octet-stream")
    print("UPLOAD_BUNDLE", st, json.dumps(d)[:800], flush=True)
    assert st < 400, (st, d)
    assert str(d.get("versionCode")) == CODE, d
else:
    print("BUNDLE_EXISTS", CODE, flush=True)

csv_path = "dash/apps/data-safety/ykstytdeneme.csv"
if os.path.exists(csv_path):
    csv_text = open(csv_path, encoding="utf-8").read()
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    selected = {r["Response ID (machine readable)"] for r in rows
                if r["Question ID (machine readable)"].startswith("PSL_DATA_TYPES")
                and (r["Response value"] or "").strip() == "true"
                and r["Response ID (machine readable)"]}
    blank = [t for t in sorted(selected)
             if not [r for r in rows
                     if r["Question ID (machine readable)"] ==
                     f"PSL_DATA_USAGE_RESPONSES:{t}:PSL_DATA_USAGE_EPHEMERAL"
                     and (r["Response value"] or "").strip()]]
    print("DATA_SAFETY selected", sorted(selected), "blank_ephemeral", blank, flush=True)
    assert not blank, blank
    st, d = call("POST", API + "/dataSafety", {"safetyLabels": csv_text})
    print("DATA_SAFETY_POST", st, json.dumps(d)[:400], flush=True)
    assert st in (200, 204), (st, d)
else:
    print("DATA_SAFETY_CSV_ABSENT skip", flush=True)

st, d = call("PATCH", f"{API}/edits/{eid}/details",
             {"contactEmail": "info@roidnet.com",
              "contactWebsite": "https://roidnet.com",
              "contactPhone": "+905510185488",
              "defaultLanguage": det.get("defaultLanguage") or "en-US"})
print("DETAILS_PATCH", st, json.dumps(d)[:400], flush=True); assert st < 400, (st, d)

notes = [{"language": l, "text": NOTES.get(l, NOTES["en-US"])} for l in langs]
body = {"track": "production", "releases": [{
    "name": f"1.0.4 ({CODE})", "versionCodes": [CODE],
    "status": "completed", "releaseNotes": notes}]}
st, d = call("PUT", f"{API}/edits/{eid}/tracks/production", body)
print("TRACK_PUT_PRODUCTION", st, json.dumps(d, ensure_ascii=False)[:1000], flush=True)
assert st < 400, (st, d)
st, d = call("POST", f"{API}/edits/{eid}:validate", {})
print("VALIDATE", st, json.dumps(d)[:1000], flush=True); assert st == 200, (st, d)
st, d = call("POST", f"{API}/edits/{eid}:commit?changesNotSentForReview=false", {})
print("COMMIT_changesNotSentForReview=false", st, json.dumps(d)[:1000], flush=True)
if st == 400 and "must not be set" in json.dumps(d).lower():
    st, d = call("POST", f"{API}/edits/{eid}:commit", {})
    print("COMMIT_PLAIN_auto_send", st, json.dumps(d)[:1000], flush=True)
assert st == 200, (st, d)

eid2 = new_edit()
langs2, _, det2, codes2, tracks2, images2 = state(eid2, "AFTER")
call("DELETE", f"{API}/edits/{eid2}")
prod = tracks2.get("production") or []
ok = [r for r in prod if CODE in [str(c) for c in r.get("versionCodes") or []]]
assert ok, prod
note_langs = {n.get("language") for r in ok for n in r.get("releaseNotes") or []}
print("RESULT send production", [(r.get("name"), r.get("status"),
      r.get("versionCodes")) for r in prod], "note_langs", sorted(note_langs),
      "langs", langs2, flush=True)
assert note_langs >= set(langs2), (note_langs, langs2)
print("PLAY_SEND_OK 1.0.4 code", CODE, flush=True)
