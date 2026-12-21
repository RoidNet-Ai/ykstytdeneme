#!/usr/bin/env python3
"""Upload files to Apple asset library only. Env BUNDLE_ID com.roidnet.*, FILES comma paths."""
import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from asc_creative_generic import C, upload, say
bundle=os.environ["BUNDLE_ID"]; assert bundle.startswith("com.roidnet.")
c=C(); apps=c.all("/v1/apps",**{"filter[bundleId]":bundle,"limit":5}); assert len(apps)==1
app=apps[0]["id"]; say("app",f"{bundle} {app}")
lib=c.call("GET",f"/v1/apps/{app}/assetLibrary")["data"]["id"]; say("library",lib)
for p in os.environ["FILES"].split(","):
    iid,state=upload(c,lib,p); say("uploaded",f"{p} image={iid} state={state}")
for im in c.all(f"/v1/appAssetLibraries/{lib}/images",limit=100):
    at=im["attributes"]
    if at.get("category")=="CREATIVE_ASSETS": say("verify",f"{im['id']} {at.get('fileName')} state={at.get('state')}")
