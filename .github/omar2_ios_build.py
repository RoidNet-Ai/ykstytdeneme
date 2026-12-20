"""Live iOS version and build number for a few apps, read-only."""
import base64, json, os, time, urllib.error, urllib.request

ASC = "https://api.appstoreconnect.apple.com/v1"
APPS = {
    "com.roidnet.pinkwallpaper": None,
    "com.roidnet.rose.flower.wallpapers": None,
}

def jwt_for(raw, kid):
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
    pem = raw if "BEGIN" in raw else "-----BEGIN PRIVATE KEY-----\n" + raw + "\n-----END PRIVATE KEY-----"
    priv = serialization.load_pem_private_key(pem.encode(), None)
    b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()
    head = b64(json.dumps({"alg": "ES256", "kid": kid, "typ": "JWT"}).encode())
    now = int(time.time())
    body = b64(json.dumps({"iss": "b2ce6a35-e81a-49bf-8d70-71266b8ae739", "iat": now,
                           "exp": now + 600, "aud": "appstoreconnect-v1"}).encode())
    sig = priv.sign((head + "." + body).encode(), ec.ECDSA(hashes.SHA256()))
    r, s = decode_dss_signature(sig)
    return head + "." + body + "." + b64(r.to_bytes(32, "big") + s.to_bytes(32, "big"))

def get(url, tok):
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + tok})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, {}
    except Exception as e:
        return 0, {"error": repr(e)[:80]}

def main():
    tok = jwt_for(os.environ["ASC_KEY_P8"], os.environ.get("ASC_KEY_ID") or "XNCL6YSP92")
    s, d = get(ASC + "/apps?limit=200&fields[apps]=bundleId,name", tok)
    if s != 200:
        print("APPS failed", s); return
    ids = {}
    for a in (d or {}).get("data") or []:
        b = (a.get("attributes") or {}).get("bundleId")
        if b in APPS:
            ids[b] = a["id"]
    for bundle, aid in ids.items():
        st, v = get(ASC + f"/apps/{aid}/appStoreVersions?limit=10&include=build"
                        "&fields[appStoreVersions]=versionString,appStoreState,createdDate"
                        "&fields[builds]=version,uploadedDate,processingState,expired", tok)
        print(f"BUILD {bundle} status={st}", flush=True)
        if st != 200:
            continue
        builds = {b["id"]: (b.get("attributes") or {}) for b in ((v or {}).get("included") or [])}
        for row in (v or {}).get("data") or []:
            at = row.get("attributes") or {}
            rel = ((row.get("relationships") or {}).get("build") or {}).get("data") or {}
            b = builds.get(rel.get("id")) or {}
            print("  version", at.get("versionString"), "state", at.get("appStoreState"),
                  "created", (at.get("createdDate") or "")[:10],
                  "build", b.get("version"), "uploaded", (b.get("uploadedDate") or "")[:10],
                  "processing", b.get("processingState"), flush=True)

if __name__ == "__main__":
    main()
