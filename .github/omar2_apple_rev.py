#!/usr/bin/env python3
"""Apple revenue verification: month by month, last 6 months.

Reads the App Store Connect finance reports (vendor currency) and the monthly
SALES reports, prints only structure — headers, status codes, counts, the last
day that carried data — and writes the money into an artifact encrypted with
OMAR2_BOARD_KEY.
"""
import base64, collections, csv, gzip, io, json, os, time, urllib.error, urllib.parse, urllib.request
from datetime import date, timedelta

VENDOR = "91129713"
ASC_KEY_ID = "XNCL6YSP92"
ASC_ISSUER = "b2ce6a35-e81a-49bf-8d70-71266b8ae739"
ASC = "https://api.appstoreconnect.apple.com/v1"


def http(url, headers, raw=False):
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            b = r.read()
            return r.status, (b if raw else json.loads(b or b"{}"))
    except urllib.error.HTTPError as e:
        return e.code, None
    except Exception:
        return 0, None


def jwt():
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


H = {"Authorization": "Bearer " + jwt(), "Accept": "application/a-gzip"}
today = date.today()
months = []
y, m = today.year, today.month
for _ in range(6):
    m -= 1
    if m == 0:
        y, m = y - 1, 12
    months.append(f"{y:04d}-{m:02d}")
months.reverse()

out = {"months": [], "headers": {}, "finance_status": {}, "sales_status": {},
       "last_sales_day": None, "today": str(today)}

# ---- monthly SALES reports (units and proceeds by app and product type)
for mon in months:
    q = urllib.parse.urlencode({"filter[frequency]": "MONTHLY", "filter[reportDate]": mon,
                                "filter[reportSubType]": "SUMMARY", "filter[reportType]": "SALES",
                                "filter[vendorNumber]": VENDOR})
    s, raw = http(f"{ASC}/salesReports?{q}", H, raw=True)
    out["sales_status"][mon] = s
    row = {"month": mon, "sales_status": s, "units": 0, "paid_units": 0, "proceeds_by_currency": {},
           "paying_apps": set(), "product_types": {}}
    if s == 200 and raw:
        try:
            text = gzip.decompress(raw).decode("utf-8", "replace")
        except Exception:
            text = ""
        rd = csv.DictReader(io.StringIO(text), delimiter="\t")
        if rd.fieldnames and not out["headers"]:
            out["headers"]["sales"] = rd.fieldnames
        for r in rd:
            u = float(r.get("Units") or 0)
            pt = (r.get("Product Type Identifier") or "").strip()
            proceeds = float(r.get("Developer Proceeds") or 0) * u
            cur = (r.get("Currency of Proceeds") or r.get("Customer Currency") or "").strip()
            row["units"] += u
            row["product_types"][pt] = row["product_types"].get(pt, 0) + u
            if proceeds:
                row["proceeds_by_currency"][cur] = round(row["proceeds_by_currency"].get(cur, 0) + proceeds, 2)
                row["paying_apps"].add(str(r.get("Apple Identifier") or ""))
            if pt.startswith("IA"):
                row["paid_units"] += u
    row["paying_apps"] = sorted(row["paying_apps"])
    out["months"].append(row)

# ---- monthly FINANCE reports (vendor currency)
for mon in months:
    q = urllib.parse.urlencode({"filter[frequency]": "MONTHLY", "filter[reportDate]": mon,
                                "filter[reportType]": "FINANCIAL", "filter[regionCode]": "ZZ",
                                "filter[vendorNumber]": VENDOR})
    s, raw = http(f"{ASC}/financeReports?{q}", H, raw=True)
    out["finance_status"][mon] = s
    for row in out["months"]:
        if row["month"] == mon:
            row["finance_status"] = s
            if s == 200 and raw:
                try:
                    text = gzip.decompress(raw).decode("utf-8", "replace")
                except Exception:
                    text = ""
                rd = csv.DictReader(io.StringIO(text), delimiter="\t")
                if rd.fieldnames and "finance" not in out["headers"]:
                    out["headers"]["finance"] = rd.fieldnames
                tot = 0.0
                cur = ""
                for r in rd:
                    amt = r.get("Extended Partner Share") or r.get("Partner Share") or ""
                    try:
                        tot += float(amt or 0)
                    except ValueError:
                        pass
                    cur = r.get("Partner Share Currency") or r.get("Currency") or cur
                row["finance_total"] = round(tot, 2)
                row["finance_currency"] = cur

# ---- how fresh is the sales data: last day in the last 45 that carried rows
last = None
for back in range(1, 46):
    day = today - timedelta(days=back)
    q = urllib.parse.urlencode({"filter[frequency]": "DAILY", "filter[reportDate]": str(day),
                                "filter[reportSubType]": "SUMMARY", "filter[reportType]": "SALES",
                                "filter[vendorNumber]": VENDOR})
    s, raw = http(f"{ASC}/salesReports?{q}", H, raw=True)
    if s == 200 and raw:
        try:
            text = gzip.decompress(raw).decode("utf-8", "replace")
        except Exception:
            continue
        if text.strip() and len(text.strip().splitlines()) > 1:
            last = str(day)
            break
out["last_sales_day"] = last

raw = json.dumps(out, ensure_ascii=False).encode()
key = bytes.fromhex(os.environ["OMAR2_BOARD_KEY"])
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
nonce = os.urandom(12)
open("apple-rev.enc.json", "w").write(json.dumps(dict(
    v=1, nonce=base64.b64encode(nonce).decode(),
    ct=base64.b64encode(AESGCM(key).encrypt(nonce, raw, None)).decode())))
print("APPLE_REV", json.dumps({
    "months": len(out["months"]),
    "sales_status": out["sales_status"],
    "finance_status": out["finance_status"],
    "sales_headers": out["headers"].get("sales"),
    "finance_headers": out["headers"].get("finance"),
    "last_sales_day": out["last_sales_day"]}))
