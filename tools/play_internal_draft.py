#!/usr/bin/env python3
"""Upload an AAB to Play internal track as DRAFT only (never publish/review).
Guard: six exam apps only, for first-bundle BILLING permission so
one-time lifetime products can be created. Secrets from CI env, never printed.
"""
import base64, json, os, sys, time, urllib.error, urllib.parse, urllib.request

PKG = sys.argv[1]; AAB = sys.argv[2]; CODE = sys.argv[3]
assert PKG in {"com.roidnet."+a for a in ("asvabprep","ielts","nclexrn","realestateprep","satprep","pmpprep")}, PKG

def b64url(d): return base64.urlsafe_b64encode(d).rstrip(b"=").decode()

def token():
    raw = os.environ.get("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON") or os.environ.get("FIREBASE_SA_JSON") or ""
    sa = json.loads(raw); now = int(time.time())
    header = b64url(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    claim = b64url(json.dumps({"iss": sa["client_email"],
        "scope": "https://www.googleapis.com/auth/androidpublisher",
        "aud": "https://oauth2.googleapis.com/token", "iat": now, "exp": now + 3600}).encode())
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    key = serialization.load_pem_private_key(sa["private_key"].encode(), password=None)
    sig = key.sign(f"{header}.{claim}".encode(), padding.PKCS1v15(), hashes.SHA256())
    body = urllib.parse.urlencode({"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
        "assertion": f"{header}.{claim}.{b64url(sig)}"}).encode()
    req = urllib.request.Request("https://oauth2.googleapis.com/token", data=body, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())["access_token"]

TOK = token()
BASE = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
UP = f"https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/{PKG}"

def call(method, url, body=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(url, data=data, method=method,
        headers={"Authorization": f"Bearer {TOK}", "Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            p = r.read().decode(); return r.status, json.loads(p or "{}")
    except urllib.error.HTTPError as e:
        p = e.read().decode(errors="replace")
        if e.code == 429:
            print("429 RATE LIMIT HARD STOP"); raise SystemExit(3)
        try: return e.code, json.loads(p or "{}")
        except json.JSONDecodeError: return e.code, {"raw": p[:800]}

if AAB.startswith("edit:"):
    eid = AAB[5:]; print("EXISTING_EDIT", eid)
    st, res = call("POST", f"{BASE}/edits/{eid}:commit", {})
    print("COMMIT_PLAIN_INTERNAL", st, json.dumps(res)[:500])
    if st >= 400: sys.exit(1)
    st, edit = call("POST", f"{BASE}/edits", {}); eid = edit["id"]
    st, tracks = call("GET", f"{BASE}/edits/{eid}/tracks")
    for tr in tracks.get("tracks", []):
        for rel in tr.get("releases", []):
            print("AFTER_TRACK", tr.get("track"), rel.get("status"), rel.get("versionCodes"))
    call("DELETE", f"{BASE}/edits/{eid}")
    print("RESULT existing internal draft edit committed")
    sys.exit(0)
st, edit = call("POST", f"{BASE}/edits", {})
print("EDIT", st, edit.get("id")); eid = edit["id"]
st, tracks = call("GET", f"{BASE}/edits/{eid}/tracks")
for tr in tracks.get("tracks", []):
    for rel in tr.get("releases", []):
        print("BEFORE_TRACK", tr.get("track"), rel.get("status"), rel.get("versionCodes"))
        if CODE in [str(c) for c in rel.get("versionCodes", [])]:
            print("ALREADY_UPLOADED", CODE, tr.get("track"), rel.get("status"))
            call("DELETE", f"{BASE}/edits/{eid}"); sys.exit(0)
data = open(AAB, "rb").read()
print("AAB_BYTES", len(data))
st, bundle = call("POST", f"{UP}/edits/{eid}/bundles?uploadType=media",
                  raw=data, ctype="application/octet-stream")
print("UPLOAD_BUNDLE", st, bundle.get("versionCode"), bundle.get("sha256", "")[:16])
if st >= 400:
    print(json.dumps(bundle)[:1000]); sys.exit(1)
st, tr = call("PUT", f"{BASE}/edits/{eid}/tracks/internal",
    {"track": "internal", "releases": [{"versionCodes": [CODE], "status": "draft"}]})
print("TRACK_INTERNAL_DRAFT", st, json.dumps(tr)[:500])
if st >= 400: sys.exit(1)
st, res = call("POST", f"{BASE}/edits/{eid}:commit?changesNotSentForReview=true", {})
print("COMMIT_NOT_SENT_FOR_REVIEW", st, json.dumps(res)[:500])
if st == 400 and "must not be set" in json.dumps(res):
    # Internal testing is not reviewed; Play sends such changes automatically.
    st, res = call("POST", f"{BASE}/edits/{eid}:commit", {})
    print("COMMIT_PLAIN_INTERNAL", st, json.dumps(res)[:500])
if st >= 400: sys.exit(1)
st, edit = call("POST", f"{BASE}/edits", {}); eid = edit["id"]
st, tracks = call("GET", f"{BASE}/edits/{eid}/tracks")
for tr in tracks.get("tracks", []):
    for rel in tr.get("releases", []):
        print("AFTER_TRACK", tr.get("track"), rel.get("status"), rel.get("versionCodes"))
call("DELETE", f"{BASE}/edits/{eid}")
print("RESULT internal draft uploaded, not sent for review")
