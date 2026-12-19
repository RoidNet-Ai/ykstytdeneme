import json, os, io, base64, zipfile, csv, urllib.request, urllib.parse, datetime

def http(method, url, headers, body=None):
    if isinstance(body, dict):
        body = json.dumps(body).encode(); headers = dict(headers, **{"Content-Type": "application/json"})
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()

sa = json.loads(os.environ["PLAY_SA_JSON"])
now = int(datetime.datetime.now(datetime.timezone.utc).timestamp())
def b64(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
hdr = b64(json.dumps({"alg":"RS256","typ":"JWT"}).encode())
claims = b64(json.dumps({"iss": sa["client_email"], "scope": "https://www.googleapis.com/auth/devstorage.read_only",
                         "aud": "https://oauth2.googleapis.com/token", "iat": now, "exp": now+3600}).encode())
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
key = serialization.load_pem_private_key(sa["private_key"].encode(), password=None)
sig = b64(key.sign(("%s.%s" % (hdr, claims)).encode(), padding.PKCS1v15(), hashes.SHA256()))
s, raw = http("POST", "https://oauth2.googleapis.com/token",
              {"Content-Type": "application/x-www-form-urlencoded"},
              urllib.parse.urlencode({"grant_type":"urn:ietf:params:oauth:grant-type:jwt-bearer",
                                      "assertion": "%s.%s.%s" % (hdr, claims, sig)}).encode())
assert s == 200, "token %s" % s
H = {"Authorization": "Bearer " + json.loads(raw)["access_token"]}

buckets = [b for b in ([os.environ.get("PLAY_REPORTS_BUCKET") or ""] +
           ["pubsite_prod_4902784816999063741", "pubsite_prod_7938101893388220242"]) if b]
names, per_bucket = [], {}
for b in buckets:
    token, got = "", []
    while True:
        q = "https://storage.googleapis.com/storage/v1/b/%s/o?maxResults=1000" % b
        if token: q += "&pageToken=" + urllib.parse.quote(token)
        s, raw = http("GET", q, H)
        if s != 200:
            per_bucket[b] = "list_status_%s" % s; break
        d = json.loads(raw)
        got += [(i["name"], int(i.get("size","0")), i.get("updated","")) for i in d.get("items", [])]
        token = d.get("nextPageToken","")
        if not token: break
    per_bucket[b] = len(got)
    names += [(b,)+g for g in got]

print("buckets:", json.dumps(per_bucket))
print("total objects:", len(names))
cand = [n for n in names if any(k in n[1].lower() for k in ("sales","financial","earning","revenue","payout"))]
print("sales-like objects:", len(cand))
for b, n, sz, up in cand[:40]:
    print("  CAND", b, n, sz, up)
prefixes = sorted({n[1].split("/")[0] for n in names})[:20]
print("top-level prefixes:", prefixes)

out = {"buckets": per_bucket, "objects": len(names), "candidates": [c[1] for c in cand][:60],
       "prefixes": prefixes, "rows": 0, "totals": {}, "window": None, "files": []}
for b, n, sz, up in sorted(cand, key=lambda x: x[3], reverse=True)[:6]:
    s, raw = http("GET", "https://storage.googleapis.com/storage/v1/b/%s/o/%s?alt=media"
                  % (b, urllib.parse.quote(n, safe="")), H)
    if s != 200:
        out["files"].append({"name": n, "status": s}); continue
    try:
        z = zipfile.ZipFile(io.BytesIO(raw))
    except Exception:
        out["files"].append({"name": n, "status": "not_zip"}); continue
    for member in z.namelist():
        if not member.lower().endswith(".csv"): continue
        text = z.read(member).decode("utf-8-sig", "replace")
        rdr = csv.DictReader(io.StringIO(text))
        cols = [c.strip() for c in (rdr.fieldnames or [])]
        cur = next((c for c in cols if "currency of proceeds" in c.lower()), None) \
              or next((c for c in cols if "currency" in c.lower()), None)
        amt = next((c for c in cols if c.lower() == "charged amount"), None) \
              or next((c for c in cols if c.lower() == "item price"), None)
        date = next((c for c in cols if "charged date" in c.lower()), None)
        status = next((c for c in cols if "financial status" in c.lower()), None)
        n_rows = 0
        for row in rdr:
            if status and (row.get(status) or "").strip().lower() in ("charge refunded", "chargeback", "cancelled", "canceled"):
                continue
            v = (row.get(amt) or "").strip() if amt else ""
            if not v: continue
            try: val = float(v.replace(",", ""))
            except Exception: continue
            c = (row.get(cur) or "?").strip() if cur else "?"
            out["totals"][c] = round(out["totals"].get(c, 0) + val, 2)
            pkg = (row.get("Package ID") or "?").strip()
            out.setdefault("by_pkg", {}).setdefault(pkg, {}).setdefault(c, 0)
            out["by_pkg"][pkg][c] = round(out["by_pkg"][pkg][c] + val, 2)
            if date and row.get(date):
                mon = row[date][:7]
                out.setdefault("by_month", {}).setdefault(mon, {}).setdefault(c, 0)
                out["by_month"][mon][c] = round(out["by_month"][mon][c] + val, 2)
            n_rows += 1
            if date and row.get(date): out.setdefault("dates", []).append(row[date])
        out["rows"] += n_rows
        out["files"].append({"name": n, "member": member, "rows": n_rows, "cols": cols[:12]})
if out.get("dates"):
    out["window"] = [min(out["dates"]), max(out["dates"])]
    out.pop("dates")

keyb = bytes.fromhex(os.environ["OMAR2_BOARD_KEY"].strip())
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
nonce = os.urandom(12)
json.dump({"nonce": base64.b64encode(nonce).decode(),
           "ct": base64.b64encode(AESGCM(keyb).encrypt(nonce, json.dumps(out).encode(), None)).decode()},
          open("play-sales.enc.json","w"))
print("wrote play-sales.enc.json rows:", out["rows"], "files:", len(out["files"]))
