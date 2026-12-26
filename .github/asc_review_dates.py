#!/usr/bin/env python3
"""Read-only: when was each app's version submitted for Apple review?

For a list of App Store Connect app ids, prints every review submission with its state
and submittedDate, plus each app's iOS versions with their state and createdDate. GET
only - nothing is written, nothing is submitted, nothing is withdrawn.

The submittedDate is Apple's own record of the moment a version entered review. It does
not say who submitted it: Apple exposes no actor for a submission, so a console submit
and an API submit are identical in the record. That is why the workflow history has to be
read beside this, and why a lane running a script outside CI leaves no trace in either.
"""
import base64
import json
import os
import time
import urllib.error
import urllib.request

ASC_KEY_ID = "XNCL6YSP92"
ASC_ISSUER = "b2ce6a35-e81a-49bf-8d70-71266b8ae739"
BASE = "https://api.appstoreconnect.apple.com"

APPS = {
    "6850186176": "migrainediary",
    "6850187572": "pelvicfloortrainer",
    "6848824947": "anxietytoolkit",
    "6848824992": "sleepresetcoach",
    "6848825555": "smallbusinessdeductions",
    "6848825935": "freelancecontracts",
}


def b64u(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def token():
    key = os.environ["ASC_KEY_P8"]
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    pem = key if "BEGIN" in key else "-----BEGIN PRIVATE KEY-----\n" + key + "\n-----END PRIVATE KEY-----"
    priv = serialization.load_pem_private_key(pem.encode(), None)
    now = int(time.time())
    head = b64u(json.dumps({"alg": "ES256", "kid": ASC_KEY_ID, "typ": "JWT"}).encode())
    pay = b64u(json.dumps({"iss": ASC_ISSUER, "iat": now, "exp": now + 900, "aud": "appstoreconnect-v1"}).encode())
    der = priv.sign(("%s.%s" % (head, pay)).encode(), ec.ECDSA(hashes.SHA256()))
    r, s = utils.decode_dss_signature(der)
    return "%s.%s.%s" % (head, pay, b64u(r.to_bytes(32, 'big') + s.to_bytes(32, 'big')))


TOK = token()


def call(path):
    req = urllib.request.Request(BASE + path, headers={
        "Authorization": "Bearer " + TOK, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise SystemExit("429 STOP")
        return e.code, {}


for app_id, slug in APPS.items():
    st, d = call("/v1/reviewSubmissions?filter[app]=%s&filter[platform]=IOS&limit=10" % app_id)
    subs = (d or {}).get("data") or []
    print("APP %s %s submissions=%d status=%s" % (slug, app_id, len(subs), st))
    for s in subs:
        a = s.get("attributes") or {}
        print("   REVSUB %s state=%s submitted=%s" % (s.get("id"), a.get("state"), a.get("submittedDate")))
    st, d = call("/v1/apps/%s/appStoreVersions?filter[platform]=IOS&limit=10" % app_id)
    for v in ((d or {}).get("data") or []):
        a = v.get("attributes") or {}
        print("   VERSION %s state=%s created=%s release=%s" % (
            a.get("versionString"), a.get("appStoreState"), a.get("createdDate"), a.get("releaseType")))
print("DONE")
