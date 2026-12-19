"""Which App Store Connect key can see which apps, read-only.

For every ASC key in the repo secrets: mint a JWT, count the apps the key can
read, and ask directly for the two identifiers that earn but are not on the
board. Prints statuses and app names only.
"""
import base64, json, os, time, urllib.error, urllib.request

ASC = "https://api.appstoreconnect.apple.com/v1"
IDS = ["6761368417", "6779704382"]

def jwt_for(raw):
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    pem = raw if "BEGIN" in raw else "-----BEGIN PRIVATE KEY-----\n" + raw + "\n-----END PRIVATE KEY-----"
    priv = serialization.load_pem_private_key(pem.encode(), None)
    b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()
    head = b64(json.dumps({"alg": "ES256", "kid": os.environ.get("ASC_KID") or "XNCL6YSP92", "typ": "JWT"}).encode())
    now = int(time.time())
    body = b64(json.dumps({"iss": os.environ.get("ASC_ISS") or "b2ce6a35-e81a-49bf-8d70-71266b8ae739", "iat": now, "exp": now + 600,
                           "aud": "appstoreconnect-v1"}).encode())
    der = ec.ECDSA(hashes.SHA256()).sign(priv, (head + "." + body).encode()) if False else None
    from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
    sig = priv.sign((head + "." + body).encode(), ec.ECDSA(hashes.SHA256()))
    r, s = decode_dss_signature(sig)
    raw_sig = r.to_bytes(32, "big") + s.to_bytes(32, "big")
    return head + "." + body + "." + b64(raw_sig)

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
    keys = {k: os.environ.get(k) for k in ("ASC_KEY_P8", "ASC_KEY_P8_REVIEWS") if os.environ.get(k)}
    for name, raw in keys.items():
        tok = jwt_for(raw)
        s0, _ = get(ASC + "/apps?limit=1", tok)
        if s0 != 200:
            # a different key id may be paired with this private key
            for kid in ("XNCL6YSP92", "MJ4882GP4B"):
                os.environ["ASC_KID"] = kid
                t2 = jwt_for(raw)
                s1, _ = get(ASC + "/apps?limit=1", t2)
                print(f"ASC_KEY {name} kid={kid} probe_status={s1}", flush=True)
                if s1 == 200:
                    tok = t2
                    break
        s, d = get(ASC + "/apps?limit=200&fields[apps]=bundleId,name", tok)
        count = len((d or {}).get("data") or []) if s == 200 else None
        print(f"ASC_KEY {name} apps_status={s} apps_count={count}", flush=True)
        for aid in IDS:
            s2, d2 = get(ASC + f"/apps/{aid}", tok)
            nm = ""
            if s2 == 200 and d2.get("data"):
                at = d2["data"].get("attributes") or {}
                nm = (at.get("name") or "") + " / " + (at.get("bundleId") or "")
            print(f"ASC_KEY {name} id={aid} status={s2} name={nm!r}", flush=True)

if __name__ == "__main__":
    main()
