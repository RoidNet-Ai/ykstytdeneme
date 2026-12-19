#!/usr/bin/env python3
"""Price probe: what each store charges for the same product, US storefront.
Read-only. Prints prices only (public store prices, no secrets)."""
import base64, json, os, sys, time, urllib.error, urllib.parse, urllib.request

ASC = "https://api.appstoreconnect.apple.com/v1"
ASC_KEY_ID = "XNCL6YSP92"
ASC_ISSUER = "b2ce6a35-e81a-49bf-8d70-71266b8ae739"
app, pkg = sys.argv[1], sys.argv[2]


def http(method, url, headers=None, body=None):
    h = dict(headers or {})
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, None
    except Exception:
        return 0, None


def asc_jwt():
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    key = os.environ["ASC_KEY_P8"]
    pem = key if "BEGIN" in key else "-----BEGIN PRIVATE KEY-----\n" + key + "\n-----END PRIVATE KEY-----"
    priv = serialization.load_pem_private_key(pem.encode(), None)
    b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()
    head = b64(json.dumps({"alg": "ES256", "kid": ASC_KEY_ID, "typ": "JWT"}).encode())
    pay = b64(json.dumps({"iss": ASC_ISSUER, "iat": int(time.time()), "exp": int(time.time()) + 900,
                          "aud": "appstoreconnect-v1"}).encode())
    der = priv.sign(f"{head}.{pay}".encode(), ec.ECDSA(hashes.SHA256()))
    r, s = utils.decode_dss_signature(der)
    return f"{head}.{pay}." + b64(r.to_bytes(32, "big") + s.to_bytes(32, "big"))


def play_prices():
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request as GReq
    creds = service_account.Credentials.from_service_account_info(
        json.loads(os.environ["PLAY_SA_JSON"]),
        scopes=["https://www.googleapis.com/auth/androidpublisher"])
    creds.refresh(GReq())
    H = {"Authorization": "Bearer " + creds.token}
    base = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}"
    out = {"subscriptions": [], "one_time": [], "errors": []}
    s, subs = http("GET", base + "/subscriptions?pageSize=100", H)
    for sub in ((subs or {}).get("subscriptions") or []):
        pid = sub.get("productId")
        for bp in sub.get("basePlans") or []:
            price = None
            for rc in bp.get("regionalConfigs") or []:
                if rc.get("regionCode") == "US":
                    price = (rc.get("price") or {}).get("units")
                    nanos = (rc.get("price") or {}).get("nanos") or 0
                    price = float(price or 0) + nanos / 1e9
            out["subscriptions"].append(dict(id=pid, base_plan=bp.get("basePlanId"), usd=price))
    s, otp = http("GET", base + "/oneTimeProducts?pageSize=100", H)
    for p in ((otp or {}).get("oneTimeProducts") or []):
        for po in p.get("purchaseOptions") or []:
            price = None
            for rc in po.get("regionalConfigs") or []:
                if rc.get("regionCode") == "US":
                    price = (rc.get("price") or {}).get("units")
                    ns = (rc.get("price") or {}).get("nanos") or 0
                    price = float(price or 0) + ns / 1e9
            out["one_time"].append(dict(id=p.get("productId"), option=po.get("purchaseOptionId"), usd=price))
    return out


def apple_prices():
    H = {"Authorization": "Bearer " + asc_jwt()}
    s, apps = http("GET", f"{ASC}/apps?filter[bundleId]={pkg}&limit=1", H)
    if not apps or not apps.get("data"):
        return {"error": f"app not found {s}"}
    aid = apps["data"][0]["id"]
    out = {"iap": [], "subs": [], "errors": []}
    s, iaps = http("GET", f"{ASC}/apps/{aid}/inAppPurchasesV2?limit=50", H)
    for p in ((iaps or {}).get("data") or []):
        pid = (p.get("attributes") or {}).get("productId")
        s2, pts = http("GET", f"{ASC}/inAppPurchases/{p['id']}/pricePoints?filter[territory]=USA&limit=1", H)
        price = None
        if s2 == 200 and (pts or {}).get("data"):
            price = (pts["data"][0].get("attributes") or {}).get("customerPrice")
        out["iap"].append(dict(id=pid, usd=price, status=s2))
    s, grp = http("GET", f"{ASC}/apps/{aid}/subscriptionGroups?limit=50", H)
    for g in ((grp or {}).get("data") or []):
        s2, subs = http("GET", f"{ASC}/subscriptionGroups/{g['id']}/subscriptions?limit=50", H)
        for sub in ((subs or {}).get("data") or []):
            pid = (sub.get("attributes") or {}).get("productId")
            s3, pr = http("GET", f"{ASC}/subscriptions/{sub['id']}/prices?filter[territory]=USA&limit=1&include=subscriptionPricePoint", H)
            price = None
            if s3 == 200 and (pr or {}).get("data"):
                inc = (pr.get("included") or [{}])[0]
                price = (inc.get("attributes") or {}).get("customerPrice")
            out["subs"].append(dict(id=pid, usd=price, status=s3))
    return out


print("PLAY", json.dumps(play_prices(), ensure_ascii=False))
print("APPLE", json.dumps(apple_prices(), ensure_ascii=False))
