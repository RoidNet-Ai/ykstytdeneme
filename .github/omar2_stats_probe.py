import json, os, sys, urllib.parse, urllib.request, urllib.error
def http(url, H, raw=False):
    req = urllib.request.Request(url, headers=H)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            b = r.read()
            return r.status, (b if raw else json.loads(b or b"{}"))
    except urllib.error.HTTPError as e:
        return e.code, None
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq
creds = service_account.Credentials.from_service_account_info(
    json.loads(os.environ["PLAY_SA_JSON"]),
    scopes=["https://www.googleapis.com/auth/devstorage.read_only"])
creds.refresh(GReq())
H = {"Authorization": "Bearer " + creds.token}
for bucket in [os.environ.get("PLAY_REPORTS_BUCKET"), "pubsite_prod_4902784816999063741", "pubsite_prod_7938101893388220242"]:
    if not bucket: continue
    for prefix in ["stats/installs/", "stats/installs/installs_com.roidnet.ekpssprep"]:
        s, d = http(f"https://storage.googleapis.com/storage/v1/b/{bucket}/o?prefix={urllib.parse.quote(prefix, safe='')}&maxResults=8", H)
        items = (d or {}).get("items") or []
        print("BUCKET", bucket, "PREFIX", prefix, "STATUS", s, "N", len(items))
        for it in items[:6]:
            print("   ", it["name"], it.get("size"))
        if items:
            s2, raw = http("https://storage.googleapis.com/storage/v1/b/" + bucket + "/o/" + urllib.parse.quote(items[0]["name"], safe='') + "?alt=media", H, raw=True)
            print("   HEAD:", (raw or b"")[:200])
