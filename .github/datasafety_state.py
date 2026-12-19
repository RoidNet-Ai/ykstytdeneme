#!/usr/bin/env python3
"""Read-only data safety state check.

1) Lists every app the service account can see (Play Developer Reporting apps:search).
2) For each app, tries to READ the current data safety declaration:
      GET androidpublisher/v3/applications/{package}/dataSafety
   The public API documents only a POST (write) for this resource, so this probe
   establishes whether a read exists at all.
3) Prints a compact table. Writes nothing, anywhere.
"""
import json
import os
import sys
import time

import requests
from google.auth.transport.requests import Request
from google.oauth2 import service_account

SCOPES = [
    "https://www.googleapis.com/auth/androidpublisher",
    "https://www.googleapis.com/auth/playdeveloperreporting",
]

sa_info = json.loads(os.environ["PLAY_SA_JSON"])
creds = service_account.Credentials.from_service_account_info(sa_info, scopes=SCOPES)
creds.refresh(Request())
H = {"Authorization": "Bearer " + creds.token}

# ---------------------------------------------------------------- app list
apps = []
token = None
while True:
    params = {"pageSize": 1000}
    if token:
        params["pageToken"] = token
    r = requests.get(
        "https://playdeveloperreporting.googleapis.com/v1beta1/apps:search",
        headers=H, params=params, timeout=120,
    )
    print("APPS_SEARCH", r.status_code)
    if r.status_code != 200:
        print("APPS_SEARCH_ERR", r.text[:600])
        sys.exit(1)
    body = r.json()
    apps.extend(body.get("apps", []))
    token = body.get("nextPageToken")
    if not token:
        break

print("APP_COUNT", len(apps))
print("")
print("package | display name")
for a in apps:
    print("APP | %s | %s" % (a.get("packageName"), (a.get("displayName") or "").replace("|", "/")))
print("")

# ------------------------------------------------- data safety read probe
print("=== data safety read probe ===")
results = []
for a in apps:
    pkg = a.get("packageName")
    url = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/%s/dataSafety" % pkg
    try:
        g = requests.get(url, headers=H, timeout=60)
    except Exception as e:  # noqa: BLE001
        results.append((pkg, "EXC", str(e)[:80]))
        print("DS | %s | EXC | %s" % (pkg, e))
        continue
    if g.status_code == 200:
        try:
            j = g.json()
        except Exception:  # noqa: BLE001
            j = {}
        csv = j.get("safetyLabels") or ""
        head = csv.splitlines()[0][:80] if csv else ""
        results.append((pkg, "200", "len=%d head=%r" % (len(csv), head)))
        print("DS | %s | 200 | keys=%s len=%d head=%r" % (pkg, list(j.keys()), len(csv), head))
    else:
        results.append((pkg, str(g.status_code), ""))
        print("DS | %s | %s | %s" % (pkg, g.status_code, (g.text or "")[:160].replace("\n", " ")))
    time.sleep(0.3)

print("")
print("=== summary ===")
from collections import Counter
c = Counter(s for _, s, _ in results)
for k, v in c.most_common():
    print("STATUS %s -> %d apps" % (k, v))
readable = [p for p, s, _ in results if s == "200"]
print("READABLE_COUNT", len(readable))
print("READABLE", readable)
