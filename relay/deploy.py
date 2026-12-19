#!/usr/bin/env python3
"""Deploy the board relay worker straight through the Cloudflare API (no wrangler)."""
import json, os, sys, time, urllib.request, uuid

CF = os.environ["CF_API_TOKEN"]
GH = os.environ["BOARD_GH_TOKEN"]
RK = os.environ["BOARD_RELAY_KEY"]
API = "https://api.cloudflare.com/client/v4"
NAME = "omar2-relay"


def call(method, path, body=None, ctype="application/json", raw=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(API + path, data=data, method=method,
                                 headers={"Authorization": "Bearer " + CF, "Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try: return e.code, json.loads(e.read() or b"{}")
        except Exception: return e.code, {}


st, d = call("GET", "/accounts")
acc = ((d.get("result") or [{}])[0].get("id") or "")
print("accounts", st, "account", acc[:6] + "…")
if not acc:
    print(json.dumps(d)[:400]); sys.exit(1)

script = open("relay/worker.js", "rb").read()
bnd = "----omar2" + uuid.uuid4().hex
meta = json.dumps({"main_module": "worker.js", "compatibility_date": "2026-12-01"})
body = b""
body += ("--%s\r\nContent-Disposition: form-data; name=\"metadata\"\r\nContent-Type: application/json\r\n\r\n%s\r\n" % (bnd, meta)).encode()
body += ("--%s\r\nContent-Disposition: form-data; name=\"worker.js\"; filename=\"worker.js\"\r\nContent-Type: application/javascript+module\r\n\r\n" % bnd).encode()
body += script + b"\r\n"
body += ("--%s--\r\n" % bnd).encode()
st, d = call("PUT", f"/accounts/{acc}/workers/scripts/{NAME}", raw=body,
             ctype="multipart/form-data; boundary=" + bnd)
print("upload", st, "ok" if d.get("success") else json.dumps(d.get("errors"))[:300])
if not d.get("success"):
    sys.exit(1)

for k, v in (("GH_TOKEN", GH), ("RELAY_KEY", RK)):
    st, d = call("PUT", f"/accounts/{acc}/workers/scripts/{NAME}/secrets",
                 {"name": k, "text": v, "type": "secret_text"})
    print("secret", k, st, "ok" if d.get("success") else json.dumps(d.get("errors"))[:200])

st, d = call("POST", f"/accounts/{acc}/workers/scripts/{NAME}/subdomain", {"enabled": True})
print("subdomain", st, d.get("success"))
st, d = call("GET", "/accounts/" + acc + "/workers/subdomain")
sub = (d.get("result") or {}).get("subdomain") or ""
print("SUBDOMAIN", sub)
url = f"https://{NAME}.{sub}.workers.dev/health"
time.sleep(5)
try:
    with urllib.request.urlopen(url, timeout=30) as r:
        print("HEALTH", r.status, r.read().decode()[:120])
except Exception as e:
    print("HEALTH err", repr(e)[:160])
print("RELAY_URL", f"https://{NAME}.{sub}.workers.dev")
