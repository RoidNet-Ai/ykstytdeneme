#!/usr/bin/env python3
"""Read-only: what in-app products does Play have, and are they active?

Subscriptions carry a base-plan state; one-time products carry a state per purchase
option. A product in DRAFT or INACTIVE cannot be bought, so a purchase that never
completes can be a product state rather than code.
"""
import json
import os
import urllib.error
import urllib.parse
import urllib.request

PKG = os.environ.get("PROBE_PKG", "com.roidnet.islamicquiz")
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq

creds = service_account.Credentials.from_service_account_info(
    json.loads(os.environ["PLAY_SA_JSON"]),
    scopes=["https://www.googleapis.com/auth/androidpublisher"])
creds.refresh(GReq())
H = {"Authorization": "Bearer " + creds.token}
BASE = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/" + urllib.parse.quote(PKG)


def call(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=60) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read()[:200].decode("utf-8", "replace")}


st, d = call(BASE + "/subscriptions?pageSize=100")
print("SUBS status", st)
for s in (d.get("subscriptions") or []):
    plans = [(b.get("basePlanId"), b.get("state")) for b in (s.get("basePlans") or [])]
    print("  SUB", s.get("productId"), plans)

st, d = call(BASE + "/oneTimeProducts?pageSize=100")
print("ONETIME status", st)
for p in (d.get("oneTimeProducts") or []):
    opts = [(o.get("purchaseOptionId"), o.get("state")) for o in (p.get("purchaseOptions") or [])]
    print("  OTP", p.get("productId"), opts)

st, d = call(BASE + "/inappproducts?pageSize=100")
print("LEGACY_INAPP status", st, "count", len(d.get("inappproduct") or []))
for p in (d.get("inappproduct") or []):
    print("  IAP", p.get("sku"), p.get("status"))
print("DONE")
