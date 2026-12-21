"""Upload approved jawame.al.Duaa store images (7 frames, Muhammad decision 2026-12-21) to Google Play."""
import json, os, sys, hashlib, urllib.error, urllib.parse, urllib.request
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq
pkg = sys.argv[1]
assert pkg == "com.roidnet.jawame.al.Duaa", "guard: wrong package"
creds = service_account.Credentials.from_service_account_info(
    json.loads(os.environ["PLAY_SA_JSON"]),
    scopes=["https://www.googleapis.com/auth/androidpublisher"])
creds.refresh(GReq())
H = {"Authorization": "Bearer " + creds.token}
API = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/" + urllib.parse.quote(pkg)
UP = "https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/" + urllib.parse.quote(pkg)
def call(method, url, body=None, raw=None, ctype="application/json"):
    headers = dict(H); headers["Content-Type"] = ctype
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    r = urllib.request.Request(url, method=method, headers=headers, data=data)
    try:
        with urllib.request.urlopen(r, timeout=120) as resp:
            txt = resp.read().decode()
            return resp.status, json.loads(txt or "{}")
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode("utf-8","replace")[:800]}
SETS = [
    ("ar", "phoneScreenshots", "jawame-images/phone/ar"),
    ("en-US", "phoneScreenshots", "jawame-images/phone/en"),
    ("ar", "sevenInchScreenshots", "jawame-images/tablet-7/ar"),
    ("en-US", "sevenInchScreenshots", "jawame-images/tablet-7/en"),
    ("ar", "tenInchScreenshots", "jawame-images/tablet-10/ar"),
    ("en-US", "tenInchScreenshots", "jawame-images/tablet-10/en"),
    ("ar", "featureGraphic", "jawame-images/feature-graphic/ar.png"),
    ("en-US", "featureGraphic", "jawame-images/feature-graphic/en.png"),
]
def files_for(path):
    if os.path.isdir(path):
        return [os.path.join(path, f) for f in sorted(os.listdir(path)) if f.endswith(".png")]
    return [path]
for lang, typ, path in SETS:
    fs = files_for(path)
    expect = 1 if typ == "featureGraphic" else 7
    assert len(fs) == expect, (lang, typ, len(fs))
    for f in fs:
        print("LOCAL", lang, typ, f, os.path.getsize(f), hashlib.sha256(open(f,'rb').read()).hexdigest()[:16])
st, edit = call("POST", API + "/edits", {})
print("EDIT", st); assert st == 200, edit
eid = edit["id"]
st, lst = call("GET", f"{API}/edits/{eid}/listings")
langs = [i.get("language") for i in lst.get("listings") or []]
print("LISTING_LANGS", langs)
assert "ar" in langs and "en-US" in langs, langs
for lang, typ, path in SETS:
    st, d = call("DELETE", f"{API}/edits/{eid}/listings/{lang}/{typ}")
    print("DELETE_OLD", lang, typ, st)
    for f in files_for(path):
        data = open(f, "rb").read()
        st, d = call("POST", f"{UP}/edits/{eid}/listings/{lang}/{typ}", raw=data, ctype="image/png")
        img = (d.get("image") or {})
        print("UPLOAD", lang, typ, os.path.basename(f), st, img.get("id"), (img.get("sha256") or "")[:16], d if st != 200 else "")
        assert st == 200, d
st, d = call("POST", f"{API}/edits/{eid}:validate", {})
print("VALIDATE", st, d if st != 200 else ""); assert st == 200, d
st, d = call("POST", f"{API}/edits/{eid}:commit?changesNotSentForReview=false", {})
print("COMMIT_SEND_FOR_REVIEW", st, d if st != 200 else d.get("id")); assert st == 200, d
st, edit2 = call("POST", API + "/edits", {}); assert st == 200, edit2
eid2 = edit2["id"]
ok = True
for lang, typ, path in SETS:
    st, d = call("GET", f"{API}/edits/{eid2}/listings/{lang}/{typ}")
    imgs = d.get("images") or []
    expect = 1 if typ == "featureGraphic" else 7
    print("READBACK", lang, typ, st, "count", len(imgs), [ (i.get("sha256") or "")[:12] for i in imgs])
    if len(imgs) != expect: ok = False
st, _ = call("DELETE", f"{API}/edits/{eid2}")
print("READBACK_EDIT_DELETED", st)
print("RESULT", "OK" if ok else "COUNT_MISMATCH")
assert ok
