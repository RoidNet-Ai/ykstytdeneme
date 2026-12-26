#!/usr/bin/env python3
"""Read-only: has any order ever been placed for a package, per Play's own sales reports?

Lists every sales report in the developer account's Cloud Storage bucket, opens each one,
and counts order lines for the package. Play's sales reports are the account's own record
of completed orders - they are the only place a "has anyone ever bought this" question can
be answered, because the Developer API exposes a purchase only by its token.

Prints per report file: rows found and the product ids seen. No amounts, no buyer data.
"""
import base64
import datetime
import io
import json
import os
import urllib.error
import urllib.parse
import urllib.request
import zipfile
import csv

PKG = os.environ.get("PROBE_PKG", "com.roidnet.islamicquiz")
sa = json.loads(os.environ["PLAY_SA_JSON"])

now = int(datetime.datetime.now(datetime.timezone.utc).timestamp())


def b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


hdr = b64(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
claims = b64(json.dumps({
    "iss": sa["client_email"],
    "scope": "https://www.googleapis.com/auth/devstorage.read_only",
    "aud": "https://oauth2.googleapis.com/token", "iat": now, "exp": now + 3600}).encode())
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
key = serialization.load_pem_private_key(sa["private_key"].encode(), password=None)
sig = b64(key.sign(("%s.%s" % (hdr, claims)).encode(), padding.PKCS1v15(), hashes.SHA256()))
s, raw = (lambda u, d: (urllib.request.urlopen(urllib.request.Request(u, data=d, headers={
    "Content-Type": "application/x-www-form-urlencoded"})).status,
    urllib.request.urlopen(urllib.request.Request(u, data=d, headers={
        "Content-Type": "application/x-www-form-urlencoded"})).read()))(
    "https://oauth2.googleapis.com/token",
    urllib.parse.urlencode({"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                            "assertion": "%s.%s.%s" % (hdr, claims, sig)}).encode())
H = {"Authorization": "Bearer " + json.loads(raw)["access_token"]}

buckets = [b for b in ([os.environ.get("PLAY_REPORTS_BUCKET") or ""] +
                       ["pubsite_prod_4902784816999063741", "pubsite_prod_7938101893388220242"]) if b]
total_rows = 0
products = set()
files_seen = 0
for b in buckets:
    token = ""
    while True:
        q = "https://storage.googleapis.com/storage/v1/b/%s/o?prefix=sales/&maxResults=1000" % b
        if token:
            q += "&pageToken=" + urllib.parse.quote(token)
        try:
            d = json.loads(urllib.request.urlopen(urllib.request.Request(q, headers=H), timeout=60).read())
        except urllib.error.HTTPError as e:
            print("LIST_FAIL", b, e.code, e.read()[:200])
            break
        for it in d.get("items") or []:
            name = it["name"]
            if not name.endswith(".zip"):
                continue
            files_seen += 1
            url = "https://storage.googleapis.com/storage/v1/b/%s/o/%s?alt=media" % (b, urllib.parse.quote(name, safe=""))
            try:
                blob = urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=180).read()
            except urllib.error.HTTPError as e:
                print("GET_FAIL", name, e.code)
                continue
            try:
                z = zipfile.ZipFile(io.BytesIO(blob))
            except Exception as e:
                print("ZIP_FAIL", name, repr(e)[:60])
                continue
            hits = 0
            for member in z.namelist():
                try:
                    text = z.read(member).decode("utf-8", "replace")
                except Exception:
                    continue
                rows = list(csv.DictReader(io.StringIO(text)))
                for row in rows:
                    pkg = (row.get("Package Name") or row.get("Package name") or "").strip()
                    if pkg != PKG:
                        continue
                    hits += 1
                    pid = (row.get("Product id") or row.get("Product ID") or "").strip()
                    if pid:
                        products.add(pid)
            if hits:
                print("ORDERS", name, hits)
                total_rows += hits
        token = d.get("nextPageToken") or ""
        if not token:
            break

print("FILES", files_seen)
print("TOTAL_ORDERS", total_rows)
print("PRODUCTS", sorted(products))
print("DONE")
