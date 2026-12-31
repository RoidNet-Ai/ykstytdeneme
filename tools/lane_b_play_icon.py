#!/usr/bin/env python3
"""Upload the approved Play icon (store/icon-512.png from the app repo) to every
existing Play listing locale, commit as not-sent-for-review, read back.
Guard: slug must be one of the 18 Lane B apps; package com.roidnet.<slug>."""
import os, sys, json, requests
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq
SLUGS={"giftplanner","citation","attendance","medicationreminder","coparenting","petrecords","renewalguard","homevault","kneerehab","renovationledger","weddingledger","movingday","emergencybinder","pregnancytrackerdaybydaycalculator","rentledger","ibsdiary","menopausetracker"}
slug=os.environ["SLUG"]; assert slug in SLUGS, slug
pkg=f"com.roidnet.{slug}"
icon_path="app-src/store/icon-512.png"
data=open(icon_path,"rb").read(); assert len(data)>5000, len(data)
sa=json.loads(os.environ["PLAY_SA_JSON"])
creds=service_account.Credentials.from_service_account_info(sa,scopes=["https://www.googleapis.com/auth/androidpublisher"])
creds.refresh(GReq()); tok=creds.token
B=f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}"
U=f"https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/{pkg}"
def call(m,url,raw=None,ctype=None,params=None):
    h={"Authorization":"Bearer "+tok}
    if ctype: h["Content-Type"]=ctype
    r=requests.request(m,url,headers=h,data=raw,params=params,timeout=180)
    print(m,url.split(pkg)[-1],r.status_code,flush=True)
    if r.status_code>=300: raise SystemExit(f"{m} {url} -> {r.status_code} {r.text[:500]}")
    return r.json() if r.content else {}
edit=call("POST",f"{B}/edits")["id"]; print("edit",edit)
try:
    listings=call("GET",f"{B}/edits/{edit}/listings").get("listings",[])
    langs=[l["language"] for l in listings]; print("locales",langs)
    assert langs, "no Play listings"
    for loc in langs:
        # delete existing icon then upload new (upload replaces, delete first is safe)
        try: call("DELETE",f"{B}/edits/{edit}/listings/{loc}/icon")
        except SystemExit: print("delete icon failed (continuing)",loc)
        call("POST",f"{U}/edits/{edit}/listings/{loc}/icon?uploadType=media",raw=data,ctype="image/png")
    # validate then commit not sent for review
    call("POST",f"{B}/edits/{edit}:validate")
    try:
        out=call("POST",f"{B}/edits/{edit}:commit",params={"changesNotSentForReview":"true"})
    except SystemExit:
        # Apps with automatic send reject changesNotSentForReview (400);
        # established four_apps_apply behaviour: commit plainly.
        print("auto-send app: committing without changesNotSentForReview")
        out=call("POST",f"{B}/edits/{edit}:commit")
    print("committed",out.get("id"))
except BaseException:
    try: call("DELETE",f"{B}/edits/{edit}")
    except Exception: pass
    raise
# read back in a fresh edit, then delete it
edit2=call("POST",f"{B}/edits")["id"]
for loc in langs:
    imgs=call("GET",f"{B}/edits/{edit2}/listings/{loc}/icon").get("images",[])
    print("readback",loc,"icon count",len(imgs),[i.get("url","")[:80] for i in imgs])
    assert len(imgs)==1
call("DELETE",f"{B}/edits/{edit2}")
print("OK",slug,"icon uploaded to",langs)
