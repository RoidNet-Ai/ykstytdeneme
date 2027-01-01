#!/usr/bin/env python3
"""Rename an editable ASC version's versionString only (no other fields).
Guard: slug in Lane A set, current version must be editable and match
FROM_VERSION, releaseType forced AFTER_APPROVAL, read back after PATCH.
Used when a parallel audit bump moved pubspec ahead of the ASC version
so the new icon build can attach to the editable version."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from asc_creative_generic import C
ALLOWED = {"medicationreminder", "weddingledger", "attendance"}
EDITABLE = {"PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED",
            "METADATA_REJECTED", "INVALID_BINARY"}
slug = os.environ["SLUG"]; assert slug in ALLOWED, slug
frm = os.environ["FROM_VERSION"]; to = os.environ["TO_VERSION"]
bundle = f"com.roidnet.{slug}"
c = C()
apps = c.all("/v1/apps", **{"filter[bundleId]": bundle, "limit": 5})
assert len(apps) == 1, apps
app = apps[0]["id"]; print("APP", app, bundle, flush=True)
vers = c.all(f"/v1/apps/{app}/appStoreVersions", **{"filter[platform]": "IOS", "limit": 20})
for v in vers:
    a = v["attributes"]
    print("VERSION", a.get("versionString"), a.get("appStoreState"), a.get("releaseType"), v["id"], flush=True)
target = [v for v in vers if v["attributes"].get("versionString") == frm]
assert len(target) == 1, f"from version {frm} not found exactly once"
v = target[0]; a = v["attributes"]
assert a.get("appStoreState") in EDITABLE, f"not editable: {a.get('appStoreState')}"
assert not [x for x in vers if x["attributes"].get("versionString") == to], f"to version {to} already exists"
c.call("PATCH", f"/v1/appStoreVersions/{v['id']}", {"data": {
    "type": "appStoreVersions", "id": v["id"],
    "attributes": {"versionString": to, "releaseType": "AFTER_APPROVAL"}}})
back = c.call("GET", f"/v1/appStoreVersions/{v['id']}")["data"]["attributes"]
print("READBACK", back.get("versionString"), back.get("appStoreState"), back.get("releaseType"), flush=True)
assert back.get("versionString") == to and back.get("releaseType") == "AFTER_APPROVAL"
print("OK renamed", slug, frm, "->", to, flush=True)
