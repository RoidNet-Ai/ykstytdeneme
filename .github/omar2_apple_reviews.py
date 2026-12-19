#!/usr/bin/env python3
"""App Store reviews per app, read-only, via the documented related collection.

GET /v1/apps/{id}/customerReviews (the top-level /v1/customerReviews?filter[app]=
shape is refused with FORBIDDEN_ERROR GET_COLLECTION for our key).
Writes counts to the log and the review rows, encrypted, to apple-reviews.enc.json.
"""
import base64, json, os, time, urllib.error, urllib.request

ASC_KEY_ID = os.environ.get("ASC_KEY_ID") or "MJ4882GP4B"
ASC_ISSUER = "b2ce6a35-e81a-49bf-8d70-71266b8ae739"
ASC = "https://api.appstoreconnect.apple.com/v1"
b64u = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def jwt():
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    raw = os.environ["ASC_KEY_P8"].encode()
    pem = raw if b"BEGIN" in raw else b"-----BEGIN PRIVATE KEY-----\n" + raw + b"\n-----END PRIVATE KEY-----"
    key = serialization.load_pem_private_key(pem, None)
    now = int(time.time())
    head = b64u(json.dumps({"alg": "ES256", "kid": ASC_KEY_ID, "typ": "JWT"}).encode())
    body = b64u(json.dumps({"iss": ASC_ISSUER, "iat": now, "exp": now + 900,
                            "aud": "appstoreconnect-v1"}).encode())
    der = key.sign(f"{head}.{body}".encode(), ec.ECDSA(hashes.SHA256()))
    r, s = utils.decode_dss_signature(der)
    return f"{head}.{body}." + b64u(r.to_bytes(32, "big") + s.to_bytes(32, "big"))


def get(url, headers):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode()[:200]}
    except Exception as e:
        return 0, {"error": repr(e)[:200]}


H = {"Authorization": "Bearer " + jwt()}
apps, url, st = [], f"{ASC}/apps?limit=200&fields[apps]=name,bundleId", 0
while url and len(apps) < 400:
    st, d = get(url, H)
    if st != 200:
        print("apps ->", st, json.dumps(d.get("error", ""), ensure_ascii=False)[:200]); break
    apps += d.get("data") or []
    url = (d.get("links") or {}).get("next")
print("APPS", len(apps))

out, total, unans = [], 0, 0
for a in apps:
    aid = str(a.get("id"))
    at = a.get("attributes") or {}
    st, d = get(f"{ASC}/apps/{aid}/customerReviews?limit=200&sort=-createdDate", H)
    if st != 200:
        print("rev", aid, "->", st, json.dumps(d.get("error", ""), ensure_ascii=False)[:160]); continue
    rows = d.get("data") or []
    if not rows:
        continue
    got = []
    for rv in rows:
        ra = rv.get("attributes") or {}
        resp = ra.get("response") or {}
        got.append(dict(id=rv.get("id"), rating=ra.get("rating"), title=ra.get("title"),
                        body=ra.get("body"), created=ra.get("createdDate"), territory=ra.get("territory"),
                        reviewer=ra.get("reviewerNickname"),
                        reply=resp.get("body"), reply_state=resp.get("state"),
                        reply_at=resp.get("lastModifiedDate")))
    total += len(got)
    u = sum(1 for g in got if not g["reply"])
    unans += u
    out.append(dict(package=None, apple_id=aid, name=at.get("name"), bundle=at.get("bundleId"),
                    reviews=got, total=len(got), unanswered=u))
    print("APP", aid, "|", (at.get("name") or "")[:36], "| reviews", len(got), "| unanswered", u)

payload = dict(generated_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               apps=out, totals=dict(apps=len(apps), apps_with_reviews=len(out), reviews=total, unanswered=unans))
raw = json.dumps(payload, ensure_ascii=False).encode()
key = bytes.fromhex(os.environ["OMAR2_BOARD_KEY"])
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
nonce = os.urandom(12)
open("apple-reviews.enc.json", "w").write(json.dumps(dict(
    v=1, nonce=base64.b64encode(nonce).decode(),
    ct=base64.b64encode(AESGCM(key).encrypt(nonce, raw, None)).decode())))
print("APPLE_REVIEWS_TOTALS", json.dumps(payload["totals"]))
