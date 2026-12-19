#!/usr/bin/env python3
"""Revenue verification probe — read-only.

Answers: how many AdMob accounts the credential reaches, and what each one
earned over 30 and 90 days; and what the Apple sales reports actually contain
(paid units or only free downloads).

Nothing financial is printed. The numbers go into an artifact encrypted with
OMAR2_BOARD_KEY, the same key the board collector uses; the log carries counts
and status codes only.
"""
import base64, csv, gzip, io, json, os, time, urllib.error, urllib.parse, urllib.request
from datetime import date, timedelta

END = date.today() - timedelta(days=1)
START90 = END - timedelta(days=89)
ASC_KEY_ID = "XNCL6YSP92"
ASC_ISSUER = "b2ce6a35-e81a-49bf-8d70-71266b8ae739"
VENDOR = "91129713"
ASC = "https://api.appstoreconnect.apple.com/v1"


def http(method, url, headers=None, body=None, raw=False):
    h = dict(headers or {})
    data = None
    if body is not None:
        if isinstance(body, (bytes, bytearray)):
            data = bytes(body)
        else:
            data = json.dumps(body).encode()
            h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            b = r.read()
            return r.status, (b if raw else json.loads(b or b"{}"))
    except urllib.error.HTTPError as e:
        return e.code, None
    except Exception:
        return 0, None


def admob_all():
    cid, sec, ref = (os.environ["ADMOB_CLIENT_ID"], os.environ["ADMOB_CLIENT_SECRET"],
                     os.environ["ADMOB_REFRESH_TOKEN"])
    form = urllib.parse.urlencode({"client_id": cid, "client_secret": sec,
                                   "refresh_token": ref, "grant_type": "refresh_token"}).encode()
    s, tok = http("POST", "https://oauth2.googleapis.com/token",
                  {"Content-Type": "application/x-www-form-urlencoded"}, form)
    if s != 200 or not tok:
        return {"error": f"oauth {s}"}
    H = {"Authorization": "Bearer " + tok["access_token"]}
    s, accs = http("GET", "https://admob.googleapis.com/v1/accounts", H)
    accounts = [a["name"] for a in ((accs or {}).get("account") or [])]
    out = {"accounts": [], "accounts_found": len(accounts), "status": s}

    def listall(acc, kind, key):
        rows, page = [], ""
        while True:
            q = "?pageSize=1000" + ("&pageToken=" + urllib.parse.quote(page) if page else "")
            s2, d = http("GET", f"https://admob.googleapis.com/v1/{acc}/{kind}{q}", H)
            rows += (d or {}).get(key, [])
            page = (d or {}).get("nextPageToken", "")
            if not page:
                return rows

    for acc in accounts:
        apps = listall(acc, "apps", "apps")
        units = listall(acc, "adUnits", "adUnits")
        spec = dict(dateRange={"startDate": dict(year=START90.year, month=START90.month, day=START90.day),
                               "endDate": dict(year=END.year, month=END.month, day=END.day)},
                    dimensions=["DATE", "APP"],
                    metrics=["ESTIMATED_EARNINGS", "IMPRESSIONS", "CLICKS"],
                    localizationSettings={"currencyCode": "USD", "languageCode": "en-US"})
        s3, stream = http("POST", f"https://admob.googleapis.com/v1/{acc}/networkReport:generate", H,
                          {"reportSpec": spec})
        per_app = {}
        rows = 0
        if s3 == 200 and isinstance(stream, list):
            for item in stream:
                row = (item or {}).get("row")
                if not row:
                    continue
                rows += 1
                aid = row["dimensionValues"]["APP"]["value"]
                dv = row["dimensionValues"]["DATE"]["value"]
                day = f"{dv[:4]}-{dv[4:6]}-{dv[6:]}"
                v = row["metricValues"]
                amt = int(v["ESTIMATED_EARNINGS"]["microsValue"]) / 1e6
                cell = per_app.setdefault(aid, {"d30": 0.0, "d90": 0.0, "impressions": 0, "clicks": 0})
                cell["d90"] += amt
                if day >= str(END - timedelta(days=29)):
                    cell["d30"] += amt
                cell["impressions"] += int(v["IMPRESSIONS"]["integerValue"])
                cell["clicks"] += int(v["CLICKS"]["integerValue"])
        names = {(a.get("appId") or ""): (a.get("linkedAppInfo") or {}).get("appStoreId")
                 or (a.get("displayName") or "") for a in apps}
        out["accounts"].append(dict(
            account=acc, apps=len(apps), units=len(units), report_status=s3, rows=rows,
            total_30=round(sum(c["d30"] for c in per_app.values()), 4),
            total_90=round(sum(c["d90"] for c in per_app.values()), 4),
            per_app=[dict(app_id=k, store_id=names.get(k), **{kk: (round(vv, 4) if isinstance(vv, float) else vv)
                                                              for kk, vv in v.items()})
                     for k, v in sorted(per_app.items(), key=lambda kv: -kv[1]["d90"])[:15]]))
    return out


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


def apple_sales():
    H = {"Authorization": "Bearer " + asc_jwt(), "Accept": "application/a-gzip"}
    out = {"days": 0, "status": {}, "by_app": {}, "by_product_type": {}, "currency": set()}
    for back in range(1, 91):
        day = END - timedelta(days=back - 1)
        q = urllib.parse.urlencode({"filter[frequency]": "DAILY", "filter[reportDate]": str(day),
                                    "filter[reportSubType]": "SUMMARY", "filter[reportType]": "SALES",
                                    "filter[vendorNumber]": VENDOR})
        s, raw = http("GET", f"{ASC}/salesReports?{q}", H, raw=True)
        out["status"][str(s)] = out["status"].get(str(s), 0) + 1
        if s != 200 or not raw:
            continue
        try:
            text = gzip.decompress(raw).decode("utf-8", "replace")
        except Exception:
            continue
        out["days"] += 1
        for row in csv.DictReader(io.StringIO(text), delimiter="\t"):
            aid = str(row.get("Apple Identifier") or "")
            units = float(row.get("Units") or 0)
            proceeds = float(row.get("Developer Proceeds") or 0) * units
            pt = str(row.get("Product Type Identifier") or "")
            cur = str(row.get("Customer Currency") or "")
            if cur:
                out["currency"].add(cur)
            cell = out["by_app"].setdefault(aid, {"units": 0, "proceeds": 0.0, "paid_units": 0,
                                                  "paid_proceeds": 0.0, "skus": {}})
            cell["units"] += units
            cell["proceeds"] += proceeds
            if pt and not pt.startswith("1") and pt != "7" or pt in ("IA1", "IA1-M", "IA9", "1F", "1T"):
                cell["paid_units"] += units
                cell["paid_proceeds"] += proceeds
            cell["skus"][pt] = cell["skus"].get(pt, 0) + units
            out["by_product_type"][pt] = out["by_product_type"].get(pt, 0) + units
    out["currency"] = sorted(out["currency"])
    return out


probe = {"period": [str(START90), str(END)], "admob": admob_all(), "apple": apple_sales()}
raw = json.dumps(probe, ensure_ascii=False).encode()
key = bytes.fromhex(os.environ["OMAR2_BOARD_KEY"])
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
nonce = os.urandom(12)
open("revenue-probe.enc.json", "w").write(json.dumps(dict(
    v=1, nonce=base64.b64encode(nonce).decode(),
    ct=base64.b64encode(AESGCM(key).encrypt(nonce, raw, None)).decode())))
print("REVENUE_PROBE", json.dumps({
    "admob_accounts": probe["admob"].get("accounts_found"),
    "admob_rows": [a["rows"] for a in probe["admob"].get("accounts", [])],
    "apple_days": probe["apple"]["days"],
    "apple_status": probe["apple"]["status"],
    "apple_apps": len(probe["apple"]["by_app"]),
    "bytes": len(raw)}))
